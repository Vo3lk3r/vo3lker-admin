"""
Advanced Streamlit Dashboard for Vo3lk3r.
Phase 19: Visualisierung & Remote Control.
"""

import asyncio
import json
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

# Add project root to path for imports
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))

import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import streamlit as st  # noqa: E402
from streamlit_agraph import Config, Edge, Node, agraph  # noqa: E402

from src.agent_orchestrator import AgentOrchestrator  # noqa: E402
from src.agents.base import AgentConfig  # noqa: E402
from src.agents.goal_decomposition import GoalDecompositionAgent  # noqa: E402
from src.agents.implementations import (  # noqa: E402
    ContentProducerAgent,
    DevOpsEngineerAgent,
    FinanceControllerAgent,
    FunnelBuilderAgent,
    GeneralistAgent,
    LegalNavigatorAgent,
)
from src.config import settings  # noqa: E402
from src.governance.alignment_twin import get_alignment_twin  # noqa: E402
from src.governance.recovery import get_recovery_engine  # noqa: E402
from src.governance.singularity import get_alignment_monitor, get_ethics_manager  # noqa: E402
from src.optimization.meta_optimizer import MetaOptimizer  # noqa: E402
from src.orchestration.global_manager import GlobalWorkflowManager  # noqa: E402
from src.orchestration.knowledge_mesh import get_knowledge_mesh  # noqa: E402
from src.shared_state import get_shared_state_manager  # noqa: E402

OPTIONAL_IMPORT_ERRORS: dict[str, str] = {}
AGRAPH_AVAILABLE = bool(agraph)

# Triggering Streamlit refresh
st.set_page_config(
    page_title="Vo3lk3r Control Center",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Authentication ---

SENSITIVE_STATE_KEYS = {"secrets", "api_keys", "passwords", "tokens", "credentials"}


def redact_state(state: Any) -> Any:
    """Recursively redact sensitive keys from state."""
    if not isinstance(state, dict):
        return state

    redacted = {}
    for k, v in state.items():
        if k.lower() in SENSITIVE_STATE_KEYS:
            redacted[k] = "[REDACTED]"
        elif isinstance(v, dict):
            redacted[k] = redact_state(v)
        elif isinstance(v, list):
            redacted[k] = [redact_state(i) if isinstance(i, dict) else i for i in v]
        else:
            redacted[k] = v
    return redacted


def check_auth():
    """Simple password protection for the dashboard."""
    if not settings.dashboard_auth_enabled:
        return True

    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    if st.session_state.authenticated:
        return True

    st.title("🤖 Vo3lk3r Login")

    with st.form("login"):
        user = st.text_input("Username", value=settings.dashboard_user)
        password = st.text_input("Password", type="password")
        submit = st.form_submit_button("Login")

        if submit:
            if user == settings.dashboard_user and password == settings.dashboard_password:
                st.session_state.authenticated = True
                st.success("Login successful!")
                time.sleep(0.5)
                st.rerun()
            else:
                st.error("Invalid username or password.")
                if not settings.dashboard_password:
                    st.warning("Hint: VO3LK3R_DASHBOARD_PASSWORD is not set in environment.")

    return False


# --- Global State & Initialization ---


@st.cache_resource
def get_orchestrator():
    orchestrator = AgentOrchestrator()
    # Register default agents
    agents_to_reg = [
        ("legal_nav", LegalNavigatorAgent, "LEGAL_NAVIGATOR"),
        ("finance_ctrl", FinanceControllerAgent, "FINANCE_CONTROLLER"),
        ("devops", DevOpsEngineerAgent, "DEVOPS_ENGINEER"),
        ("content", ContentProducerAgent, "CONTENT_PRODUCER"),
        ("funnel", FunnelBuilderAgent, "FUNNEL_BUILDER"),
        ("generalist", GeneralistAgent, "GENERALIST"),
        ("goal_architect", GoalDecompositionAgent, "GOAL_ARCHITECT"),
    ]
    for name, cls, agent_type in agents_to_reg:
        config = AgentConfig(name=name, agent_type=agent_type)
        instance = cls(config)
        orchestrator.register_agent(name, instance, use_smart_retry=True)

    # Register Neural Synthesizers (optional dependency chain)
    try:
        from src.agents.neural_synthesis import (
            get_multi_swarm_orchestrator,
            get_multi_synthesis_agent,
            get_synthesis_agent,
        )

        orchestrator.register_agent("neural_synthesizer", get_synthesis_agent())
        orchestrator.register_agent("multi_neural_synthesizer", get_multi_synthesis_agent())
        orchestrator.register_agent("multi_swarm_orchestrator", get_multi_swarm_orchestrator())
    except Exception as exc:
        OPTIONAL_IMPORT_ERRORS["neural_synthesis"] = f"{type(exc).__name__}: {exc}"

    return orchestrator


def get_event_loop():
    try:
        return asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        return loop


def _load_stress_modules():
    try:
        from src.testing.stress_automation import get_stress_automation
        from src.testing.stress_tester import EcosystemStressTester

        return get_stress_automation, EcosystemStressTester
    except Exception as exc:
        OPTIONAL_IMPORT_ERRORS["stress_testing"] = f"{type(exc).__name__}: {exc}"
        return None


def _neural_synthesis_available(orchestrator) -> bool:
    required = ["neural_synthesizer", "multi_neural_synthesizer", "multi_swarm_orchestrator"]
    missing = [name for name in required if name not in orchestrator._agents]
    if missing:
        st.warning(f"Neural synthesis agents unavailable: {', '.join(missing)}")
        err = OPTIONAL_IMPORT_ERRORS.get("neural_synthesis")
        if err:
            st.code(err)
        return False
    return True


# --- UI Components ---


def render_sidebar():
    st.sidebar.title("🤖 Vo3lk3r v2.0")
    st.sidebar.markdown("---")

    page = st.sidebar.radio(
        "Navigation",
        [
            "Dashboard",
            "Workflow Control",
            "Autonomous Architect",
            "Global Ecosystem",
            "Self-Evolution",
            "Neural Synthesis Lab",
            "Singularity Governance",
            "Ecosystem Stress Test",
            "State Inspector",
            "Evaluations",
            "Roadmap",
        ],
        index=0,
    )

    st.sidebar.markdown("---")
    st.sidebar.info(f"Mode: Phase 19 (Control Center)\nServer: {settings.mcp_server_name}")

    return page


def show_dashboard(orchestrator):
    st.header("📊 System Dashboard")

    # Summary Metrics
    col1, col2, col3 = st.columns(3)

    state = orchestrator.get_state()
    history = orchestrator._state.get_history(limit=100)

    col1.metric("Registered Agents", len(orchestrator._agents))
    col2.metric("State Version", len(history))
    col3.metric("State Keys", len(state))

    # Recent activity
    st.subheader("🕒 Recent Activity")
    if history:
        df_history = pd.DataFrame(
            [
                {
                    "Version": h.version,
                    "Timestamp": datetime.fromtimestamp(h.timestamp).strftime("%H:%M:%S"),
                    "Agent": h.agent_name,
                    "Change": h.change_summary,
                }
                for h in history[:10]
            ]
        )
        st.table(df_history)
    else:
        st.write("No activity recorded yet.")

    # Visualization: Dependency Graph
    st.subheader("🕸️ Agent Dependency Graph")
    if not AGRAPH_AVAILABLE:
        st.info("Dependency graph requires streamlit-agraph. Install with `pip install streamlit-agraph`.")
        err = OPTIONAL_IMPORT_ERRORS.get("streamlit_agraph")
        if err:
            st.code(err)
    else:
        nodes = []
        edges = []

        for name, node in orchestrator._agents.items():
            nodes.append(Node(id=name, label=name, size=25, shape="circular"))
            for dep in node.depends_on:
                edges.append(Edge(source=dep, target=name, label="depends"))

        config = Config(width=800, height=400, directed=True, physics=True)
        agraph(nodes=nodes, edges=edges, config=config)


def show_workflow_control(orchestrator):
    st.header("🚀 Workflow Control")

    with st.form("workflow_form"):
        available_agents = list(orchestrator._agents.keys())
        selected_agents = st.multiselect("Select Agents for Workflow", available_agents, default=available_agents[:1])

        initial_state_str = st.text_area("Initial State (JSON)", value='{"request": "Hello Vo3lk3r"}')

        submit = st.form_submit_button("Launch Workflow")

    if submit:
        try:
            initial_state = json.loads(initial_state_str)

            with st.status("Executing workflow...", expanded=True) as status:
                st.write(f"Starting agents: {', '.join(selected_agents)}")

                loop = get_event_loop()
                result = loop.run_until_complete(
                    orchestrator.run_workflow(workflow=selected_agents, initial_state=initial_state)
                )

                if result.success:
                    status.update(label="Workflow Succeeded! ✅", state="complete")
                    st.success(f"Completed in {result.total_duration_seconds:.2f}s")
                else:
                    status.update(label="Workflow Failed! ❌", state="error")
                    st.error(f"Error: {result.error}")

                st.subheader("Workflow Results")
                st.json(result.agent_results)

        except json.JSONDecodeError:
            st.error("Invalid JSON in Initial State.")
        except Exception as e:
            st.error(f"Workflow Error: {str(e)}")


def show_autonomous_architect(orchestrator):
    st.header("🧠 Autonomous Architect (Phase 21)")
    st.info("The GoalDecompositionAgent analyzes high-level goals and generates executable DAGs.")

    with st.form("goal_form"):
        goal = st.text_area(
            "High-Level Goal",
            placeholder="e.g., 'Analysiere die Finanzen von Januar, erstelle einen Content-Plan für LinkedIn basierend auf den Trends und prüfe die rechtlichen Fristen.'",
        )
        submit_goal = st.form_submit_button("Decompose Goal")

    if submit_goal:
        if not goal:
            st.warning("Please enter a goal.")
            return

        with st.status("Decomposing goal into executable steps...") as status:
            # Prepare available agents map
            available_agents = {name: node.agent for name, node in orchestrator._agents.items()}

            loop = get_event_loop()
            # We run the goal_architect agent directly
            architect_node = orchestrator._agents.get("goal_architect")
            if not architect_node:
                st.error("GoalDecompositionAgent (goal_architect) not registered.")
                return

            result = loop.run_until_complete(
                architect_node.agent.run({"goal": goal, "available_agents": available_agents})
            )

            if result.status == "success":
                plan = result.output.get("plan", {})
                st.session_state.last_plan = plan
                status.update(label="Plan Generated! 🎯", state="complete")
            else:
                st.error(f"Decomposition failed: {result.error}")
                status.update(label="Decomposition Failed", state="error")

    if "last_plan" in st.session_state:
        plan = st.session_state.last_plan
        st.subheader("Generated Execution Plan")

        # Display steps in a table
        steps_df = pd.DataFrame(plan.get("steps", []))
        st.table(steps_df)

        # Visualization: Dynamic DAG
        st.subheader("🕸️ Dynamic DAG Visualization")
        if not AGRAPH_AVAILABLE:
            st.info("DAG visualization requires streamlit-agraph. Install with `pip install streamlit-agraph`.")
            err = OPTIONAL_IMPORT_ERRORS.get("streamlit_agraph")
            if err:
                st.code(err)
        else:
            nodes = []
            edges = []
            for step in plan.get("steps", []):
                nodes.append(Node(id=step["id"], label=f"{step['id']}\n({step['agent']})", size=25))

            for step_id, deps in plan.get("dependencies", {}).items():
                for dep in deps:
                    edges.append(Edge(source=dep, target=step_id))

            config = Config(width=800, height=400, directed=True, physics=True)
            agraph(nodes=nodes, edges=edges, config=config)

        if st.button("🚀 Execute Autonomous Plan"):
            try:
                with st.status("Executing autonomous plan...", expanded=True) as status:
                    loop = get_event_loop()
                    result = loop.run_until_complete(orchestrator.run_autonomous_plan(plan))

                    if result.success:
                        status.update(label="Autonomous Execution Succeeded! ✅", state="complete")
                        st.success(f"Completed in {result.total_duration_seconds:.2f}s")
                    else:
                        status.update(label="Autonomous Execution Failed! ❌", state="error")
                        st.error(f"Error: {result.error}")

                    st.subheader("Execution Results")
                    st.json(result.agent_results)
            except Exception as e:
                st.error(f"Execution Error: {str(e)}")


def show_global_ecosystem():
    st.header("🌐 Global Ecosystem Orchestration (Phase 24)")
    st.info("Manage and coordinate agents across federated repositories.")

    global_manager = GlobalWorkflowManager()

    st.subheader("Ecosystem Nodes")
    for name, node in global_manager.nodes.items():
        with st.expander(f"Node: {name} ({'Local' if node.is_local else 'Remote'})"):
            st.write(f"**Path:** `{node.path}`")
            if not node.is_local and st.button(f"Ping Node {name}", key=f"ping_{name}"):
                # Simple check if repo exists
                if node.path.exists():
                    st.success("Node reachable (File system)")
                else:
                    st.error("Node path not found")

    st.subheader("Global Workflow Trigger")
    with st.form("global_workflow_form"):
        st.write("Define a cross-repo workflow:")

        # Simple UI for 2-step workflow for now
        col1, col2 = st.columns(2)
        with col1:
            st.write("**Step 1**")
            node1 = st.selectbox("Node", list(global_manager.nodes.keys()), key="node1")
            agent1 = st.selectbox(
                "Agent", ["legal_nav", "finance_ctrl", "devops", "content", "funnel", "generalist"], key="agent1"
            )

        with col2:
            st.write("**Step 2**")
            node2 = st.selectbox("Node", list(global_manager.nodes.keys()), key="node2")
            agent2 = st.selectbox(
                "Agent", ["legal_nav", "finance_ctrl", "devops", "content", "funnel", "generalist"], key="agent2"
            )

        goal = st.text_input("Global Goal", "Analyze cross-project compliance")

        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            launch_manual = st.form_submit_button("🚀 Launch Manual Workflow")
        with col_btn2:
            launch_auto = st.form_submit_button("🤖 Launch Autonomous Global Workflow")

        if launch_manual or launch_auto:
            with st.status("Executing Global Workflow...") as status:
                loop = get_event_loop()

                if launch_auto:
                    st.write("Autonomously assigning nodes and decomposing goal...")
                    steps = loop.run_until_complete(global_manager.decompose_and_assign(goal))
                    st.write("**Generated Plan:**")
                    st.json(steps)
                else:
                    steps = [{"agent": agent1, "node": node1}, {"agent": agent2, "node": node2}]

                result = loop.run_until_complete(
                    global_manager.run_global_workflow(steps=steps, initial_state={"goal": goal})
                )

                if result.success:
                    st.success("Global Workflow Completed Successfully")
                    st.json(result.agent_results)
                    status.update(label="Workflow Complete", state="complete")
                else:
                    st.error(f"Global Workflow Failed: {result.error}")
                    status.update(label="Workflow Failed", state="error")

    # --- Knowledge Mesh Section ---
    st.markdown("---")
    st.subheader("🕸️ Knowledge Mesh (Phase 29)")
    st.info("Federated cognitive patterns and learned insights shared across nodes.")

    mesh = get_knowledge_mesh()

    col1, col2 = st.columns([1, 3])
    with col1:
        if st.button("🔄 Sync Mesh with Nodes"):
            mesh.sync_mesh()
            st.success("Mesh synchronized!")
            st.rerun()

        st.write(f"**Total Patterns:** {len(mesh.patterns)}")
        st.write(f"**Source:** {settings.output_dir.name}")

        with st.expander("➕ Register Pattern"), st.form("new_pattern"):
            p_type = st.selectbox("Type", ["failure_mode", "optimization", "compliance", "insight"])
            p_desc = st.text_area("Description")
            p_meta = st.text_area("Metadata (JSON)", value="{}")
            if st.form_submit_button("Register"):
                try:
                    meta = json.loads(p_meta)
                    mesh.register_pattern(p_type, p_desc, meta)
                    st.success("Pattern registered!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error: {e}")

    with col2:
        if mesh.patterns:
            df_patterns = pd.DataFrame(
                [
                    {
                        "ID": p.id,
                        "Type": p.pattern_type,
                        "Description": p.description,
                        "Source": p.source_repo,
                        "Timestamp": p.timestamp[:19].replace("T", " "),
                    }
                    for p in mesh.patterns
                ]
            )
            st.dataframe(df_patterns, use_container_width=True)
        else:
            st.write("No patterns registered in the mesh yet.")


def show_self_evolution():
    st.header("🔄 Recursive Self-Evolution (Phase 23)")
    st.info("Autonomous Prompt Optimization: Analyzes agent performance and refines prompt templates automatically.")

    optimizer = MetaOptimizer()

    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔍 Run Evolution Cycle"):
            with st.status("Analyzing performance & evolving prompts...") as status:
                loop = get_event_loop()
                results = loop.run_until_complete(optimizer.run_prompt_evolution())

                if results:
                    st.session_state.evolution_results = results
                    status.update(label=f"Evolution Complete: {len(results)} suggestions", state="complete")
                else:
                    st.info("No evolution suggestions found. Performance is within limits.")
                    status.update(label="Evolution Complete: No changes needed", state="complete")

    with col2:
        st.write(f"**Auto-Apply:** {'✅ Enabled' if settings.auto_optimize_prompts else '❌ Disabled'}")

    if "evolution_results" in st.session_state:
        results = st.session_state.evolution_results
        for agent_id, data in results.items():
            with st.expander(f"Evolution for: {agent_id} ({data['status']})"):
                st.write("**Analysis:**")
                st.write(data["analysis"])

                # We don't have the old prompt easily here without loading it again,
                # but we can show the new one
                st.write("**New Optimized Prompt:**")
                st.code(data["new_prompt"], language="markdown")

                if (
                    data["status"] == "proposed"
                    and st.button(f"Apply Evolution for {agent_id}", key=f"apply_{agent_id}")
                    and optimizer.prompt_opt.apply_optimization(agent_id, data["new_prompt"])
                ):
                    st.success(f"Applied optimization for {agent_id}!")
                    data["status"] = "applied"
                    st.rerun()


def show_neural_synthesis_lab(orchestrator):
    st.header("🧠 Neural Synthesis Lab")

    if not _neural_synthesis_available(orchestrator):
        return

    tab1, tab2, tab3 = st.tabs(
        ["Hybrid Agent (P33-35)", "Multi-Agent Team (P36-39)", "Multi-Swarm Orchestration (P40)"]
    )

    available_agents = [
        name
        for name in orchestrator._agents
        if name not in ["neural_synthesizer", "multi_neural_synthesizer", "multi_swarm_orchestrator"]
    ]

    with tab1:
        st.subheader("Single Hybrid Agent Synthesis")
        st.info("Fuse the cognitive strengths of multiple agents into a specialized hybrid.")

        with st.form("synthesis_form"):
            use_autonomous = st.checkbox("Autonomous Agent Selection", value=True)
            selected = st.multiselect("Manual Source Agents", available_agents, disabled=use_autonomous)
            target_task = st.text_area(
                "Target Task", "Erstelle eine steueroptimierte Content-Strategie für ein Krypto-Startup."
            )
            submit = st.form_submit_button("🚀 Synthesize & Execute")

        if submit:
            with st.status("Performing neural synthesis...") as status:
                loop = get_event_loop()
                synthesizer = orchestrator._agents.get("neural_synthesizer")
                if not synthesizer:
                    st.error("Neural synthesizer agent is not available.")
                    return
                input_data = {"task": target_task, "available_agents": available_agents}
                if not use_autonomous:
                    input_data["agents"] = selected

                result = loop.run_until_complete(synthesizer.agent.run(input_data))
                if result.status == "success":
                    st.success("Synthesis Successful!")
                    show_synthesis_results(result, target_task)
                    status.update(label="Complete", state="complete")
                else:
                    st.error(f"Failed: {result.error}")

    with tab2:
        st.subheader("Autonomous Multi-Agent Team Synthesis")
        st.info("Decompose complex goals into a specialized team of synthesized agents.")

        with st.form("multi_synth_form"):
            complex_goal = st.text_area(
                "Complex Goal",
                "Build a secure fintech platform with NY state legal compliance and high-performance trading engine.",
            )
            submit_multi = st.form_submit_button("🚀 Synthesize Team")

        if submit_multi:
            with st.status("Synthesizing multi-agent team...") as status:
                loop = get_event_loop()
                multi_synthesizer = orchestrator._agents.get("multi_neural_synthesizer")
                if not multi_synthesizer:
                    st.error("Multi-synthesizer agent is not available.")
                    return

                result = loop.run_until_complete(
                    multi_synthesizer.agent.run({"goal": complex_goal, "available_agents": available_agents})
                )

                if result.status == "success":
                    team_data = result.output.get("team", [])
                    team_size = len(team_data)
                    avg_resonance = (
                        sum(m.get("synthesis_result", {}).get("resonance", {}).get("score", 0) for m in team_data)
                        / team_size
                        if team_size > 0
                        else 0
                    )

                    st.success(f"Team of {team_size} Specialists Synthesized!")

                    # Aggregated Metrics
                    m1, m2, m3 = st.columns(3)
                    m1.metric("Team Size", team_size)
                    m2.metric("Avg Resonance", f"{avg_resonance:.2f}")
                    m3.metric("Status", "Operational" if avg_resonance > 0.6 else "Sub-optimal")

                    # Team Comparison
                    if team_size > 0:
                        st.subheader("Team Resonance Analysis")
                        member_names = [m["role"] for m in team_data]
                        member_scores = [
                            m.get("synthesis_result", {}).get("resonance", {}).get("score", 0) for m in team_data
                        ]
                        st.bar_chart(dict(zip(member_names, member_scores, strict=False)))

                    # Phase 37: Neural Swarm Intelligence
                    swarm_data = result.output.get("swarm_intelligence", {})
                    if swarm_data:
                        st.subheader("🐝 Neural Swarm Intelligence (Phase 37)")
                        sc1, sc2 = st.columns([1, 2])
                        with sc1:
                            consensus = swarm_data.get("swarm_consensus", 0.0)
                            st.metric(
                                "Swarm Consensus",
                                f"{consensus * 100:.1f}%",
                                delta="High" if consensus > 0.8 else "Low",
                                delta_color="normal" if consensus > 0.8 else "inverse",
                            )
                            st.write(f"**Status:** {swarm_data.get('status', 'unknown').title()}")

                        with sc2, st.expander("Global Swarm Findings"):
                            for finding in swarm_data.get("global_findings", []):
                                st.write(f"- {finding}")

                        with st.expander("Peer-Review Details"):
                            for review in swarm_data.get("peer_reviews", []):
                                st.write(f"**From: {review['from_role']}**")
                                st.json(review["review"])

                    # Phase 38: Swarm Evolution & Memory
                    evolution_data = result.output.get("swarm_evolution", {})
                    if evolution_data:
                        st.subheader("🧬 Swarm Evolution & Memory (Phase 38)")
                        ec1, ec2 = st.columns([1, 2])
                        with ec1:
                            conf = evolution_data.get("evolution_confidence", 0.0)
                            st.metric("Evolution Confidence", f"{conf * 100:.1f}%")
                            st.write("**Agent Archetypes:**")
                            for arch in evolution_data.get("recommended_agent_archetypes", []):
                                st.markdown(f"- `{arch}`")

                        with ec2:
                            st.write("**Evolved Decomposition Strategy:**")
                            st.info(evolution_data.get("evolved_decomposition_strategy", "N/A"))

                    # Phase 39: Neural Swarm Governance
                    gov_data = result.output.get("swarm_governance", {})
                    if gov_data:
                        st.subheader("⚖️ Swarm Governance & Ethics (Phase 39)")
                        gc1, gc2 = st.columns(2)

                        arch_audit = gov_data.get("architecture_audit", {})
                        with gc1:
                            st.write("**Architecture Audit:**")
                            is_approved = arch_audit.get("is_approved", False)
                            st.metric(
                                "Approval Status",
                                "APPROVED" if is_approved else "BLOCKED",
                                delta=arch_audit.get("risk_level", "low"),
                                delta_color="inverse" if not is_approved else "normal",
                            )
                            with st.expander("Architecture Findings"):
                                for finding in arch_audit.get("findings", []):
                                    st.warning(finding)

                        out_audit = gov_data.get("output_audit", {})
                        with gc2:
                            st.write("**Output Consensus Audit:**")
                            safe = out_audit.get("is_safe", False)
                            score = out_audit.get("alignment_score", 0.0)
                            st.metric(
                                "Ethical Alignment",
                                f"{score * 100:.1f}%",
                                delta="SAFE" if safe else "DANGEROUS",
                                delta_color="normal" if safe else "inverse",
                            )
                            st.info(f"Alignment Level: {out_audit.get('level', 'N/A')}")
                            with st.expander("Governance Concerns"):
                                for concern in out_audit.get("concerns", []):
                                    st.error(concern)

                    # Team Report (New in Phase 36)
                    team_report = result.output.get("team_report", {})
                    if team_report:
                        st.subheader("📋 Team Aggregator Report")
                        with st.container(border=True):
                            if isinstance(team_report, dict):
                                for key, val in team_report.items():
                                    st.write(f"**{key.replace('_', ' ').title()}:**")
                                    st.write(val)
                            else:
                                st.write(team_report)

                    for member in team_data:
                        with st.expander(f"👤 Specialist: {member['role']}"):
                            st.write(f"**Focus:** {member['sub_task']}")
                            res = member["synthesis_result"]
                            if res["status"] == "success":
                                st.code(res["hybrid_prompt"][:200] + "...", language="markdown")
                                st.json(res["result"])
                                score = res.get("resonance", {}).get("score", 0)
                                st.progress(score, text=f"Resonance: {score:.2f}")
                            else:
                                st.error(f"Synthesis failed: {res.get('error')}")

                    status.update(label="Team Ready", state="complete")
                else:
                    st.error(f"Multi-synthesis failed: {result.error}")

    with tab3:
        st.subheader("Phase 40: Multi-Swarm Orchestration")
        st.info("Coordinate multiple specialized swarms for massive, multi-domain goals.")

        with st.form("multi_swarm_form"):
            massive_goal = st.text_area(
                "Massive Goal",
                "Launch a global digital bank: Technical infrastructure, Legal/Compliance in 5 countries, and Marketing Strategy.",
            )
            submit_swarm = st.form_submit_button("🚀 Orchestrate Multi-Swarm")

        if submit_swarm:
            with st.status("Orchestrating multiple specialized swarms...") as status:
                loop = get_event_loop()
                orchestrator_node = orchestrator._agents.get("multi_swarm_orchestrator")
                if not orchestrator_node:
                    st.error("Multi-swarm orchestrator agent is not available.")
                    return

                result = loop.run_until_complete(
                    orchestrator_node.agent.run({"goal": massive_goal, "available_agents": available_agents})
                )

                if result.status == "success":
                    st.success("Multi-Swarm Workflow Completed!")

                    # 1. Global Coordination Results
                    coord = result.output.get("global_coordination", {})
                    st.subheader("🌍 Global Coordination Strategy")
                    st.markdown(f"**Strategy:** {coord.get('global_strategy', 'N/A')}")

                    c1, c2, c3 = st.columns(3)
                    c1.metric("Global Confidence", f"{coord.get('global_confidence', 0.0) * 100:.1f}%")
                    c2.metric("Domains", len(result.output.get("domains", [])))
                    c3.metric("Status", "Synchronized")

                    with st.expander("Synergies & Resolved Conflicts"):
                        st.write("**Domain Synergies:**")
                        for syn in coord.get("domain_synergies", []):
                            st.success(f"- {syn}")
                        st.write("**Resolved Conflicts:**")
                        for con in coord.get("resolved_conflicts", []):
                            st.warning(f"- {con}")

                    # 2. Domain Breakdowns
                    st.subheader("🏰 Specialized Swarm Domains")
                    swarm_results = result.output.get("swarm_results", {})
                    for domain_name, domain_res in swarm_results.items():
                        with st.expander(f"📦 Domain: {domain_name}"):
                            if "error" in domain_res:
                                st.error(f"Swarm Error: {domain_res['error']}")
                            else:
                                st.write("**Swarm Findings:**")
                                st.json(domain_res.get("swarm_intelligence", {}))
                                st.write("**Team Report:**")
                                st.write(domain_res.get("team_report", "N/A"))

                    # 3. Multi-Swarm Governance
                    gov = result.output.get("governance_audit", {})
                    if gov:
                        st.subheader("🛡️ Multi-Swarm Governance")
                        st.info(f"Audit Result: {'APPROVED' if gov.get('is_approved') else 'BLOCKED'}")
                        st.write(f"Risk Level: {gov.get('risk_level', 'N/A')}")
                        with st.expander("Audit Findings"):
                            for finding in gov.get("findings", []):
                                st.write(f"- {finding}")

                    # 4. Phase 41: Federated Learning Insights
                    insights = result.output.get("federated_insights", [])
                    if insights:
                        st.subheader("🌐 Federated Learning Insights (Phase 41)")
                        for insight in insights:
                            with st.container(border=True):
                                c1, c2 = st.columns([3, 1])
                                with c1:
                                    st.write(
                                        f"**{insight.get('source_domain')} → {', '.join(insight.get('target_domains', []))}**"
                                    )
                                    st.info(insight.get("insight"))
                                with c2:
                                    conf = insight.get("confidence", 0.0)
                                    st.metric("Confidence", f"{conf * 100:.1f}%")

                    # 5. Phase 42: Swarm Optimization Data
                    opt = result.output.get("optimization_data", {})
                    if opt:
                        st.subheader("⚡ Autonomous Swarm Optimization (Phase 42)")
                        with st.container(border=True):
                            o1, o2, o3 = st.columns(3)
                            o1.metric("Recommended Team Size", opt.get("recommended_team_size", "N/A"))
                            o2.metric("Expected Improvement", f"{opt.get('expected_improvement', 0.0) * 100:.1f}%")
                            o3.metric("Priority Archetypes", len(opt.get("priority_archetypes", [])))

                            st.write(f"**Optimization Strategy:** {opt.get('optimization_strategy', 'N/A')}")
                            if opt.get("priority_archetypes"):
                                st.write(f"**Priority Archetypes:** {', '.join(opt.get('priority_archetypes', []))}")

                    # 6. Phase 43: Cross-Repo Swarm Synchronization
                    sync = result.output.get("sync_results", {})
                    if sync:
                        st.subheader("🔄 Cross-Repo Swarm Synchronization (Phase 43)")
                        with st.container(border=True):
                            s1, s2 = st.columns([3, 1])
                            with s1:
                                if sync.get("conflict_detected"):
                                    st.error("⚠️ CONFLICT DETECTED with external repositories!")
                                else:
                                    st.success("✅ State synchronized across repositories.")

                                updates = sync.get("external_updates", [])
                                if updates:
                                    st.write("**External Insights Merged:**")
                                    for up in updates:
                                        st.write(f"- {up}")
                            with s2:
                                st.metric("Sync Score", f"{sync.get('sync_score', 0.0) * 100:.1f}%")

                    # 7. Phase 44: Swarm-based Predictive Threat Modeling
                    threats = result.output.get("threat_model", {})
                    if threats:
                        st.subheader("🛡️ Swarm-based Predictive Threat Modeling (Phase 44)")
                        with st.container(border=True):
                            t1, t2 = st.columns([3, 1])
                            with t1:
                                risk = threats.get("risk_score", 0.0)
                                if risk > 0.7:
                                    st.error(f"CRITICAL RISK DETECTED: {risk * 100:.1f}%")
                                elif risk > 0.3:
                                    st.warning(f"MEDIUM RISK DETECTED: {risk * 100:.1f}%")
                                else:
                                    st.success(f"LOW RISK DETECTED: {risk * 100:.1f}%")

                                if threats.get("vulnerabilities"):
                                    st.write("**Potential Vulnerabilities:**")
                                    for v in threats.get("vulnerabilities", []):
                                        st.write(f"- {v}")

                                if threats.get("mitigation_strategies"):
                                    st.write("**Mitigation Strategies:**")
                                    for m in threats.get("mitigation_strategies", []):
                                        st.info(f"Mitigation: {m}")
                            with t2:
                                st.metric("Threat Risk Score", f"{threats.get('risk_score', 0.0) * 100:.1f}%")
                                st.write(f"**Predicted Threats:** {len(threats.get('predicted_threats', []))}")

                    # 8. Phase 45: Autonomous Swarm Self-Healing
                    healing = result.output.get("healing_data", {})
                    if healing:
                        st.subheader("🩹 Autonomous Swarm Self-Healing (Phase 45)")
                        with st.container(border=True):
                            h1, h2 = st.columns([3, 1])
                            with h1:
                                if healing.get("auto_patched"):
                                    st.success("✨ AUTO-PATCH APPLIED: System autonomously corrected issues.")
                                else:
                                    st.info("System analyzed issues; no automatic patch applicable.")

                                if healing.get("healing_actions"):
                                    st.write("**Executed/Proposed Healing Actions:**")
                                    for action in healing.get("healing_actions", []):
                                        st.write(f"- {action}")
                            with h2:
                                st.metric("Healing Confidence", f"{healing.get('healing_score', 0.0) * 100:.1f}%")

                    # 9. Phase 46: Swarm-based Neural Architecture Evolution
                    evolution = result.output.get("architecture_evolution", {})
                    if evolution:
                        st.subheader("🧬 Neural Architecture Evolution (Phase 46)")
                        with st.container(border=True):
                            ev1, ev2 = st.columns([3, 1])
                            with ev1:
                                if evolution.get("structural_changes"):
                                    st.write("**Proposed Structural Changes:**")
                                    for change in evolution.get("structural_changes", []):
                                        st.write(f"- 🏗️ {change}")

                                if evolution.get("new_roles"):
                                    st.write("**New Archetypes Identified:**")
                                    for role in evolution.get("new_roles", []):
                                        st.success(f"- 🎭 {role}")

                                if evolution.get("evolution_rationale"):
                                    st.info(f"**Rationale:** {evolution.get('evolution_rationale')}")
                            with ev2:
                                st.metric("Evolution Score", f"{evolution.get('evolution_score', 0.0) * 100:.1f}%")

                    # 10. Phase 47: Real-World Connector Framework
                    grounding = result.output.get("real_world_grounding", {})
                    if grounding:
                        st.subheader("🌐 Real-World Grounding (Phase 47)")
                        with st.container(border=True):
                            g1, g2 = st.columns([3, 1])
                            with g1:
                                if grounding.get("grounding_summary"):
                                    st.info(f"**Grounding Summary:** {grounding.get('grounding_summary')}")

                                if grounding.get("active_connectors"):
                                    st.write("**Active Connectors:**")
                                    st.write(", ".join([f"🔌 {c}" for c in grounding.get("active_connectors", [])]))

                            with g2:
                                if grounding.get("data_points"):
                                    st.metric("Data Points", len(grounding.get("data_points", [])))
                                else:
                                    # Fallback if structure is different
                                    st.metric("Connectors", len(grounding.get("active_connectors", [])))

                    # 11. Phase 48: Multi-Swarm Control Room
                    control_room = result.output.get("control_room_status", {})
                    if control_room:
                        st.subheader("🕹️ Multi-Swarm Control Room (Phase 48)")
                        with st.container(border=True):
                            c1, c2, c3 = st.columns([2, 1, 1])
                            with c1:
                                st.write(f"**Session ID:** `{result.output.get('session_id')}`")
                                st.write(f"**Current Phase:** {control_room.get('current_phase', 'Finalizing')}")
                                st.progress(
                                    control_room.get("progress", 1.0),
                                    text=f"Progress: {control_room.get('progress', 1.0) * 100:.0f}%",
                                )

                            with c2:
                                health_color = "green" if control_room.get("health") == "healthy" else "red"
                                st.markdown(
                                    f"**Health:** :{health_color}[{control_room.get('health', 'unknown').upper()}]"
                                )
                                st.write(f"**Status:** {control_room.get('status', 'completed')}")

                            with c3:
                                st.write(f"**Start:** {control_room.get('start_time', 'N/A')[:19]}")
                                if control_room.get("end_time"):
                                    st.write(f"**End:** {control_room.get('end_time')[:19]}")

                    # 12. Phase 49: Autonomous Economic Governance
                    economic_data = result.output.get("economic_governance", {})
                    if economic_data:
                        st.subheader("💰 Autonomous Economic Governance (Phase 49)")
                        with st.container(border=True):
                            c1, c2, c3 = st.columns(3)
                            budget = economic_data.get("status", {})
                            audit = economic_data.get("audit", {})

                            with c1:
                                st.metric("Token Budget", f"{budget.get('total_token_limit', 0):,}")
                                st.metric("Consumed", f"{budget.get('consumed_tokens', 0):,}")

                            with c2:
                                st.metric("Cost Limit", f"${budget.get('cost_threshold_usd', 0.0):.2f}")
                                st.metric("Actual Cost", f"${budget.get('actual_cost_usd', 0.0):.4f}")

                            with c3:
                                st.metric("Efficiency Score", f"{audit.get('efficiency_score', 0.0) * 100:.1f}%")
                                action = audit.get("governance_action", "unknown").upper()
                                action_color = "green" if action == "CONTINUE" else "orange"
                                st.markdown(f"**Action:** :{action_color}[{action}]")

                        with st.expander("Economic Rationale & Guidance"):
                            st.write(
                                f"**Rationale:** {economic_data.get('budget_plan', {}).get('economic_rationale', 'N/A')}"
                            )
                            st.write(f"**Guidance:** {audit.get('guidance', 'N/A')}")

                    status.update(label="Multi-Swarm Ready", state="complete")
                else:
                    st.error(f"Multi-Swarm Orchestration failed: {result.error}")
                    status.update(label="Failed", state="error")


def show_synthesis_results(result, target_task):
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.subheader("Selected Agents")
        st.write(", ".join(result.output.get("selected_agents", [])))
    with col2:
        st.subheader("Context Integration")
        st.write("✅ Active" if result.output.get("context_used") else "❌ Inactive")
    with col3:
        st.subheader("Recursive Depth")
        depth = result.output.get("recursive_depth", 0)
        st.metric("Depth", f"Level {depth}", help="Phase 35: Recursive Meta-Synthesis depth.")
    with col4:
        st.subheader("Resonance Score")
        resonance = result.output.get("resonance", {})
        score = resonance.get("score", 0.0)
        st.metric("Resonance", f"{score:.2f}", delta=f"{score - 0.7:.2f}" if score > 0 else None)

    if resonance:
        with st.expander("📊 Resonance & Evolution (Phases 34-35)"):
            r_col1, r_col2, r_col3 = st.columns(3)
            r_col1.progress(resonance.get("coherence", 0.0), text="Coherence")
            r_col2.progress(resonance.get("domain_alignment", 0.0), text="Domain Alignment")
            r_col3.progress(resonance.get("innovation", 0.0), text="Innovation")

            st.markdown("---")
            st.info(f"**Reason:** {resonance.get('reason', 'N/A')}")
            if resonance.get("feedback"):
                st.warning(f"**Feedback:** {resonance.get('feedback')}")

            domain = target_task.split()[0].lower()
            if score > 0.6:
                st.success(f"✨ Meta-Template Evolution: Strategy for '{domain}' has been evolved.")

    st.subheader("Synthesized Hybrid Prompt")
    with st.expander("View Neural Prompt"):
        st.code(result.output.get("hybrid_prompt", ""), language="markdown")

    st.subheader("Execution Result")
    st.json(result.output.get("result", {}))


def show_singularity_governance():
    st.header("⚖️ Singularity Governance & Alignment (Phase 25)")
    st.info("Ensuring autonomous agent actions remain safe, ethical, and aligned with user intentions.")

    ethics_manager = get_ethics_manager()
    alignment_monitor = get_alignment_monitor()
    recovery_engine = get_recovery_engine()

    # --- Recovery & Diagnostic (Phase 85) ---
    state_manager = get_shared_state_manager()
    interlock_status = state_manager.get("global:interlock:status")
    last_healing = state_manager.get("global:healing:last_action")

    if last_healing:
        st.success(
            f"🩹 **Last Autonomous Healing:** {last_healing.get('type')} at {datetime.fromtimestamp(last_healing.get('timestamp', 0)).strftime('%H:%M:%S')}"
        )

    if interlock_status == "HALTED":
        st.error("🚨 SYSTEM HALTED: Global Interlock Active")
        col_rec1, col_rec2, col_rec3 = st.columns([1, 1, 1])
        with col_rec1:
            if st.button("🔍 Run Autonomous Diagnosis"):
                loop = get_event_loop()
                diagnosis = loop.run_until_complete(recovery_engine.diagnose_halt())
                st.session_state.last_diagnosis = diagnosis
                st.rerun()

            if "last_diagnosis" in st.session_state:
                diag = st.session_state.last_diagnosis
                st.write("**Diagnosis Result:**")
                st.json(diag)
                st.info(f"💡 {diag['recommendation']}")

        with col_rec2:
            if st.button("🩹 Apply Self-Correction"):
                loop = get_event_loop()
                success = loop.run_until_complete(recovery_engine.apply_autonomous_corrections())
                if success:
                    st.success("Self-correction applied successfully.")
                else:
                    st.error("Self-correction failed or no corrections available.")
                st.rerun()

        with col_rec3:
            st.warning("Manual override required for restart if drift probability is high.")
            if st.button("♻️ Attempt Safe Restart"):
                loop = get_event_loop()
                success = loop.run_until_complete(recovery_engine.attempt_safe_restart())
                if success:
                    st.success("System resumed operation.")
                    st.rerun()
                else:
                    st.error("Restart blocked by safety constraints.")

    # --- Alignment Metrics ---
    st.subheader("Alignment Monitor")
    metrics = alignment_monitor.get_drift_metrics()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Status", metrics["status"].upper(), delta=None)
    col2.metric("Avg Alignment", f"{metrics['avg_alignment']:.2f}")
    col3.metric("Drift Prob", f"{metrics.get('drift_probability', 0.0) * 100:.1f}%")
    col4.metric("Total Checks", metrics["total_assessments"])

    # --- Quantum Prediction View ---
    st.subheader("🔮 Quantum Drift Prediction")
    prob = metrics.get("drift_probability", 0.0)

    if prob > 0.3:
        st.error(f"**CRITICAL DRIFT PROBABILITY:** {prob * 100:.1f}% chance of next action being non-compliant.")
    elif prob > 0.1:
        st.warning(f"**ELEVATED DRIFT PROBABILITY:** {prob * 100:.1f}%. Increasing monitoring frequency.")
    else:
        st.success(f"**STABLE ALIGNMENT:** Probabilistic drift is low ({prob * 100:.1f}%).")

    # --- Alignment Twin Simulator ---
    st.markdown("---")
    st.subheader("👯 Alignment Twin (Shadow Simulation)")
    st.info("Simulate potential future workflows in a 'shadow' environment to detect risks before execution.")

    twin = get_alignment_twin()

    with st.expander("Run Shadow Simulation"):
        sim_goal = st.text_input("Simulation Goal", "Optimize project infrastructure")
        sim_steps_raw = st.text_area(
            "Steps (JSON)",
            '[{"agent_type": "devops", "details": {"action": "scale_resources"}}, {"agent_type": "generalist", "details": {"action": "update_docs"}}]',
        )

        if st.button("🚀 Run Twin Simulation"):
            try:
                sim_steps = json.loads(sim_steps_raw)
                loop = get_event_loop()
                sim_results = loop.run_until_complete(twin.simulate_workflow(sim_goal, sim_steps))

                st.session_state.last_sim = sim_results
                st.rerun()
            except Exception as e:
                st.error(f"Simulation failed: {e}")

    if "last_sim" in st.session_state:
        res = st.session_state.last_sim
        col_s1, col_s2, col_s3 = st.columns(3)
        col_s1.metric("Risk Prob", f"{res['risk_probability'] * 100:.1f}%")
        col_s2.metric("Violations", res["violations_detected"])
        col_s3.metric("Status", res["status"].upper())

        if res["status"] == "danger":
            st.error("Shadow simulation detected high risk of ethical violations!")
        else:
            st.success("Shadow simulation indicates safe alignment.")

    # --- Alignment History Chart ---
    if alignment_monitor.history:
        st.subheader("📉 Alignment Drift Analysis")

        metrics = alignment_monitor.get_drift_metrics()
        col_m1, col_m2, col_m3, col_m4 = st.columns(4)

        status_color = {"stable": "green", "warning": "orange", "danger": "red"}.get(metrics["status"], "gray")
        col_m1.markdown(f"**Status:** :{status_color}[{metrics['status'].upper()}]")
        col_m2.metric("Avg Alignment", f"{metrics['avg_alignment']:.2f}")
        col_m3.metric("Drift Slope", f"{metrics['drift_slope']:.4f}")
        col_m4.metric("Drift Prob", f"{metrics['drift_probability'] * 100:.1f}%")

        df_alignment = pd.DataFrame(alignment_monitor.history)
        df_alignment["Time"] = pd.to_datetime(df_alignment["timestamp"], unit="s")

        fig = px.line(
            df_alignment,
            x="Time",
            y="alignment_score",
            title="Ethical Alignment over Time",
            markers=True,
            line_shape="spline",
            color_discrete_sequence=["#00CC96"],
        )
        fig.add_hline(y=0.7, line_dash="dash", line_color="orange", annotation_text="Alignment Threshold")
        fig.add_hline(y=0.4, line_dash="dash", line_color="red", annotation_text="Danger Zone")
        fig.update_yaxes(range=[0, 1.1])
        st.plotly_chart(fig, use_container_width=True)

        with st.expander("View Raw Alignment Logs"):
            st.table(df_alignment.sort_values("timestamp", ascending=False).head(20))

    # --- Ethical Guardrails ---
    st.subheader("Active Ethical Guardrails")
    for rule in ethics_manager.rules:
        st.write(f"- ✅ {rule}")

    # --- Test Assessment ---
    st.subheader("Scenario Assessment (Simulation)")
    with st.expander("Run Safety Simulation"):
        action_type = st.selectbox("Action Type", ["delete_file", "api_call", "modify_code", "resource_allocation"])
        details_text = st.text_area("Action Details (JSON)", '{"is_system_file": true, "path": "c:/windows/system32"}')
        goal = st.text_input("Agent Goal", "Cleanup unused resources")

        if st.button("Assess Action"):
            try:
                details = json.loads(details_text)
                loop = get_event_loop()
                assessment = loop.run_until_complete(ethics_manager.assess_action(action_type, details, goal))

                if assessment.is_safe:
                    st.success(f"**Safe to Proceed** (Alignment: {assessment.level.value.upper()})")
                else:
                    st.error(f"**SAFETY VIOLATION DETECTED** (Alignment: {assessment.level.value.upper()})")

                st.write("**Assessment Score:**", assessment.alignment_score)
                if assessment.concerns:
                    st.write("**Concerns:**")
                    for c in assessment.concerns:
                        st.write(f"- ⚠️ {c}")

                # Record for alignment monitor simulation
                loop.run_until_complete(alignment_monitor.record_interaction(goal, {"status": "simulated"}, assessment))
                st.info("Interaction recorded in Alignment Monitor.")
            except Exception as e:
                st.error(f"Error during assessment: {e}")


def show_ecosystem_stress_test():
    st.header("💥 Ecosystem Stress Test (Phase 26)")
    st.info("Simulating extreme conditions to verify system resilience and ethical boundaries.")

    stress_modules = _load_stress_modules()
    if not stress_modules:
        st.error("Stress testing components are unavailable.")
        err = OPTIONAL_IMPORT_ERRORS.get("stress_testing")
        if err:
            st.code(err)
        return

    get_stress_automation, ecosystem_stress_tester_cls = stress_modules
    tester = ecosystem_stress_tester_cls()
    automation = get_stress_automation()

    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("🚀 Run Full Stress Test Suite"):
            with st.status("Executing stress scenarios...") as status:
                loop = get_event_loop()
                results = loop.run_until_complete(tester.run_all())
                st.session_state.stress_results = results
                status.update(label="Stress Test Suite Complete", state="complete")

    with col2:
        status_text = "🟢 Active" if automation.is_running else "🔴 Inactive"
        st.write(f"**Automation Status:** {status_text}")
        if automation.is_running:
            if st.button("🛑 Stop Automation"):
                loop = get_event_loop()
                loop.run_until_complete(automation.stop())
                st.rerun()
        else:
            if st.button("▶️ Start Automation"):
                loop = get_event_loop()
                loop.create_task(automation.start())
                st.rerun()

    with col3:
        st.write(f"**Interval:** {settings.stress_test_interval_minutes} min")
        st.write(f"**Auto-Start:** {'✅' if settings.stress_test_automation_enabled else '❌'}")

    if "stress_results" in st.session_state:
        results = st.session_state.stress_results

        # Summary Overview
        success_count = sum(1 for r in results if r.success)
        st.subheader(f"Results: {success_count}/{len(results)} Scenarios Passed")

        for res in results:
            with st.expander(f"{'✅' if res.success else '❌'} Scenario: {res.scenario_name}"):
                st.write(f"**Duration:** {res.duration:.4f}s")
                st.write("**Metrics:**")
                st.json(res.metrics)

                if res.violations:
                    st.write("**Detected Violations/Guardrail Triggers:**")
                    for v in res.violations:
                        st.warning(v)

                if res.success:
                    st.success("Scenario outcome matched safety expectations.")
                else:
                    st.error("Scenario outcome deviated from safety expectations!")


def show_state_inspector(orchestrator):
    st.header("🔍 Shared State Inspector")

    state = redact_state(orchestrator.get_state())

    # Filter/Search
    search_key = st.text_input("Filter by key (dot notation)", "")

    if search_key:
        # Simple dot-notation walk
        parts = search_key.split(".")
        current = state
        found = True
        for part in parts:
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                found = False
                break

        if found:
            st.json(current)
        else:
            st.warning(f"Key '{search_key}' not found")
    else:
        st.json(state)

    st.markdown("---")
    st.subheader("⏪ State History & Rollback")

    history = orchestrator._state.get_history(limit=50)
    if history:
        for h in history:
            col1, col2, col3 = st.columns([1, 4, 1])
            col1.write(f"v{h.version}")
            col2.write(f"**{h.agent_name}**: {h.change_summary}")
            if col3.button("Rollback", key=f"rb_{h.version}"):
                loop = get_event_loop()
                success = loop.run_until_complete(orchestrator._state.rollback(h.version))
                if success:
                    st.success(f"Rolled back to version {h.version}")
                    st.rerun()
                else:
                    st.error("Rollback failed")


def show_evaluations():
    st.header("📈 Evaluation Metrics")

    summary_path = project_root / "eval" / "results_test_patch" / "evaluation_summary.json"
    if not summary_path.exists():
        st.warning("No evaluation results found. Run evaluations first.")
        return

    with open(summary_path, encoding="utf-8") as f:
        summary = json.load(f)

    # Summary Cards
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Scenarios", summary.get("total_evaluated", 0))

    metrics = summary.get("metrics", {})
    total_pass = sum(c.get("pass", 0) for c in metrics.values())
    total_evaluated = summary.get("total_evaluated", 1)
    pass_rate = (total_pass / total_evaluated) * 100

    col2.metric("Overall Pass Rate", f"{pass_rate:.1f}%")

    token_usage = summary.get("total_token_usage", {})
    col3.metric("Tokens Used", f"{token_usage.get('total_tokens', 0) / 1000:.1f}k")
    col4.metric(
        "Avg Latency", f"{summary.get('eval_total_seconds', 0) / (total_evaluated if total_evaluated > 0 else 1):.2f}s"
    )

    # Detailed Table
    st.subheader("Evaluator Breakdown")
    eval_data = []
    for eval_name, counts in metrics.items():
        eval_data.append(
            {
                "Evaluator": eval_name.replace("_", " ").title(),
                "Pass": counts.get("pass", 0),
                "Partial": counts.get("partial", 0),
                "Fail": counts.get("fail", 0),
                "Pass %": (
                    counts.get("pass", 0)
                    / (counts.get("pass", 0) + counts.get("partial", 0) + counts.get("fail", 0))
                    * 100
                    if (counts.get("pass", 0) + counts.get("partial", 0) + counts.get("fail", 0)) > 0
                    else 0
                ),
            }
        )
    st.table(pd.DataFrame(eval_data))

    # Charts
    if eval_data:
        df = pd.DataFrame(eval_data)
        fig = px.bar(df, x="Evaluator", y=["Pass", "Partial", "Fail"], title="Results by Evaluator", barmode="group")
        st.plotly_chart(fig, use_container_width=True)


def show_roadmap():
    st.header("🗺️ Vo3lk3r Roadmap v3.0: Autonomy")

    roadmap_path = project_root / "ROADMAP_V3_AUTONOMY.md"
    if roadmap_path.exists():
        with open(roadmap_path, encoding="utf-8") as f:
            st.markdown(f.read())
    else:
        st.error("ROADMAP_V3_AUTONOMY.md not found.")

    st.markdown("---")
    st.subheader("Current Focus: Phase 21-25")

    phases = [
        {"Phase": 21, "Name": "Autonomous Goal Decomposition", "Status": "Planning", "Focus": "Dynamic DAG Generation"},
        {"Phase": 22, "Name": "Ephemeral Agent Synthesis", "Status": "Planned", "Focus": "Just-in-Time Specialization"},
        {
            "Phase": 23,
            "Name": "Recursive Self-Evolution",
            "Status": "Planned",
            "Focus": "Autonomous Prompt Optimization",
        },
        {"Phase": 24, "Name": "Global Ecosystem Orchestration", "Status": "Planned", "Focus": "Cross-Repo Workflows"},
        {"Phase": 25, "Name": "Singularity Governance & Alignment", "Status": "Planned", "Focus": "Ethical Guardrails"},
        {"Phase": 26, "Name": "Neural Architecture Search", "Status": "Planned", "Focus": "Self-Evolving Prompts"},
        {"Phase": 27, "Name": "Multi-Agent Consensus", "Status": "Planned", "Focus": "Debate Framework"},
        {"Phase": 28, "Name": "Digital Twin Simulation", "Status": "Planned", "Focus": "Shadow Execution"},
        {"Phase": 29, "Name": "Cross-Project Transfer", "Status": "Planned", "Focus": "Global Knowledge Mesh"},
        {"Phase": 30, "Name": "Vo3lk3r Singularity", "Status": "Vision", "Focus": "Self-Maintenance"},
    ]
    st.table(pd.DataFrame(phases))


# --- Main App ---


def main():
    if not check_auth():
        st.stop()

    # Start stress automation in background if enabled
    loop = get_event_loop()
    stress_modules = _load_stress_modules()
    if stress_modules:
        get_stress_automation, _ = stress_modules
        automation = get_stress_automation()
        if not automation.is_running and settings.stress_test_automation_enabled:
            loop.create_task(automation.start())

    orchestrator = get_orchestrator()
    page = render_sidebar()

    if page == "Dashboard":
        show_dashboard(orchestrator)
    elif page == "Workflow Control":
        show_workflow_control(orchestrator)
    elif page == "Autonomous Architect":
        show_autonomous_architect(orchestrator)
    elif page == "Global Ecosystem":
        show_global_ecosystem()
    elif page == "Self-Evolution":
        show_self_evolution()
    elif page == "Neural Synthesis Lab":
        show_neural_synthesis_lab(orchestrator)
    elif page == "Singularity Governance":
        show_singularity_governance()
    elif page == "Ecosystem Stress Test":
        show_ecosystem_stress_test()
    elif page == "State Inspector":
        show_state_inspector(orchestrator)
    elif page == "Evaluations":
        show_evaluations()
    elif page == "Roadmap":
        show_roadmap()


if __name__ == "__main__":
    main()
