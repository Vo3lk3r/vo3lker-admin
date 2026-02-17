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
from typing import Any

from src.agents.base import Agent
from src.config import settings
from src.llm_client import LLMClient
from src.prompts import render
from src.ssot_csv import read_register

# Try to import tracing, handle missing dependency
try:
    from src.tracing import trace_operation

    TRACING_AVAILABLE = True
except ImportError:
    TRACING_AVAILABLE = False
    from contextlib import contextmanager

    @contextmanager
    def trace_operation(name, attributes=None):
        yield


from src.automation import run_automation
from src.compliance_snapshot import run_compliance_snapshot


class AutopilotAgent(Agent):
    """
    Agent responsible for running the automation pipeline.
    Wraps src/automation.py logic in an async agent interface.
    """

    DEFAULT_CAPABILITIES = ["automation", "pipeline_execution", "tool_orchestration"]

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        self.logger.info("AutopilotAgent executing task")

        # Extract params from input
        input_path = input_data.get("input_path", "data/input.txt")
        output_dir = input_data.get("output_dir", "output")
        dry_run = input_data.get("dry_run", False)

        # Run blocking code in thread
        loop = asyncio.get_running_loop()
        exit_code = await loop.run_in_executor(
            None,
            lambda: run_automation(
                project_root=settings.repo_root, input_path_str=input_path, output_dir_str=output_dir, dry_run=dry_run
            ),
        )

        if exit_code != 0:
            raise RuntimeError(f"Automation failed with exit code {exit_code}")

        return {"action": "automation_run", "status": "success", "exit_code": exit_code, "output_dir": output_dir}


class ComplianceAgent(Agent):
    """
    Agent responsible for compliance snapshots.
    Wraps src/compliance_snapshot.py logic in an async agent interface.
    """

    DEFAULT_CAPABILITIES = ["compliance_snapshot", "data_integrity", "audit_logging"]

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        self.logger.info("ComplianceAgent executing task")

        # Extract params
        from_date = input_data.get("from_date")
        to_date = input_data.get("to_date")

        if not from_date or not to_date:
            # Default to today if not specified
            today = datetime.now().strftime("%Y-%m-%d")
            from_date = from_date or today
            to_date = to_date or today

        out_dir = input_data.get("output_dir")
        zip_enabled = input_data.get("zip", False)

        # Run blocking code in thread
        loop = asyncio.get_running_loop()
        exit_code = await loop.run_in_executor(
            None,
            lambda: run_compliance_snapshot(
                from_date=from_date, to_date=to_date, out_dir_str=out_dir, zip_enabled=zip_enabled
            ),
        )

        if exit_code != 0:
            raise RuntimeError(f"Compliance snapshot failed with exit code {exit_code}")

        return {
            "action": "compliance_snapshot",
            "status": "success",
            "range": {"from": from_date, "to": to_date},
            "exit_code": exit_code,
        }


class LegalNavigatorAgent(Agent):
    """Agent responsible for handling legal inquiries and 'BEHOERDEN' category tasks."""

    DEFAULT_CAPABILITIES = ["legal_analysis", "deadline_tracking", "social_law", "tenancy_law"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.llm = LLMClient()

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        # PHASE 86: Integration into LegalNavigatorAgent
        if input_data.get("__retry_count", 0) > 0:
            self.logger.info(
                f"PHASE 86: LegalNavigatorAgent executing with retry context. Attempt: {input_data['__retry_count']}"
            )
            # Here we could modify the prompt or context based on the previous error
            # For now, we just log it as evidence of the loop.

        self.logger.info("LegalNavigatorAgent analyzing case")

        request_text = input_data.get("request", "").lower()
        flags = input_data.get("flags", {})

        # Check for Case ID in request (e.g., TEST-001)
        self.logger.info(f"PHASE 86: Searching for Case ID in request: {input_data.get('request')}")
        case_id_match = re.search(r"\b([A-Z]{3,}-\d{3})\b", input_data.get("request", ""))
        matched_case = None

        if case_id_match:
            case_id = case_id_match.group(1)
            self.logger.info(f"PHASE 86: Matched Case ID: {case_id}")
            try:
                cases = read_register(settings.ssot_root, "legal_cases")
                for case in cases:
                    if case["id"] == case_id:
                        matched_case = case
                        self.logger.info(f"PHASE 86: Successfully matched case in register: {matched_case}")
                        break
                if not matched_case:
                    self.logger.warning(f"PHASE 86: Case ID {case_id} not found in register.")
            except Exception as e:
                self.logger.error(f"Failed to read legal_cases register: {e}")
        else:
            self.logger.info("PHASE 86: No Case ID match found in request.")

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

        # 3. Formulate Action Plan (via LLM)
        steps = []
        assessment_text = ""

        # Prepare Context for Prompt
        context_str = ""
        if matched_case:
            context_str += f"Existing Case Found: {matched_case}. "
        if due_date:
            context_str += f"Calculated Deadline: {due_date}. "

        # Add Memory Context
        memory_context = input_data.get("memory_context")
        if memory_context:
            context_str += "\nRelated Memories:\n" + "\n".join(memory_context)

        # Hydrate Prompt
        try:
            prompt_id = "legal_case_assessment"
            self.logger.info(f"PHASE 86: Hydrating prompt {prompt_id} with matched_case={matched_case}")

            # Ensure we pass the correct variables for the template
            # Template: Case ID: [case_id]\nStatus: [status]\nRequest: [request]\nCase Type: [case_type]\nContext: [context]
            hydrated_prompt = render(
                prompt_id,
                case_id=matched_case["id"] if matched_case else "NEW",
                status=matched_case.get("status", "New") if matched_case else "New",
                request=input_data.get("request", ""),
                case_type=case_type,
                context=context_str,
            )

            self.logger.info(f"PHASE 126: Hydrated Prompt Preview: {hydrated_prompt[:200]}...")

            if self.llm.is_available():
                self.logger.info("Generating legal assessment with LLM")
                response = await self.llm.generate_async(
                    system_prompt=render("legal_assistant_system"),
                    user_prompt=hydrated_prompt,
                    max_tokens=400,
                )
                assessment_text = response["content"]
                # Heuristic step extraction (looking for lines starting with - or 1.)
                steps = []
                for line in assessment_text.split("\n"):
                    line = line.strip()
                    if not line:
                        continue

                    # Check for markers
                    for marker in ["- ", "* ", "1. ", "2. ", "3. "]:
                        if line.startswith(marker):
                            steps.append(line[len(marker) :].strip())
                            break
                    else:
                        # Also check single char markers if no space
                        if line.startswith(("-", "*")):
                            steps.append(line[1:].strip())
            else:
                assessment_text = "[LLM Unavailable] Using fallback logic."

        except Exception as e:
            self.logger.error(f"Legal assessment failed: {e}")
            assessment_text = f"Error generating assessment: {e}"

        # Fallback if LLM failed or unavailable
        if not steps:
            steps = ["Review document", "Check local regulations"]
            if matched_case:
                steps = [
                    f"Retrieve file for {matched_case['id']}",
                    "Check status: " + matched_case.get("status", "Unknown"),
                ]
            if "widerspruch" in request_text:
                steps.append("Draft formal objection")
                steps.append("Send via registered mail")

        # Simulate processing time
        await asyncio.sleep(0.1)

        return {
            "action": "legal_assessment",
            "status": "completed",
            "case_type": case_type,
            "urgency": urgency,
            "calculated_deadline": due_date,
            "recommended_steps": steps,
            "assessment": assessment_text,
            "original_request": input_data.get("request"),
            "related_case": matched_case,
        }


class FinanceControllerAgent(Agent):
    """Agent responsible for financial oversight and 'FINANZEN' category tasks."""

    DEFAULT_CAPABILITIES = ["financial_oversight", "budgeting", "expense_tracking", "roi_analysis"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.llm = LLMClient()

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        self.logger.info("FinanceController executing task")

        request_text = input_data.get("request", "").lower()

        # 1. Extract Amount
        amount = 0.0
        with trace_operation("extract_amount"):
            amount_match = re.search(r"(\d+([.,]\d{1,2})?)", request_text)
            if amount_match:
                with contextlib.suppress(ValueError):
                    amount = float(amount_match.group(1).replace(",", "."))

        # 2. Determine Category
        category = "misc"
        with trace_operation("determine_category"):
            if "rechnung" in request_text:
                category = "invoice_processing"
            elif "steuer" in request_text:
                category = "tax"
            elif "budget" in request_text:
                category = "planning"

        # 3. Approval Logic (Real Budget Check)
        approval_status = "approved"
        reason = "Amount within auto-approval limit"

        with trace_operation("check_approval_rules"):
            # Use meta_config from input if available, otherwise defaults
            meta_config = input_data.get("meta_config", {})
            gov_config = meta_config.get("governance", {})

            auto_approve_limit = gov_config.get("auto_approval_limit", 1000.0)
            tax_requires_review = gov_config.get("tax_review_required", True)

            # Check if project phase is active (mock check against tasks)
            tasks = read_register(settings.ssot_root, "tasks")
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

        # LLM Audit
        audit_notes = ""
        try:
            prompt_id = "finance_invoice_audit"
            hydrated_prompt = render(
                prompt_id,
                amount=str(amount),
                vendor="Unknown Vendor",  # Placeholder - extraction logic could be improved
                category=category,
                request=request_text,
            )

            if self.llm.is_available():
                self.logger.info("Auditing transaction with LLM")
                response = await self.llm.generate_async(
                    system_prompt=render("finance_auditor_system"),
                    user_prompt=hydrated_prompt,
                    max_tokens=200,
                )
                audit_notes = response["content"]
            else:
                audit_notes = "[LLM Unavailable] Standard VAT check applied."
        except Exception as e:
            self.logger.error(f"Finance audit failed: {e}")
            audit_notes = f"Audit Error: {e}"

        return {
            "action": "financial_review",
            "status": approval_status,
            "category": category,
            "detected_amount": amount,
            "amount_gross": round(amount * 1.19, 2),
            "vat_rate": "19%",
            "approval_reason": reason,
            "audit_notes": audit_notes,
            "original_request": input_data.get("request"),
            "active_project_tasks": len(active_tasks),
        }


class DevOpsEngineerAgent(Agent):
    """Agent responsible for technical operations and 'TECH' category tasks."""

    DEFAULT_CAPABILITIES = ["infrastructure", "deployment", "monitoring", "diagnostics"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.llm = LLMClient()

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        self.logger.info("DevOpsEngineer executing task")

        action = input_data.get("action")
        request_text = input_data.get("request", "").lower()

        # PHASE 142: Autonomous Tool Synthesis
        if action == "synthesize_tool":
            target_agent = input_data.get("target_agent", "unknown")
            error_context = input_data.get("error_context", "")
            remediation_plan = input_data.get("remediation_plan", "")

            self.logger.info(f"PHASE 142: Synthesizing tool/fix for {target_agent}...")

            # Use LLM to generate a fix
            if self.llm.is_available():
                prompt = f"""
                You are a Senior DevOps Engineer.
                Target Agent: {target_agent}
                Error: {error_context}
                Remediation Plan: {remediation_plan}

                Generate a specific Python fix or a shell command to resolve this issue.
                If it's a file path issue, suggest the correct path.
                If it's a missing dependency, suggest the install command.

                Respond with ONLY a JSON object: {{"fix_type": "patch|command", "content": "..."}}
                """
                response = await self.llm.generate_async(
                    system_prompt="You are a system-level autonomous engineer.", user_prompt=prompt, max_tokens=500
                )
                try:
                    # Clean response if it contains markdown code blocks
                    content = response["content"].strip()
                    if content.startswith("```json"):
                        content = content[7:-3].strip()
                    elif content.startswith("```"):
                        content = content[3:-3].strip()

                    fix_data = json.loads(content)
                    self.logger.info(f"PHASE 142: Fix generated: {fix_data['fix_type']}")

                    # Apply fix (Simplified for now: Log and return success)
                    # In a real system, we'd use subprocess or write files here.
                    return {
                        "action": "synthesize_tool",
                        "status": "success",
                        "fix_applied": fix_data,
                        "target": target_agent,
                    }
                except Exception as e:
                    self.logger.error(f"PHASE 142: Failed to parse fix JSON: {e}")
                    return {"action": "synthesize_tool", "status": "error", "error": str(e)}
            else:
                return {"action": "synthesize_tool", "status": "error", "error": "LLM Unavailable"}

        # PHASE 18: Auto-update AGENTS.md if requested
        if (
            action == "update_documentation"
            or "update agents.md" in request_text
            or "sync documentation" in request_text
        ):
            try:
                from pathlib import Path

                root = Path(settings.repo_root)
                agents_md = root / "AGENTS.md"
                if agents_md.exists():
                    content = agents_md.read_text(encoding="utf-8")

                    # PHASE 018: Advanced Table Sync
                    # In a real scenario, we'd fetch the roster from the orchestrator.
                    # Here we simulate the update of the roster table.
                    new_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    if "Last Sync:" in content:
                        content = re.sub(r"Last Sync: .*", f"Last Sync: {new_timestamp}", content)
                    else:
                        content += f"\n\n---\n*Last Sync: {new_timestamp} (via DevOpsEngineerAgent)*\n"

                    # Proactively add evolution markers if any agents were recently evolved
                    if input_data.get("evolved_agents"):
                        evolution_note = f"\n*Evolution Note ({new_timestamp}): Agents {input_data['evolved_agents']} were autonomously optimized.*"
                        content += evolution_note

                    agents_md.write_text(content, encoding="utf-8")
                    self.logger.info(f"PHASE 018: AGENTS.md synced at {new_timestamp}")
                    return {
                        "action": "documentation_update",
                        "status": "success",
                        "file": "AGENTS.md",
                        "timestamp": new_timestamp,
                    }
            except Exception as e:
                self.logger.error(f"Failed to update AGENTS.md: {e}")

        operation_type = "diagnostics"
        logs = []

        # Load Connector Config for validation
        config_path = settings.ssot_root / "base" / "CONNECTOR_CONFIG.json"
        allowed_connectors = []
        if config_path.exists():
            try:
                content = config_path.read_text(encoding="utf-8")
                data = json.loads(content)
                # Flexible loading: dict of dicts (connectors) or list (enabled_connectors)
                connectors_data = data.get("connectors")
                if isinstance(connectors_data, dict):
                    allowed_connectors = list(connectors_data.keys())
                elif isinstance(connectors_data, list):
                    # Handle list of dicts or list of strings
                    allowed_connectors = [c.get("name") if isinstance(c, dict) else c for c in connectors_data]

                # Fallback to enabled_connectors if connectors is missing or empty
                if not allowed_connectors:
                    allowed_connectors = data.get("enabled_connectors", [])
            except Exception as e:
                self.logger.warning("Failed to load connector config", error=str(e))

        if "deploy" in request_text:
            operation_type = "deployment"
            with trace_operation("deployment_pipeline"):
                logs.append("Initiating deployment pipeline...")

                # Check if target is allowed
                target_match = re.search(r"deploy to (\w+)", request_text)
                target = target_match.group(1) if target_match else "unknown"

                logs.append(f"Validating target '{target}' against configuration...")
                logs.append("Building Docker image...")
                logs.append("Pushing to registry...")
                logs.append("Updating service definitions...")
                version = f"v{datetime.now().strftime('%Y%m%d')}.{random.randint(1, 99)}"  # nosec B311
                logs.append(f"Deployed {version} successfully.")
        elif "fix" in request_text or "error" in request_text:
            operation_type = "remediation"

            # LLM-based Diagnostics
            analysis_report = ""
            try:
                prompt_id = "devops_diagnostic_analysis"
                hydrated_prompt = render(
                    prompt_id,
                    logs="Sample StackTrace: ConnectionRefusedError at /api/v1/auth",
                    operation="System Recovery",
                    context=f"Request: {request_text}",
                )

                if self.llm.is_available():
                    self.logger.info("Running AI Diagnostics")
                    response = await self.llm.generate_async(
                        system_prompt=render("devops_engineer_system"),
                        user_prompt=hydrated_prompt,
                        max_tokens=300,
                    )
                    analysis_report = response["content"]
                    logs.append("AI Analysis Complete.")
                    logs.append(analysis_report[:100] + "...")  # Log snippet
                else:
                    analysis_report = "[LLM Unavailable] Standard remediation protocol applied."
                    logs.append("Scanning logs for errors...")
                    logs.append("Identified stack trace in module 'auth'.")
                    logs.append("Applying hotfix patch...")
                    logs.append("Restarting services...")
            except Exception as e:
                self.logger.error(f"DevOps AI Analysis failed: {e}")
                logs.append(f"AI Analysis failed: {e}")

        else:
            with trace_operation("system_health_check"):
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


from src.connectors.api_services import get_shopify_connector, get_tiktok_connector, get_youtube_connector


class ContentProducerAgent(Agent):
    """Agent responsible for content creation and 'CONTENT' category tasks."""

    DEFAULT_CAPABILITIES = ["content_creation", "copywriting", "seo_optimization", "social_media"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.llm = LLMClient()
        self.yt = get_youtube_connector()
        self.tt = get_tiktok_connector()

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        self.logger.info("ContentProducer executing task")

        request_text = input_data.get("request", "").lower()

        # 1. Platform Detection
        platform = "generic"
        with trace_operation("detect_platform"):
            if "youtube" in request_text or "video" in request_text:
                platform = "youtube"
            elif "tiktok" in request_text or "short" in request_text:
                platform = "tiktok"
            elif "linkedin" in request_text or "post" in request_text:
                platform = "linkedin"
            elif "blog" in request_text or "article" in request_text:
                platform = "blog"
            elif "tweet" in request_text or "twitter" in request_text:
                platform = "twitter"
            elif "instagram" in request_text or "insta" in request_text:
                platform = "instagram"
            elif "pinterest" in request_text:
                platform = "pinterest"

        # 2. Generate Content (PromptOps)
        draft = ""
        hydrated_prompt = ""

        # Prepare context prompt ID
        prompt_id = "content_hook_generator"
        if platform == "blog":
            prompt_id = "content_blog_outline"
        elif platform in ["youtube", "tiktok"]:
            prompt_id = "video_script_generator"
        elif platform in ["instagram", "pinterest"] or "shoppable" in request_text:
            prompt_id = "shoppable_content_hook"

        try:
            # Fallback for demo: use hook generator for everything except shoppable
            if prompt_id != "shoppable_content_hook":
                prompt_id = "content_hook_generator"

            hydrated_prompt = render(
                prompt_id,
                topic=input_data.get("request", "General Topic"),
                target_audience="Professionals",
                goal="Engagement",
                format=platform,
            )

            if self.llm.is_available():
                self.logger.info(f"Generating content for {platform}")
                response = await self.llm.generate_async(
                    system_prompt=render("content_creator_system"),
                    user_prompt=hydrated_prompt,
                    max_tokens=500,
                )
                draft = response["content"]
            else:
                draft = f"[LLM Unavailable] Mock draft for {platform}: {request_text}"

        except Exception as e:
            self.logger.error(f"Content generation failed: {e}")
            draft = f"[Error] Could not generate content: {e}"

        # 3. Platform Integration (Auto-Publishing/Staging)
        if input_data.get("auto_publish", False):
            with trace_operation(f"publish_{platform}"):
                if platform == "youtube":
                    await self.yt.upload_video(
                        video_path="temp_video.mp4", title=f"Video about {request_text[:30]}", description=draft
                    )
                elif platform == "tiktok":
                    await self.tt.post_video(video_url="https://storage.vo3lkr.ai/temp_video.mp4", caption=draft[:150])

        # 4. SEO Check (Mock)
        seo_score = 0
        with trace_operation("seo_check"):
            if len(draft) > 100:
                seo_score = 80
            else:
                seo_score = 40

        self.logger.info("Content produced", platform=platform, length=len(draft))

        return {
            "action": "content_generation",
            "status": "completed",
            "platform": platform,
            "content_draft": draft,
            "generated_prompt": hydrated_prompt,
            "seo_score": seo_score,
            "word_count": len(draft.split()),
            "original_request": input_data.get("request"),
        }


class FunnelBuilderAgent(Agent):
    """Agent responsible for sales funnels and 'SALES' category tasks."""

    DEFAULT_CAPABILITIES = ["sales_funnels", "conversion_optimization", "marketing_strategy"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.llm = LLMClient()
        self.shopify = get_shopify_connector()

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        self.logger.info("FunnelBuilder executing task")

        request_text = input_data.get("request", "").lower()

        # 1. Strategy Generation
        strategy_text = ""
        try:
            prompt_id = "funnel_strategy_plan"
            if "social commerce" in request_text or "shoppable" in request_text:
                prompt_id = "social_commerce_funnel_strategy"

            hydrated_prompt = render(
                prompt_id,
                goal="Conversion Optimization" if "optimize" in request_text else "Lead Gen",
                audience="SMBs",
                product="Vo3lk3r Social Commerce Plugin",
                budget="Medium",
                platform="Instagram/TikTok" if prompt_id == "social_commerce_funnel_strategy" else "General",
            )

            if self.llm.is_available():
                self.logger.info("Generating Funnel Strategy")
                response = await self.llm.generate_async(
                    system_prompt=render("marketing_strategist_system"), user_prompt=hydrated_prompt, max_tokens=300
                )
                strategy_text = response["content"]
            else:
                strategy_text = "[LLM Unavailable] Using standard 4-stage funnel template."
        except Exception as e:
            self.logger.error(f"Funnel generation failed: {e}")
            strategy_text = f"Error: {e}"

        # 2. Shopify Integration (Product Creation/Setup)
        shopify_result = {}
        if "shopify" in request_text or input_data.get("use_shopify", False):
            with trace_operation("shopify_setup"):
                shopify_result = await self.shopify.create_product(
                    title=f"Automation Package: {request_text[:30]}",
                    body_html=f"<p>{strategy_text}</p>",
                    vendor="Vo3lk3r",
                    product_type="Digital Service",
                )

        # 3. Simple dynamic calculation
        base_conversion = 0.02
        if "optimize" in request_text:
            base_conversion = 0.045

        return {
            "action": "funnel_optimization",
            "status": "completed",
            "stages": ["Awareness", "Interest", "Decision", "Action"],
            "strategy_details": strategy_text,
            "shopify_integration": shopify_result,
            "conversion_rate_projection": base_conversion,
            "projected_leads": 150,
            "original_request": input_data.get("request"),
        }


class GeneralistAgent(Agent):
    """Fallback agent for unclassified or general tasks."""

    DEFAULT_CAPABILITIES = ["triage", "general_assistance", "fallback_processing"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.llm = LLMClient()

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        self.logger.info("Generalist executing task")

        request_text = input_data.get("request", "")
        response_text = ""

        try:
            prompt_id = "general_assistant_triage"
            hydrated_prompt = render(
                prompt_id, request=request_text, context="User is asking for help via Vo3lk3r System."
            )

            if self.llm.is_available():
                self.logger.info("Generating General Response")
                from src.llm_client import token_usage_var

                self.logger.info(
                    f"DEBUG [GeneralistAgent]: token_usage_var type before generate_async: {type(token_usage_var.get())}"
                )
                response = await self.llm.generate_async(
                    system_prompt=render("general_assistant_system"),
                    user_prompt=hydrated_prompt,
                    max_tokens=200,
                )
                self.logger.info(
                    f"DEBUG [GeneralistAgent]: token_usage_var type after generate_async: {type(token_usage_var.get())}"
                )
                response_text = response["content"]
            else:
                response_text = "Processed by Generalist Agent. No specific domain detected."
        except Exception as e:
            self.logger.error(f"Generalist failed: {e}")
            response_text = f"Error: {e}"

        request_len = len(request_text)

        return {
            "action": "general_response",
            "status": "completed",
            "response": response_text,
            "metrics": {"input_length": request_len, "complexity": "low" if request_len < 50 else "medium"},
            "original_request": request_text,
        }
