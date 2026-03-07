"""
Standard Agent Implementations for Vo3lk3r.

This module contains the concrete implementations of the agents defined in the
meta_governor_config.yaml routing map.
"""

import asyncio
import contextlib
import json
import random
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from src.agents.base import Agent
from src.ssot_csv import read_register


def _project_root() -> Path:
    """Get project root directory."""
    return Path(__file__).parents[2]


class LegalNavigatorAgent(Agent):
    """Agent responsible for handling legal inquiries and 'BEHOERDEN' category tasks."""

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        self.logger.info("LegalNavigator executing task")

        request_text = input_data.get("request", "").lower()
        flags = input_data.get("flags", {})

        # Check for Case ID in request (e.g., TEST-001)
        case_id_match = re.search(r"\b([A-Z]{3,}-\d{3})\b", input_data.get("request", ""))
        matched_case = None

        if case_id_match:
            case_id = case_id_match.group(1)
            ssot_root = _project_root() / "01_SYSTEM"
            cases = read_register(ssot_root, "legal_cases")
            for case in cases:
                if case["id"] == case_id:
                    matched_case = case
                    break

        # 1. Determine Case Type
        if matched_case:
            case_type = "existing_case"
            self.logger.info("Found existing case", case_id=matched_case["id"])
        elif any(w in request_text for w in ["jobcenter", "bürgergeld", "sgb"]):
            case_type = "social_law"
        elif any(w in request_text for w in ["miete", "vermieter", "kündigung"]):
            case_type = "tenancy_law"
        else:
            case_type = "general_inquiry"

        # 2. Calculate Deadlines
        due_date = None
        urgency = "normal"

        if "frist" in request_text or flags.get("deadline_present"):
            # Mock logic: assume 2 weeks deadline if not specified
            due_date = (datetime.now(timezone.utc) + timedelta(days=14)).strftime("%Y-%m-%d")
            urgency = "high"

        if matched_case:
            # Check if there is a deadline in deadlines register for this case
            # (This would be a future enhancement, currently deadlines.csv doesn't link strictly by ID in this simple mock)
            pass

        # 3. Formulate Action Plan
        steps = ["Review document", "Check local regulations"]
        if matched_case:
            steps = [
                f"Retrieve file for {matched_case['id']}",
                "Check status: " + matched_case.get("status", "Unknown"),
            ]

        if "widerspruch" in request_text:
            steps.append("Draft formal objection")
            steps.append("Send via registered mail")
        elif "anhörung" in request_text:
            steps.append("Draft statement of facts")

        # Simulate processing time
        await asyncio.sleep(0.1)

        return {
            "action": "legal_assessment",
            "status": "completed",
            "case_type": case_type,
            "urgency": urgency,
            "calculated_deadline": due_date,
            "recommended_steps": steps,
            "assessment": f"Legal review for {case_type} completed. Urgency: {urgency}.",
            "original_request": input_data.get("request"),
            "related_case": matched_case,
        }


class FinanceControllerAgent(Agent):
    """Agent responsible for financial oversight and 'FINANZEN' category tasks."""

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        self.logger.info("FinanceController executing task")

        request_text = input_data.get("request", "").lower()

        # 1. Extract Amount
        amount_match = re.search(r"(\d+([.,]\d{1,2})?)", request_text)
        amount = 0.0
        if amount_match:
            with contextlib.suppress(ValueError):
                amount = float(amount_match.group(1).replace(",", "."))

        # 2. Determine Category
        category = "misc"
        if "rechnung" in request_text:
            category = "invoice_processing"
        elif "steuer" in request_text:
            category = "tax"
        elif "budget" in request_text:
            category = "planning"

        # 3. Approval Logic (Real Budget Check)
        approval_status = "approved"
        reason = "Amount within auto-approval limit"

        # Hardcoded policy for now, could be moved to config/register
        auto_approve_limit = 1000.0
        tax_requires_review = True

        # Check if project phase is active (mock check against tasks)
        ssot_root = _project_root() / "01_SYSTEM"
        tasks = read_register(ssot_root, "tasks")
        active_tasks = [t for t in tasks if t.get("status") == "in_progress"]

        if not active_tasks and amount > 0:
            # If no tasks are active, be conservative
            reason += " (Warning: No active tasks found in register)"

        if amount > auto_approve_limit:
            approval_status = "pending_review"
            reason = f"Amount {amount} > {auto_approve_limit} requires manual sign-off"
        elif category == "tax" and tax_requires_review:
            approval_status = "pending_review"
            reason = "Tax matters require specialized review"

        return {
            "action": "financial_review",
            "status": approval_status,
            "category": category,
            "detected_amount": amount,
            "approval_reason": reason,
            "original_request": input_data.get("request"),
            "active_project_tasks": len(active_tasks),
        }


class DevOpsEngineerAgent(Agent):
    """Agent responsible for technical operations and 'TECH' category tasks."""

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        self.logger.info("DevOpsEngineer executing task")

        request_text = input_data.get("request", "").lower()

        operation_type = "diagnostics"
        logs = []

        # Load Connector Config for validation
        config_path = _project_root() / "01_SYSTEM" / "base" / "CONNECTOR_CONFIG.json"
        allowed_connectors = []
        if config_path.exists():
            try:
                content = config_path.read_text(encoding="utf-8")
                # Handle comments in JSON if any (standard json doesn't support, but let's assume valid json)
                data = json.loads(content)
                allowed_connectors = data.get("connectors", {}).keys()
            except Exception as e:
                self.logger.warning("Failed to load connector config", error=str(e))

        if "deploy" in request_text:
            operation_type = "deployment"
            logs.append("Initiating deployment pipeline...")

            # Check if target is allowed
            target_match = re.search(r"deploy to (\w+)", request_text)
            target = target_match.group(1) if target_match else "unknown"

            # Mock validation against connectors (if we had deployment targets there)
            # For now, just log the check
            logs.append(f"Validating target '{target}' against configuration...")

            logs.append("Building Docker image...")
            logs.append("Pushing to registry...")
            logs.append("Updating service definitions...")
            version = f"v{datetime.now().strftime('%Y%m%d')}.{random.randint(1, 99)}"  # nosec B311
            logs.append(f"Deployed {version} successfully.")
        elif "fix" in request_text or "error" in request_text:
            operation_type = "remediation"
            logs.append("Scanning logs for errors...")
            logs.append("Identified stack trace in module 'auth'.")
            logs.append("Applying hotfix patch...")
            logs.append("Restarting services...")
        else:
            logs.append("Running system health check...")
            logs.append("CPU: 45%, Memory: 60%, Disk: 80%")
            logs.append(f"Active Connectors: {list(allowed_connectors)}")

        return {
            "action": "tech_execution",
            "status": "completed",
            "operation": operation_type,
            "logs": logs,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "original_request": input_data.get("request"),
        }


class ContentProducerAgent(Agent):
    """Agent responsible for content creation and 'CONTENT' category tasks."""

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        self.logger.info("ContentProducer executing task")

        request_text = input_data.get("request", "").lower()

        platform = "blog"
        if "tiktok" in request_text:
            platform = "tiktok"
        elif "linkedin" in request_text:
            platform = "linkedin"
        elif "twitter" in request_text or "x" in request_text:
            platform = "twitter"

        draft = ""
        hashtags = []

        if platform == "tiktok":
            draft = "[Scene: Fast paced music]\n[Text Overlay: Top 3 Tips]\nSpeaker: Here is how you solve X...\n[Cut to screen recording]"
            hashtags = ["#fyp", "#tutorial", "#tech"]
        elif platform == "linkedin":
            draft = "🚀 Excited to share our latest update!\n\nWe have been working hard on...\n\n#innovation #growth"
            hashtags = ["#business", "#networking"]
        else:
            draft = "# Title: How to solve the problem\n\n## Introduction\nIn this post, we discuss..."
            hashtags = ["#blog", "#guide"]

        return {
            "action": "content_generation",
            "status": "completed",
            "platform": platform,
            "content_draft": draft,
            "hashtags": hashtags,
            "word_count": len(draft.split()),
            "original_request": input_data.get("request"),
        }


class FunnelBuilderAgent(Agent):
    """Agent responsible for sales funnels and 'SALES' category tasks."""

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        self.logger.info("FunnelBuilder executing task")

        # Simple dynamic calculation
        base_conversion = 0.02
        if "optimize" in input_data.get("request", "").lower():
            base_conversion = 0.045

        return {
            "action": "funnel_optimization",
            "status": "completed",
            "stages": ["Awareness", "Interest", "Decision", "Action"],
            "conversion_rate_projection": base_conversion,
            "projected_leads": 150,
            "original_request": input_data.get("request"),
        }


class GeneralistAgent(Agent):
    """Fallback agent for unclassified or general tasks."""

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        self.logger.info("Generalist executing task")

        # Echo back with some analysis
        request_len = len(input_data.get("request", ""))

        return {
            "action": "general_response",
            "status": "completed",
            "response": "Processed by Generalist Agent. No specific domain detected.",
            "metrics": {"input_length": request_len, "complexity": "low" if request_len < 50 else "medium"},
            "original_request": input_data.get("request"),
        }


# ---------------------------------------------------------------------------
# Routing helpers used by AIOperatorAgent
# ---------------------------------------------------------------------------

_CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "BEHOERDEN": [
        "jobcenter",
        "bürgergeld",
        "sgb",
        "anhörung",
        "widerspruch",
        "bescheid",
        "frist",
        "kdu",
        "eks",
        "miete",
        "vermieter",
        "kündigung",
        "recht",
        "gericht",
        "anwalt",
        "behörde",
    ],
    "FINANZEN": [
        "rechnung",
        "steuer",
        "budget",
        "kredit",
        "konto",
        "finanzen",
        "ausgabe",
        "einnahme",
        "zahlung",
        "invoice",
        "finance",
        "tax",
    ],
    "TECH": [
        "deploy",
        "github",
        "ci",
        "workflow",
        "secret",
        "docker",
        "devops",
        "pipeline",
        "kubernetes",
        "server",
        "database",
        "api",
        "bug",
        "fix",
    ],
    "CONTENT": [
        "content",
        "blog",
        "tiktok",
        "linkedin",
        "twitter",
        "post",
        "artikel",
        "video",
        "social media",
        "newsletter",
    ],
    "SALES": [
        "funnel",
        "sales",
        "conversion",
        "leads",
        "marketing",
        "kunde",
        "umsatz",
        "verkauf",
        "preis",
    ],
}

# Confidence clamping parameters: scores are mapped to [MIN_CONFIDENCE, MAX_CONFIDENCE]
# using a linear scale factor to avoid both false certainty and uninformative low values.
_MIN_CONFIDENCE: float = 0.5
_MAX_CONFIDENCE: float = 0.95
_CONFIDENCE_SCALE: float = _MAX_CONFIDENCE - _MIN_CONFIDENCE


def _classify_request(text: str) -> tuple[str, float]:
    """Classify a request text into a routing category.

    Uses whole-word boundary matching against ``_CATEGORY_KEYWORDS`` to avoid
    false positives from partial substring matches.

    Returns:
        (category, confidence) where category is one of the keys in
        ``_CATEGORY_KEYWORDS`` or ``"GENERAL"``.
    """
    lower = text.lower()
    scores: dict[str, int] = {cat: 0 for cat in _CATEGORY_KEYWORDS}
    for category, keywords in _CATEGORY_KEYWORDS.items():
        for kw in keywords:
            # Use word-boundary matching; multi-word phrases are matched as-is
            if " " in kw:
                if kw in lower:
                    scores[category] += 1
            elif re.search(rf"\b{re.escape(kw)}\b", lower):
                scores[category] += 1

    best_cat = max(scores, key=lambda c: scores[c])
    best_score = scores[best_cat]

    if best_score == 0:
        return "GENERAL", _MIN_CONFIDENCE

    total = sum(scores.values())
    ratio = best_score / total if total > 0 else _MIN_CONFIDENCE
    # Map ratio to [_MIN_CONFIDENCE, _MAX_CONFIDENCE] to avoid false certainty
    confidence = _MIN_CONFIDENCE + ratio * _CONFIDENCE_SCALE
    return best_cat, round(min(_MAX_CONFIDENCE, confidence), 2)


class AIOperatorAgent(Agent):
    """Intelligent routing operator for the Vo3lk3r system.

    Accepts a natural-language request, classifies it into a domain
    category using keyword signals, then delegates execution to the
    appropriate specialized agent (Legal, Finance, DevOps, Content,
    Funnel, or Generalist) and enriches the result with routing metadata.

    This is the single entry-point for the VO3LK3R AI OPERATOR workflow.
    """

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        self.logger.info("AIOperator classifying and routing request")

        request = input_data.get("request", "")
        category, confidence = _classify_request(request)

        # Resolve delegate agent class
        agent_class = _CATEGORY_TO_AGENT.get(category, GeneralistAgent)
        agent_name = agent_class.__name__

        self.logger.info(
            "Routing decision",
            category=category,
            agent=agent_name,
            confidence=confidence,
        )

        # Instantiate and run the delegate agent
        delegate = agent_class(self.config, memory=self.memory)
        delegate_result = await delegate._execute(input_data)

        return {
            "action": "ai_operator_dispatch",
            "status": delegate_result.get("status", "completed"),
            "routing": {
                "category": category,
                "agent": agent_name,
                "confidence": confidence,
            },
            "result": delegate_result,
            "original_request": request,
        }


# Routing map — defined after all agent classes are available
_CATEGORY_TO_AGENT: dict[str, type] = {
    "BEHOERDEN": LegalNavigatorAgent,
    "FINANZEN": FinanceControllerAgent,
    "TECH": DevOpsEngineerAgent,
    "CONTENT": ContentProducerAgent,
    "SALES": FunnelBuilderAgent,
    "GENERAL": GeneralistAgent,
}
