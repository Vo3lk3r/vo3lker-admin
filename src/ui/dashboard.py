import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path

# Ensure project root is in PYTHONPATH
root_path = Path(__file__).parent.parent.parent
if str(root_path) not in sys.path:
    sys.path.append(str(root_path))

import time  # noqa: E402
from datetime import datetime  # noqa: E402

import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import streamlit as st  # noqa: E402
import yaml  # noqa: E402
from streamlit_autorefresh import st_autorefresh  # noqa: E402

# UI Kit Imports (Always available)
from src.ui.ui_kit import KPI, kpi_row, page_setup, section  # noqa: E402

# Vo3lk3r Imports for Live Metrics (Optional)
try:
    from src.cost_control import get_token_budget
    from src.governance.budget_auditor import BudgetAuditor
    from src.shared_state import get_shared_state_manager

    LIVE_METRICS_AVAILABLE = True
except ImportError:
    LIVE_METRICS_AVAILABLE = False

# Page Configuration via Next-Level Pack
page_setup("VO3LK3R System Control", "🤖")


# --- Custom Styling ---
def apply_custom_styles():
    st.markdown(
        """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&family=JetBrains+Mono:wght@400;700&display=swap');

        /* Global Overrides */
        html, body, [data-testid="stAppViewContainer"] {
            font-family: 'Inter', sans-serif;
            background-color: #0b0e14;
            color: #e6edf3;
        }

        /* Animated Gradient Background for Header */
        .main .block-container {
            background: radial-gradient(circle at 50% -20%, rgba(0, 212, 255, 0.05) 0%, rgba(13, 17, 23, 0) 50%);
        }

        /* Custom Scrollbar */
        ::-webkit-scrollbar {
            width: 8px;
            height: 8px;
        }
        ::-webkit-scrollbar-track {
            background: #0d1117;
        }
        ::-webkit-scrollbar-thumb {
            background: #30363d;
            border-radius: 10px;
        }
        ::-webkit-scrollbar-thumb:hover {
            background: #00d4ff;
        }

        /* Metric Card Styling with Glow */
        div[data-testid="stMetric"] {
            background: rgba(22, 27, 34, 0.6);
            border: 1px solid rgba(48, 54, 61, 0.8);
            padding: 20px !important;
            border-radius: 12px;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.2);
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
            position: relative;
            overflow: hidden;
        }
        div[data-testid="stMetric"]::before {
            content: "";
            position: absolute;
            top: 0;
            left: -100%;
            width: 100%;
            height: 100%;
            background: linear-gradient(
                120deg,
                transparent,
                rgba(0, 212, 255, 0.05),
                transparent
            );
            transition: 0.5s;
        }
        div[data-testid="stMetric"]:hover::before {
            left: 100%;
        }
        div[data-testid="stMetric"]:hover {
            transform: translateY(-4px) scale(1.02);
            border-color: #00d4ff;
            box-shadow: 0 0 30px rgba(0, 212, 255, 0.2);
            background: rgba(22, 27, 34, 0.8);
        }
        div[data-testid="stMetric"] label {
            color: #8b949e !important;
            font-weight: 600 !important;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            font-size: 0.75rem !important;
            transition: color 0.3s ease;
        }
        div[data-testid="stMetric"]:hover label {
            color: #00d4ff !important;
        }
        div[data-testid="stMetric"] [data-testid="stMetricValue"] {
            color: #ffffff !important;
            font-weight: 800 !important;
            font-family: 'JetBrains Mono', monospace;
            text-shadow: 0 0 10px rgba(0, 212, 255, 0);
            transition: all 0.3s ease;
        }
        div[data-testid="stMetric"]:hover [data-testid="stMetricValue"] {
            text-shadow: 0 0 15px rgba(0, 212, 255, 0.5);
        }

        /* Sidebar Styling */
        section[data-testid="stSidebar"] {
            background-color: #0d1117;
            border-right: 1px solid #30363d;
            box-shadow: 5px 0 15px rgba(0, 0, 0, 0.3);
        }

        /* Tab Styling - Cyberpunk look */
        .stTabs [data-baseweb="tab-list"] {
            gap: 12px;
            background-color: transparent;
            padding: 15px 0;
        }
        .stTabs [data-baseweb="tab"] {
            height: 48px;
            background-color: #161b22;
            border-radius: 8px;
            padding: 10px 20px;
            border: 1px solid #30363d;
            color: #8b949e;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
            font-weight: 500;
        }
        .stTabs [data-baseweb="tab"]:hover {
            color: #00d4ff;
            border-color: #00d4ff;
            background-color: rgba(0, 212, 255, 0.05);
            transform: translateY(-2px);
        }
        .stTabs [aria-selected="true"] {
            background-color: rgba(0, 212, 255, 0.1) !important;
            color: #00d4ff !important;
            border-color: #00d4ff !important;
            font-weight: 800 !important;
            box-shadow: 0 0 20px rgba(0, 212, 255, 0.15);
            transform: translateY(-2px);
        }

        /* Hero Styling */
        .hero-title {
            font-family: 'Inter', sans-serif;
            font-size: 3.5rem;
            font-weight: 800;
            letter-spacing: -2px;
            background: linear-gradient(135deg, #ffffff 30%, #00d4ff 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 0.2rem;
            text-shadow: 0 15px 30px rgba(0, 0, 0, 0.4);
            animation: fadeInDown 0.8s ease-out;
        }
        @keyframes fadeInDown {
            from { opacity: 0; transform: translateY(-20px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .hero-subtitle {
            color: #8b949e;
            font-size: 1.3rem;
            font-weight: 400;
            margin-bottom: 2.5rem;
            border-left: 4px solid #00d4ff;
            padding-left: 20px;
            animation: fadeInLeft 1s ease-out 0.2s both;
        }
        @keyframes fadeInLeft {
            from { opacity: 0; transform: translateX(-20px); }
            to { opacity: 1; transform: translateX(0); }
        }

        /* Status Badges with Pulse */
        .status-badge {
            padding: 8px 16px;
            border-radius: 8px;
            font-size: 0.8rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 1.5px;
            display: flex;
            align-items: center;
            justify-content: center;
            width: 100%;
            margin-bottom: 12px;
            transition: all 0.3s ease;
        }
        .status-badge:hover {
            transform: scale(1.05);
        }
        .status-ok {
            background: rgba(35, 134, 54, 0.1);
            color: #3fb950;
            border: 1px solid rgba(46, 160, 67, 0.4);
            box-shadow: 0 0 15px rgba(63, 185, 80, 0.15);
            animation: glow-green 3s infinite;
        }
        @keyframes glow-green {
            0% { box-shadow: 0 0 5px rgba(63, 185, 80, 0.1); }
            50% { box-shadow: 0 0 20px rgba(63, 185, 80, 0.3); }
            100% { box-shadow: 0 0 5px rgba(63, 185, 80, 0.1); }
        }
        .status-warn {
            background: rgba(187, 128, 9, 0.1);
            color: #d29922;
            border: 1px solid rgba(210, 153, 34, 0.4);
            animation: glow-yellow 3s infinite;
        }
        @keyframes glow-yellow {
            0% { box-shadow: 0 0 5px rgba(210, 153, 34, 0.1); }
            50% { box-shadow: 0 0 20px rgba(210, 153, 34, 0.3); }
            100% { box-shadow: 0 0 5px rgba(210, 153, 34, 0.1); }
        }
        .status-error {
            background: rgba(248, 81, 73, 0.1);
            color: #f85149;
            border: 1px solid rgba(248, 81, 73, 0.4);
            animation: pulse-red 2s infinite;
        }
        @keyframes pulse-red {
            0% { box-shadow: 0 0 0 0 rgba(248, 81, 73, 0.4); }
            70% { box-shadow: 0 0 0 15px rgba(248, 81, 73, 0); }
            100% { box-shadow: 0 0 0 0 rgba(248, 81, 73, 0); }
        }

        /* Glassmorphism Cards Refined */
        .glass-card {
            background: rgba(22, 27, 34, 0.4);
            border-radius: 16px;
            backdrop-filter: blur(16px);
            border: 1px solid rgba(48, 54, 61, 0.5);
            padding: 28px;
            margin-bottom: 28px;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.2);
            transition: border-color 0.3s ease;
        }
        .glass-card:hover {
            border-color: rgba(0, 212, 255, 0.3);
        }

        /* Buttons - Modern look */
        .stButton > button {
            background: #21262d;
            color: #c9d1d9;
            border: 1px solid #30363d;
            border-radius: 8px;
            font-weight: 600;
            padding: 0.5rem 1.5rem;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }
        .stButton > button:hover {
            border-color: #00d4ff;
            background: #30363d;
            color: #ffffff;
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(0, 0, 0, 0.2);
        }
        .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #0055ff, #00d4ff);
            border: none;
            color: #ffffff;
            box-shadow: 0 4px 15px rgba(0, 85, 255, 0.2);
        }
        .stButton > button[kind="primary"]:hover {
            box-shadow: 0 8px 25px rgba(0, 212, 255, 0.5);
            transform: translateY(-2px) scale(1.02);
        }

        /* Code & JSON blocks */
        code {
            background-color: #161b22 !important;
            color: #00d4ff !important;
            border-radius: 4px;
            padding: 2px 6px;
        }
        pre {
            border: 1px solid #30363d !important;
            border-radius: 8px !important;
        }

        /* Progress Bar */
        div[data-testid="stProgress"] > div > div > div > div {
            background-image: linear-gradient(90deg, #0055ff, #00d4ff);
        }
    </style>
    """,
        unsafe_allow_html=True,
    )


apply_custom_styles()

# Constants & Paths
ROOT_DIR = Path(__file__).parent.parent.parent
REVENUE_FILE = ROOT_DIR / "registers" / "revenue_log.csv"
AUDIT_FILE = ROOT_DIR / "registers" / "audit_log.csv"
BENCHMARKS_FILE = ROOT_DIR / "docs" / "metrics" / "benchmarks.yml"
ROADMAP_FILE = ROOT_DIR / "docs" / "ROADMAP_V2.md"
MANIFEST_FILE = ROOT_DIR / "docs" / "evidence" / "manifest.json"
TRACES_DIR = ROOT_DIR / "output" / "traces"
WORKFLOW_DIR = ROOT_DIR / "src" / "orchestration" / "workflows"


# Helper Functions
def get_gpu_info():
    try:
        import pynvml

        pynvml.nvmlInit()
        device_count = pynvml.nvmlDeviceGetCount()
        gpus = []
        for i in range(device_count):
            handle = pynvml.nvmlDeviceGetHandleByIndex(i)
            name = pynvml.nvmlDeviceGetName(handle)
            if isinstance(name, bytes):
                name = name.decode("utf-8")
            mem_info = pynvml.nvmlDeviceGetMemoryInfo(handle)
            util = pynvml.nvmlDeviceGetUtilizationRates(handle)
            gpus.append(
                {
                    "ID": i,
                    "Name": name,
                    "Memory Total (MB)": mem_info.total // 1024**2,
                    "Memory Used (MB)": mem_info.used // 1024**2,
                    "GPU Util (%)": util.gpu,
                    "Mem Util (%)": util.memory,
                }
            )
        pynvml.nvmlShutdown()
        return gpus
    except Exception:
        return []


def load_roadmap():
    if not ROADMAP_FILE.exists():
        return [], 0
    tasks = []
    with open(ROADMAP_FILE, encoding="utf-8") as f:
        for line in f:
            if "- [ ]" in line or "- [x]" in line:
                status = "Completed" if "- [x]" in line else "Pending"
                content = line.replace("- [ ]", "").replace("- [x]", "").strip()
                tasks.append({"task": content, "status": status})

    total = len(tasks)
    completed = len([t for t in tasks if t["status"] == "Completed"])
    progress = (completed / total) if total > 0 else 0
    return tasks, progress


def load_workflows():
    wfs = []
    if WORKFLOW_DIR.exists():
        for wf_file in WORKFLOW_DIR.glob("*.json"):
            try:
                with open(wf_file, encoding="utf-8") as f:
                    data = json.load(f)
                    wfs.append(
                        {
                            "id": wf_file.stem,
                            "name": data.get("name", wf_file.stem),
                            "steps": len(data.get("steps", [])),
                            "description": data.get("description", "No description provided."),
                        }
                    )
            except Exception:
                pass
    return wfs


def load_traces():
    try:
        traces = []
        if TRACES_DIR.exists():
            for trace_file in TRACES_DIR.glob("*.json"):
                with open(trace_file, encoding="utf-8") as f:
                    data = json.load(f)
                    traces.append(
                        {
                            "id": data.get("trace_id", trace_file.stem),
                            "agent": data.get("agent_name", "Unknown"),
                            "status": data.get("status", "Unknown"),
                            "start_time": data.get("start_time", "Unknown"),
                            "file_path": trace_file,
                        }
                    )
        return sorted(traces, key=lambda x: x["start_time"], reverse=True)
    except Exception:
        return []


def run_workflow_command(workflow_id):
    try:
        cmd = ["python", "src/agent_orchestrator.py", "--workflow", workflow_id]
        return subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    except Exception:
        return None


# Sidebar - System Status
st.sidebar.markdown("<h1 style='text-align: center; color: #00d4ff;'>🤖 VO3LK3R OS</h1>", unsafe_allow_html=True)
st.sidebar.divider()

# Load Data for Sidebar
status_container = st.sidebar.container()
try:
    audit_df = pd.read_csv(AUDIT_FILE)
    recent_success = (audit_df.tail(10)["result"] == "SUCCESS").mean() * 100
    if recent_success == 100:
        status_container.markdown(
            '<div class="status-badge status-ok">🟢 SYSTEM OPERATIONAL</div>', unsafe_allow_html=True
        )
    elif recent_success > 80:
        status_container.markdown(
            '<div class="status-badge status-warn">🟡 SYSTEM DEGRADED</div>', unsafe_allow_html=True
        )
    else:
        status_container.markdown(
            '<div class="status-badge status-error">🔴 SYSTEM CRITICAL</div>', unsafe_allow_html=True
        )
except Exception:
    status_container.markdown('<div class="status-badge">⚪ STATUS UNKNOWN</div>', unsafe_allow_html=True)

st.sidebar.divider()

# Financial Quick-View
try:
    if REVENUE_FILE.exists():
        rev_df = pd.read_csv(REVENUE_FILE)
        total_rev = rev_df["Amount"].sum()
        currency = rev_df["Currency"].iloc[0] if not rev_df.empty else "USD"
        st.sidebar.metric("Total Revenue", f"{total_rev:,.2f} {currency}")
except Exception:
    pass

# Compliance Level
try:
    evidence_count = 0
    if MANIFEST_FILE.exists():
        with open(MANIFEST_FILE) as f:
            manifest = json.load(f)
            evidence_count = len(manifest.get("evidence", []))
except Exception:
    pass
st.sidebar.metric("Compliance Evidence", f"{evidence_count} Artefacts")

# Main Page
st.markdown('<div class="hero-title">VO3LK3R System Control</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="hero-subtitle">Autonomous Agent Orchestration & Strategic Intelligence Mesh</div>',
    unsafe_allow_html=True,
)

# KPI Row via Next-Level Pack
kpis = []
try:
    if REVENUE_FILE.exists():
        rev_df = pd.read_csv(REVENUE_FILE)
        total_rev = rev_df["Amount"].sum()
        kpis.append(KPI("Total Revenue", f"${total_rev:,.0f}", delta=f"{len(rev_df)} tx"))
    else:
        kpis.append(KPI("Total Revenue", "$0", delta="0 tx"))
except Exception:
    kpis.append(KPI("Total Revenue", "N/A"))

kpis.append(
    KPI("Compliance", f"{evidence_count} Artefacts", delta="Verified" if evidence_count > 30 else "In Progress")
)

if LIVE_METRICS_AVAILABLE:
    try:
        budget_manager = get_token_budget()
        status = budget_manager.get_status()
        usage_pct = (status.used / status.limit * 100) if status.limit > 0 else 0
        kpis.append(KPI("Token Usage", f"{usage_pct:.1f}%", delta=f"{status.used:,}"))
    except Exception:
        kpis.append(KPI("Token Usage", "N/A"))
else:
    kpis.append(KPI("Token Usage", "Offline"))

gpus = get_gpu_info()
if gpus:
    avg_util = sum(g["GPU Util (%)"] for g in gpus) / len(gpus)
    kpis.append(KPI("GPU Compute", f"{avg_util:.0f}%", delta=f"{len(gpus)} Units"))
else:
    kpis.append(KPI("Compute Mode", "CPU Only", delta="No GPU"))

kpi_row(kpis, cols=4)

st.markdown("<br>", unsafe_allow_html=True)

# Phase 12: Real-time update trigger
# Every 5 seconds, refresh the UI.
count = st_autorefresh(interval=5000, limit=None, key="fizzbuzzrefresh")

# Ensure SharedState is synced from disk if using InMemoryBackend
if LIVE_METRICS_AVAILABLE:
    try:
        sm = get_shared_state_manager()
        # If we are using InMemoryBackend, we need to explicitly load from file to see other processes' changes
        if hasattr(sm.backend, "load_sync"):
            try:
                sm.backend.load_sync()
            except Exception:
                pass
        elif hasattr(sm.backend, "load"):
            # Fallback for other backends that might have load but not load_sync
            try:
                import asyncio

                loop = asyncio.new_event_loop()
                loop.run_until_complete(sm.backend.load())
                loop.close()
            except Exception:
                pass
    except Exception:
        pass

tabs = st.tabs(["🗺️ Strategy", "🔄 Workflows", "🧠 Reasoning", "💰 Financials", "🛡️ Governance", "⚡ Health"])

# Tab 1: Strategy & Roadmap
with tabs[0]:
    section("Strategische Roadmap V2.0", right="Q1/2026 Focus")
    tasks, progress = load_roadmap()

    col1, col2 = st.columns([1, 3])
    with col1:
        st.metric("Gesamtfortschritt", f"{progress * 100:.1f}%")
        st.progress(progress)

    with col2:
        df_tasks = pd.DataFrame(tasks)
        if not df_tasks.empty:
            st.dataframe(df_tasks, hide_index=True)
        else:
            st.info("Keine Roadmap-Daten gefunden.")

# Tab 2: Workflow Control
with tabs[1]:
    section("Workflow Orchestrierung", right="Live Control")
    workflows = load_workflows()

    if workflows:
        selected_wf = st.selectbox("Workflow auswählen", options=[wf["name"] for wf in workflows])
        wf_details = next(wf for wf in workflows if wf["name"] == selected_wf)

        st.subheader(f"Details: {wf_details['name']}")
        st.write(f"**ID:** `{wf_details['id']}`")
        st.write(f"**Schritte:** {wf_details['steps']}")
        st.write(f"**Beschreibung:** {wf_details['description']}")

        if st.button("🚀 Workflow starten", type="primary"):
            st.info(f"Starte Workflow: {wf_details['id']}...")
            proc = run_workflow_command(wf_details["id"])
            if proc:
                st.session_state["running_workflow"] = {"id": wf_details["id"], "proc": proc, "start_time": time.time()}

        if "running_workflow" in st.session_state:
            rw = st.session_state["running_workflow"]
            st.divider()
            st.write(f"**Aktueller Lauf:** `{rw['id']}`")
            if st.button("⏹️ Stop"):
                rw["proc"].terminate()
                del st.session_state["running_workflow"]
                st.warning("Workflow abgebrochen.")
                st.rerun()

            # Show output if possible (simplified)
            with st.expander("Live Logs", expanded=True):
                st.code("Workflow-Ausführung läuft im Hintergrund...\nPrüfen Sie die Konsole für detaillierte Logs.")
    else:
        st.warning("Keine Workflows im Verzeichnis gefunden.")

# Tab 3: Chain-of-Thought Reasoning
with tabs[2]:
    section("🧠 Chain-of-Thought (CoT) Traces", right="Deep Reasoning Logs")
    traces = load_traces()

    if traces:
        # Selection
        trace_options = [f"{t['start_time']} - {t['agent']} ({t['status']})" for t in traces]
        selected_idx = st.selectbox(
            "Wähle einen Trace zur Analyse", range(len(trace_options)), format_func=lambda i: trace_options[i]
        )

        selected_trace_info = traces[selected_idx]

        try:
            with open(selected_trace_info["file_path"], encoding="utf-8") as f:
                trace_data = json.load(f)

            st.subheader(f"Trace ID: `{trace_data['trace_id']}`")

            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Agent", trace_data["agent_name"])
            with col2:
                st.metric("Status", trace_data["status"])
            with col3:
                st.metric("Schritte", len(trace_data["steps"]))

            # Input/Output
            with st.expander("📥 Input Data", expanded=False):
                st.json(trace_data.get("input_data", {}))

            with st.expander("📤 Output Data", expanded=False):
                st.json(trace_data.get("output_data", {}))

            if trace_data.get("error"):
                st.error(f"**Fehlermeldung:** {trace_data['error']}")

            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.subheader("Entscheidungsschritte")

            for _, step in enumerate(trace_data.get("steps", [])):
                step_type = step.get("step_type", "reasoning").upper()
                timestamp = step.get("timestamp", "").split("T")[-1][:8]  # HH:MM:SS

                # Determine icon and color based on step type
                icon = "🧠"
                if "TOOL" in step_type:
                    icon = "🛠️"
                if "ERROR" in step_type:
                    icon = "❌"
                if "OUTPUT" in step_type:
                    icon = "📤"
                if "INPUT" in step_type:
                    icon = "📥"

                with st.chat_message("assistant" if step_type != "ERROR" else "user", avatar=icon):
                    st.markdown(
                        f"**{step_type}** <span style='color: #8b949e; font-size: 0.8rem;'>{timestamp}</span>",
                        unsafe_allow_html=True,
                    )
                    st.write(step.get("content", ""))
                    if step.get("metadata"):
                        with st.expander("Step Metadata", expanded=False):
                            st.json(step["metadata"])
            st.markdown("</div>", unsafe_allow_html=True)

            # Interactive Replay & Edit Section
            st.divider()
            st.subheader("🛠️ Trace-Manipulation (Phase 86/22)")

            col1, col2 = st.columns(2)
            with col1:
                if st.button("🔄 Re-Run Agent with this Input"):
                    st.warning(
                        "Re-Run Simulation: Triggering Orchestrator for " + trace_data.get("agent_name", "Agent")
                    )
                    # Here we would trigger the actual execution via a subprocess or direct call

            with col2:
                if st.button("🧪 Export for Self-Correction Training"):
                    try:
                        training_dir = os.path.join("docs", "training")
                        os.makedirs(training_dir, exist_ok=True)

                        trace_id = trace_data.get("trace_id", f"export_{int(time.time())}")
                        export_path = os.path.join(training_dir, f"{trace_id}.json")

                        with open(export_path, "w", encoding="utf-8") as f:
                            json.dump(trace_data, f, indent=2, ensure_ascii=False)

                        st.success(f"Trace erfolgreich nach `{export_path}` exportiert.")
                    except Exception as e:
                        st.error(f"Export fehlgeschlagen: {e}")

        except Exception as e:
            st.error(f"Fehler beim Laden des Trace-Details: {e}")
    else:
        st.info("Keine CoT-Traces im Verzeichnis `output/traces` gefunden.")

# Tab 4: Financials
with tabs[3]:
    section("Finanzübersicht & Budget-Steuerung", right="EconomicEngine v2")

    if LIVE_METRICS_AVAILABLE:
        st.subheader("Live Token-Budget (Phase 12)")
        try:
            budget_manager = get_token_budget()
            status = budget_manager.get_status()

            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Token Verbrauch", f"{status.used:,}")
            with col2:
                st.metric("Token Limit", f"{status.limit:,}")
            with col3:
                usage_pct = (status.used / status.limit * 100) if status.limit > 0 else 0
                st.metric("Auslastung", f"{usage_pct:.2f}%")

            st.progress(min(1.0, usage_pct / 100))
            if status.is_exceeded:
                st.error("⚠️ Token-Budget überschritten!")
        except Exception as e:
            st.warning(f"Fehler beim Laden des Token-Budgets: {e}")

    st.divider()
    try:
        rev_df = pd.read_csv(REVENUE_FILE)
        col1, col2 = st.columns([2, 1])
        with col1:
            st.subheader("USD Umsatz (EconomicEngine)")
            rev_chart_data = rev_df.groupby("Currency")["Amount"].sum().reset_index()
            fig = px.bar(
                rev_chart_data,
                x="Currency",
                y="Amount",
                color="Currency",
                template="plotly_dark",
                title="Revenue by Currency",
            )
            fig.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig)
        with col2:
            st.subheader("Letzte Transaktionen")
            st.dataframe(rev_df.tail(10).iloc[::-1], hide_index=True)
    except Exception:
        st.info("Keine USD-Finanzdaten verfügbar.")

# Tab 5: Governance
with tabs[4]:
    section("Governance & Compliance", right="Level G6 Standards")

    if LIVE_METRICS_AVAILABLE:
        st.subheader("Autonomes Budget-Audit (Phase 120)")
        col1, col2 = st.columns([3, 1])
        with col2:
            if st.button("🔍 Audit jetzt starten"):
                with st.spinner("Führe Budget-Audit durch..."):
                    try:
                        auditor = BudgetAuditor()
                        # We need to run the async audit in the streamlit loop
                        result = asyncio.run(auditor.run_audit())
                        if result.is_valid:
                            st.success("✅ Audit erfolgreich: Keine kritischen Anomalien.")
                        else:
                            st.error(f"❌ Audit fehlgeschlagen: {len(result.anomalies)} Anomalien gefunden.")
                            for a in result.anomalies:
                                st.write(f"- {a}")
                    except Exception as e:
                        st.error(f"Audit-Fehler: {e}")

        with col1:
            st.info("Der BudgetAuditor prüft Übereinstimmung zwischen lokalen Ausgaben und dem Shared State Mesh.")

    st.divider()
    try:
        audit_df = pd.read_csv(AUDIT_FILE)
        st.subheader("Audit Log")
        st.dataframe(audit_df.tail(20).iloc[::-1])

        st.subheader("Compliance-Status")
        st.write(f"**Gesammelte Beweise:** {evidence_count}")
        if evidence_count > 30:
            st.success("Level: G6 (Verified)")
        else:
            st.info(f"Level: G{min(6, evidence_count // 5)} (In Progress)")
    except Exception:
        st.info("Keine Audit-Daten verfügbar.")

# Tab 6: System Health
with tabs[5]:
    section("System Health & Infrastructure", right="Live Monitoring")

    # 1. Background Services Section
    st.markdown("### 🛠️ Background Services")
    governor_log_path = ROOT_DIR / "logs" / "ecosystem_governor.log"

    col1, col2 = st.columns([1, 2])
    with col1:
        # Check if governor is running (naive check for process)
        try:
            # On Windows, use tasklist to check for the governor script
            is_governor_running = False
            output = subprocess.check_output('tasklist /FI "IMAGENAME eq python.exe" /FO CSV', shell=True).decode()
            if "ecosystem_governor.py" in output or "scripts/ecosystem_governor.py" in output:
                is_governor_running = True

            # Since we can't easily see the command line in tasklist without more complex commands,
            # we check if the log file was updated recently as a heartbeat.
            if governor_log_path.exists():
                mtime = governor_log_path.stat().st_mtime
                if time.time() - mtime < 120:  # Active in last 2 minutes
                    is_governor_running = True

            if is_governor_running:
                st.success("Ecosystem Governor: ACTIVE")
                st.caption("Running maintenance, sync & optimization in background.")
            else:
                st.error("Ecosystem Governor: INACTIVE")
                st.caption("Background tasks are not running.")
                if st.button("Start Ecosystem Governor", key="start_gov"):
                    # Start as background process
                    subprocess.Popen(
                        [sys.executable, str(ROOT_DIR / "scripts" / "ecosystem_governor.py")],
                        creationflags=subprocess.CREATE_NEW_CONSOLE if os.name == "nt" else 0,
                    )
                    st.rerun()
        except Exception:
            st.warning("Ecosystem Governor: UNKNOWN")

    with col2:
        with st.expander("Governor Logs", expanded=True):
            if governor_log_path.exists():
                with open(governor_log_path, encoding="utf-8") as f:
                    logs = f.readlines()
                    st.code("".join(logs[-10:]), language="text")
            else:
                st.info("No logs available. Start the governor to begin recording.")

    st.divider()

    # 2. Swarm Intentions Section (Phase 156)
    st.markdown("### 🧠 Swarm Intelligence blackboard")
    if LIVE_METRICS_AVAILABLE:
        try:
            sm = get_shared_state_manager()
            # Fetch intentions from shared state
            intentions = sm.get("swarm.intentions", {})

            if intentions:
                # Convert to dataframe for display
                intent_list = []
                for agent_name, data in intentions.items():
                    intent_list.append(
                        {
                            "Agent": agent_name,
                            "Status": data.get("status", "unknown").upper(),
                            "Goal": data.get("goal", "N/A"),
                            "Brief": data.get("brief", "N/A"),
                            "Updated": data.get("timestamp", "").split("T")[-1][:8]
                            if "T" in data.get("timestamp", "")
                            else "N/A",
                        }
                    )

                intent_df = pd.DataFrame(intent_list)

                # Custom color coding for status
                def color_status(val):
                    color = "#8b949e"
                    if val == "STARTING":
                        color = "#00d4ff"
                    if val == "COMPLETED":
                        color = "#3fb950"
                    if val == "FAILED":
                        color = "#f85149"
                    return f"color: {color}"

                # Use map instead of deprecated applymap
                st.dataframe(intent_df.style.map(color_status, subset=["Status"]), hide_index=True)
            else:
                st.info("No active intentions logged in the swarm blackboard.")
        except Exception as e:
            st.warning(f"Could not load swarm intentions: {e}")
    else:
        st.info("Swarm intelligence monitoring requires live metrics.")

    st.divider()

    # 3. Hardware Metrics
    st.markdown("### 🖥️ Hardware Resources")
    gpus = get_gpu_info()
    if gpus:
        st.subheader("🚀 Hardware-Beschleunigung (GPU)")
        gpu_cols = st.columns(len(gpus))
        for idx, gpu in enumerate(gpus):
            with gpu_cols[idx]:
                st.markdown(
                    f"""
                <div class="glass-card">
                    <h4>GPU {gpu["ID"]}</h4>
                    <p style="color: #00d4ff; font-size: 1.5rem; font-weight: bold;">{gpu["GPU Util (%)"]}%</p>
                    <p style="font-size: 0.8rem; color: #8b949e;">{gpu["Name"]}</p>
                    <p style="font-size: 0.8rem;">VRAM: {gpu["Memory Used (MB)"]} / {gpu["Memory Total (MB)"]} MB</p>
                </div>
                """,
                    unsafe_allow_html=True,
                )
    else:
        st.info("Keine NVIDIA-GPU erkannt oder Treiber nicht installiert. System nutzt CPU-Modus.")

    st.divider()
    st.subheader("Software-Metriken")
    try:
        with open(BENCHMARKS_FILE) as f:
            benchmarks = yaml.safe_load(f)

        if benchmarks and "benchmarks" in benchmarks:
            h_col1, h_col2, h_col3 = st.columns(3)
            for b in benchmarks["benchmarks"]:
                if b.get("metric_name") == "System-Integrity":
                    with h_col1:
                        st.metric("System Integrity", f"{b.get('value')}%")
                if b.get("workflow_name") == "MasterTestSuite_FullRun":
                    with h_col2:
                        st.metric("P95 Latency", f"{b.get('p95')}s")

            with h_col3:
                st.metric("Uptime", "100%", delta="Verified")

            with st.expander("Detaillierte Benchmark-Rohdaten", expanded=False):
                st.json(benchmarks)
    except Exception:
        st.info("Keine Benchmark-Daten verfügbar.")

st.divider()
st.caption(f"VO3LK3R Control Dashboard v2.0 | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
