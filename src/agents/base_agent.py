"""
Base Agent Framework for Healthcare Digital Twin.
All 8 specialized AI agents inherit from this base class.

Design principles:
- Each agent has a defined role, inputs, outputs, and system instructions
- Agents operate on structured Digital Twin State data
- Agents produce structured JSON outputs (not free text)
- Each agent has limited data access (principle of least privilege)
- All agent outputs include provenance and confidence metadata
- LLM calls are optional — agents can run in deterministic-only mode

When Claude API key is available, agents use LLM for reasoning.
When not available, agents fall back to deterministic rule-based logic.
"""

import json
import os
import sys
from datetime import datetime, timezone
from typing import Any, Optional
from abc import ABC, abstractmethod

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))


class AgentOutput:
    """Standardized output container for all agents."""

    def __init__(self, agent_name: str, agent_version: str = "1.0.0"):
        self.agent_name = agent_name
        self.agent_version = agent_version
        self.timestamp = datetime.now(timezone.utc).isoformat()
        self.findings = []
        self.alerts = []
        self.recommendations = []
        self.data_gaps = []
        self.confidence_score = 1.0
        self.reasoning_mode = "deterministic"  # or "llm_assisted"
        self.metadata = {}
        self.errors = []

    def add_finding(self, category: str, description: str, severity: str = "info",
                    evidence: Optional[dict] = None):
        self.findings.append({
            "category": category,
            "description": description,
            "severity": severity,
            "evidence": evidence or {},
            "source_agent": self.agent_name,
        })

    def add_alert(self, alert_type: str, message: str, severity: str,
                  action_required: str = "", evidence: Optional[dict] = None):
        self.alerts.append({
            "type": alert_type,
            "message": message,
            "severity": severity,
            "action_required": action_required,
            "evidence": evidence or {},
            "source_agent": self.agent_name,
        })

    def add_recommendation(self, recommendation: str, rationale: str,
                          priority: str = "routine", evidence_basis: str = "rule_based"):
        self.recommendations.append({
            "recommendation": recommendation,
            "rationale": rationale,
            "priority": priority,
            "evidence_basis": evidence_basis,
            "source_agent": self.agent_name,
        })

    def add_data_gap(self, missing_item: str, impact: str, severity: str = "warning"):
        self.data_gaps.append({
            "missing": missing_item,
            "impact": impact,
            "severity": severity,
        })

    def to_dict(self) -> dict:
        return {
            "agent_name": self.agent_name,
            "agent_version": self.agent_version,
            "timestamp": self.timestamp,
            "reasoning_mode": self.reasoning_mode,
            "confidence_score": round(self.confidence_score, 2),
            "findings": self.findings,
            "alerts": self.alerts,
            "recommendations": self.recommendations,
            "data_gaps": self.data_gaps,
            "metadata": self.metadata,
            "errors": self.errors,
        }


class BaseAgent(ABC):
    """
    Abstract base class for all Healthcare Digital Twin agents.
    """

    def __init__(self, name: str, version: str = "1.0.0"):
        self.name = name
        self.version = version
        self.llm_available = self._check_llm_availability()

    def _check_llm_availability(self) -> bool:
        """Check if Claude API is available."""
        api_key = os.getenv("ANTHROPIC_API_KEY", "")
        return bool(api_key)

    @abstractmethod
    def get_system_instructions(self) -> str:
        """Return the agent's system prompt / instructions."""
        pass

    @abstractmethod
    def get_required_inputs(self) -> list[str]:
        """List the data fields this agent needs from the twin state."""
        pass

    @abstractmethod
    def get_data_access_scope(self) -> dict:
        """Define what data this agent is allowed to access."""
        pass

    @abstractmethod
    def execute_deterministic(self, twin_state: dict) -> AgentOutput:
        """Execute the agent using deterministic rules only."""
        pass

    def execute(self, twin_state: dict) -> AgentOutput:
        """
        Main execution method. Uses LLM if available, otherwise deterministic.
        """
        # Always run deterministic first
        output = self.execute_deterministic(twin_state)

        # If LLM available and agent supports it, enhance with LLM reasoning
        if self.llm_available:
            try:
                output = self._enhance_with_llm(twin_state, output)
                output.reasoning_mode = "llm_assisted"
            except Exception as e:
                output.errors.append(f"LLM enhancement failed: {str(e)}. Using deterministic output.")
                output.reasoning_mode = "deterministic"

        return output

    def _enhance_with_llm(self, twin_state: dict, deterministic_output: AgentOutput) -> AgentOutput:
        """Override in subclasses that support LLM enhancement."""
        return deterministic_output

    def _extract_scoped_data(self, twin_state: dict) -> dict:
        """Extract only the data this agent is allowed to access."""
        scope = self.get_data_access_scope()
        scoped = {}
        for key in scope.get("allowed_fields", []):
            if key in twin_state:
                scoped[key] = twin_state[key]
            elif "." in key:
                parts = key.split(".")
                current = twin_state
                for part in parts:
                    if isinstance(current, dict):
                        current = current.get(part)
                    else:
                        current = None
                        break
                if current is not None:
                    scoped[key] = current
        return scoped

    def validate_inputs(self, twin_state: dict) -> list[str]:
        """Check that required inputs are present. Returns list of missing items."""
        missing = []
        for required in self.get_required_inputs():
            if "." in required:
                parts = required.split(".")
                current = twin_state
                for part in parts:
                    if isinstance(current, dict):
                        current = current.get(part)
                    else:
                        current = None
                        break
                if current is None:
                    missing.append(required)
            elif required not in twin_state:
                missing.append(required)
        return missing
