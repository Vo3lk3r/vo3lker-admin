"""
Diagnostic Agent for Analysis of Evaluation Failures.

This module analyzes evaluation results and system traces to identify root causes
of failures. It acts as a "Doctor" that runs after the evaluation phase.

Features:
- Heuristic analysis of error patterns
- Trace correlation (connecting failures to logs)
- Actionable recommendations
"""

from __future__ import annotations

import json
import logging
import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.state import SharedState
from src.tracing import get_tracer

logger = logging.getLogger(__name__)
_tracer = get_tracer(__name__)


@dataclass
class DiagnosticFix:
    """Represents an actionable fix for a finding."""

    description: str
    action: Callable[[], bool]  # Returns True if fix was successful


@dataclass
class Finding:
    """Represents a diagnostic finding."""

    severity: str  # "CRITICAL", "WARNING", "INFO"
    category: str  # "CONFIG", "DATA", "PERFORMANCE", "SYSTEM"
    message: str
    evidence: str
    recommendation: str
    fix: DiagnosticFix | None = None


class DiagnosticAgent:
    """
    Analyzes system state and evaluation results to diagnose issues.
    """

    def __init__(self, state: SharedState):
        self.state = state
        self.findings: list[Finding] = []

    def run_diagnostics(self, eval_result: dict[str, Any]) -> list[Finding]:
        """
        Run all diagnostic checks based on evaluation results.

        Args:
            eval_result: The output from eval/runner.py

        Returns:
            List of diagnostic findings
        """
        self.findings = []

        try:
            if _tracer:
                with _tracer.start_as_current_span("run_diagnostics") as span:
                    span.set_attribute("eval.pass_rate", eval_result.get("overall_pass_rate", 0.0))

            logger.info("Starting diagnostic analysis...")

            # 1. Check Pass Rate
            pass_rate = eval_result.get("overall_pass_rate", 0.0)
            if pass_rate < 0.7:
                self.findings.append(
                    Finding(
                        severity="CRITICAL",
                        category="SYSTEM",
                        message=f"Low Pass Rate: {pass_rate:.1%}",
                        evidence=f"Threshold is 70%. Current: {pass_rate:.1%}",
                        recommendation="Review failed test scenarios and check for regression.",
                    )
                )

            # 2. Check Missing Artifacts
            self._check_missing_artifacts()

            # 3. Analyze specific evaluator failures
            metrics = eval_result.get("metrics", {})
            self._analyze_step_accuracy(metrics.get("step_accuracy", {}))
            self._analyze_semantic_quality(metrics.get("semantic_quality", {}))

            # 4. Correlate with State Events
            self._analyze_state_events()

            # 5. Environment Checks
            self._check_environment()

            # 6. Generative AI Analysis (if critical issues found)
            if any(f.severity == "CRITICAL" for f in self.findings):
                self._analyze_with_llm()

            return self.findings

        finally:
            pass

    def _analyze_with_llm(self) -> None:
        """Use Azure OpenAI to analyze root cause of critical failures."""
        endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        api_key = os.getenv("AZURE_OPENAI_API_KEY")
        deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT", "claude-sonnet-4")

        if not endpoint or not api_key:
            return

        try:
            from azure.ai.openai import AzureOpenAI

            client = AzureOpenAI(
                endpoint=endpoint,
                api_key=api_key,
                api_version="2024-08-01-preview",
            )

            # Prepare context for AI
            events = self.state.get_events(limit=50)
            error_events = [
                e for e in events if e.get("level") in ("ERROR", "CRITICAL") or "FAIL" in e.get("message", "")
            ]

            if not error_events:
                return

            context_str = json.dumps(error_events, indent=2)

            prompt = f"""Analyze these system error events and provide a root cause analysis:
{context_str}

Provide a JSON response:
{{
  "root_cause": "Brief explanation of what went wrong",
  "recommendation": "Actionable step to fix it",
  "confidence": "High/Medium/Low"
}}"""

            response = client.chat.completions.create(
                model=deployment,
                messages=[
                    {"role": "system", "content": "You are a senior site reliability engineer."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
                max_tokens=300,
            )

            content = response.choices[0].message.content.strip()
            # Clean up potential markdown formatting
            if content.startswith("```json"):
                content = content.replace("```json", "").replace("```", "")

            analysis = json.loads(content)

            self.findings.append(
                Finding(
                    severity="CRITICAL",
                    category="AI_ANALYSIS",
                    message=f"AI Insight: {analysis.get('root_cause')}",
                    evidence="Generative analysis of error logs",
                    recommendation=analysis.get("recommendation", "Check logs"),
                )
            )

        except Exception as e:
            logger.warning(f"AI analysis failed: {e}")

    def _check_environment(self) -> None:
        """Check system environment and offer fixes."""
        output_dir = Path("output")
        if not output_dir.exists():

            def fix_output_dir() -> bool:
                try:
                    output_dir.mkdir(exist_ok=True)
                    return True
                except Exception:
                    return False

            self.findings.append(
                Finding(
                    severity="WARNING",
                    category="CONFIG",
                    message="Output directory missing",
                    evidence="Directory 'output/' does not exist",
                    recommendation="Create output directory.",
                    fix=DiagnosticFix(description="Create 'output/' directory", action=fix_output_dir),
                )
            )

    def _check_missing_artifacts(self) -> None:
        """Check if expected artifacts were produced."""
        artifacts = self.state.get_artifacts()
        types = {a.type for a in artifacts}

        # Heuristic: Expect at least one report if we ran automation
        if self.state.get("stage") == "automation" and "report" not in types:
            self.findings.append(
                Finding(
                    severity="WARNING",
                    category="DATA",
                    message="No report artifacts generated",
                    evidence="Artifact list does not contain type 'report'",
                    recommendation="Check input data validity and automation logs.",
                )
            )

    def _analyze_step_accuracy(self, metrics: dict[str, int]) -> None:
        """Analyze step accuracy metrics."""
        fails = metrics.get("fail", 0)
        if fails > 0:
            self.findings.append(
                Finding(
                    severity="WARNING",
                    category="PERFORMANCE",
                    message=f"Step Accuracy Failures: {fails}",
                    evidence=f"Failed steps detected in {fails} scenarios",
                    recommendation="Inspect CLI output for exit code mismatches.",
                )
            )

    def _analyze_semantic_quality(self, metrics: dict[str, int]) -> None:
        """Analyze semantic quality metrics."""
        avg_score = metrics.get("avg_score", 0.0)
        if 0 < avg_score < 0.6:
            self.findings.append(
                Finding(
                    severity="WARNING",
                    category="DATA",
                    message=f"Low Semantic Quality Score: {avg_score:.2f}",
                    evidence="Average score below 0.6",
                    recommendation="Check LLM prompt templates or fallback heuristic logic.",
                )
            )

    def _analyze_state_events(self) -> None:
        """Check shared state event log for errors."""
        events = self.state.get_events(limit=50)

        for event in events:
            if event.get("level") in ("ERROR", "CRITICAL"):
                self.findings.append(
                    Finding(
                        severity="WARNING",
                        category="SYSTEM",
                        message=f"System Error: {event.get('message')}",
                        evidence=f"Event Source: {event.get('source')}",
                        recommendation="Check agent logs for details.",
                    )
                )

    def generate_report(self) -> str:
        """Generate a markdown report of findings."""
        if not self.findings:
            return "## Diagnostics\n\n✅ No issues found."

        report = ["## 🩺 Diagnostic Report", ""]

        for f in self.findings:
            icon = "🔴" if f.severity == "CRITICAL" else "Qw" if f.severity == "WARNING" else "ℹ️"
            if f.severity == "WARNING":
                icon = "⚠️"

            report.append(f"### {icon} {f.message}")
            report.append(f"- **Category**: {f.category}")
            report.append(f"- **Evidence**: {f.evidence}")
            report.append(f"- **Recommendation**: {f.recommendation}")
            report.append("")

        return "\n".join(report)
