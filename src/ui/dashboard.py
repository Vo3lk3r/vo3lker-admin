import asyncio
import json
import os
import subprocess
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st
import yaml

# Vo3lk3r Imports for Live Metrics
try:
    from src.agents.economic_governance import EconomicEngine
    from src.cost_control import get_token_budget
    from src.governance.budget_auditor import BudgetAuditor
    from src.shared_state import get_shared_state_manager

    LIVE_METRICS_AVAILABLE = True
except ImportError:
    LIVE_METRICS_AVAILABLE = False

# Page Configuration
st.set_page_config(page_title="VO3LK3R System Control", page_icon="🤖", layout="wide", initial_sidebar_state="expanded")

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
            except:
                pass
    return wfs


def load_traces():
    traces = []
    if TRACES_DIR.exists():
        for trace_file in TRACES_DIR.glob("*.json"):
            try:
                with open(trace_file, encoding="utf-8") as f:
                    data = json.load(f)
                    traces.append(
                        {
                            "id": data.get("trace_id", trace_file.stem),
                            "agent": data.get("agent_name", "Unknown"),
                            "start_time": data.get("start_time", "Unknown"),
                            "status": data.get("status", "Unknown"),
                            "steps": len(data.get("steps", [])),
                            "file_path": trace_file,
                        }
                    )
            except:
                pass
    # Sort by start_time descending
    traces.sort(key=lambda x: x["start_time"], reverse=True)
    return traces


def run_workflow_command(workflow_id):
    try:
        # Using the orchestrator CLI
        cmd = ["python", "src/agent_orchestrator.py", "--workflow", workflow_id]
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=str(ROOT_DIR))
        return process
    except Exception as e:
        st.error(f"Failed to start workflow: {e}")
        return None


# Sidebar - System Status
st.sidebar.title("🤖 VO3LK3R OS")
st.sidebar.divider()

# Load Data for Sidebar
try:
    audit_df = pd.read_csv(AUDIT_FILE)
    recent_success = (audit_df.tail(10)["result"] == "SUCCESS").mean() * 100
    if recent_success == 100:
        st.sidebar.success("🟢 SYSTEM OPERATIONAL")
    elif recent_success > 80:
        st.sidebar.warning("🟡 SYSTEM DEGRADED")
    else:
        st.sidebar.error("🔴 SYSTEM CRITICAL")
except:
    st.sidebar.info("⚪ STATUS UNKNOWN")

# Financial Quick-View
try:
    rev_df = pd.read_csv(REVENUE_FILE)
    total_rev = rev_df["Amount"].sum()
    st.sidebar.metric("Total Revenue", f"{total_rev:,.2f} Combined")
except:
    st.sidebar.metric("Total Revenue", "0.00")

# Compliance Level
evidence_count = 0
if MANIFEST_FILE.exists():
    try:
        with open(MANIFEST_FILE) as f:
            manifest = json.load(f)
            evidence_count = len(manifest) if isinstance(manifest, list) else len(manifest.get("artifacts", []))
    except:
        pass
st.sidebar.metric("Compliance Evidence", f"{evidence_count} Artefacts")

# Main Page
st.title("System Control Dashboard")

tabs = st.tabs(["🗺️ Strategy", "🔄 Workflows", "🧠 Reasoning", "💰 Financials", "🛡️ Governance", "⚡ Health"])

# Tab 1: Strategy & Roadmap
with tabs[0]:
    st.header("Strategische Roadmap V2.0")
    tasks, progress = load_roadmap()

    col1, col2 = st.columns([1, 3])
    with col1:
        st.metric("Gesamtfortschritt", f"{progress * 100:.1f}%")
        st.progress(progress)

    with col2:
        df_tasks = pd.DataFrame(tasks)
        if not df_tasks.empty:
            st.dataframe(df_tasks, use_container_width=True, hide_index=True)
        else:
            st.info("Keine Roadmap-Daten gefunden.")

# Tab 2: Workflow Control
with tabs[1]:
    st.header("Workflow Orchestrierung")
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
    st.header("🧠 Chain-of-Thought (CoT) Traces")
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

            st.divider()
            st.subheader("Entscheidungsschritte")

            for i, step in enumerate(trace_data.get("steps", [])):
                step_type = step.get("step_type", "reasoning").upper()
                timestamp = step.get("timestamp", "").split("T")[-1][:8]  # HH:MM:SS

                with st.chat_message("assistant" if step_type != "ERROR" else "user"):
                    st.write(f"**[{timestamp}] {step_type}**")
                    st.write(step.get("content", ""))
                    if step.get("metadata"):
                        st.caption(f"Metadata: {json.dumps(step['metadata'])}")

            # Interactive Replay & Edit Section
            st.divider()
            st.subheader("🛠️ Trace-Manipulation (Phase 86/22)")

            col1, col2 = st.columns(2)
            with col1:
                if st.button("🔄 Re-Run Agent with this Input", use_container_width=True):
                    st.warning(
                        "Re-Run Simulation: Triggering Orchestrator for " + trace_data.get("agent_name", "Agent")
                    )
                    # Here we would trigger the actual execution via a subprocess or direct call

            with col2:
                if st.button("🧪 Export for Self-Correction Training", use_container_width=True):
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
    st.header("Finanzübersicht & Budget-Steuerung")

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
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("USD Umsatz (EconomicEngine)")
            rev_chart = rev_df.groupby("Currency")["Amount"].sum()
            st.bar_chart(rev_chart)
        with col2:
            st.subheader("Letzte Transaktionen")
            st.dataframe(rev_df.tail(10).iloc[::-1], use_container_width=True)
    except:
        st.info("Keine USD-Finanzdaten verfügbar.")

# Tab 5: Governance
with tabs[4]:
    st.header("Governance & Compliance")

    if LIVE_METRICS_AVAILABLE:
        st.subheader("Autonomes Budget-Audit (Phase 120)")
        col1, col2 = st.columns([3, 1])
        with col2:
            if st.button("🔍 Audit jetzt starten", use_container_width=True):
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
        st.dataframe(audit_df.tail(20).iloc[::-1], use_container_width=True)

        st.subheader("Compliance-Status")
        st.write(f"**Gesammelte Beweise:** {evidence_count}")
        if evidence_count > 30:
            st.success("Level: G6 (Verified)")
        else:
            st.info(f"Level: G{min(6, evidence_count // 5)} (In Progress)")
    except:
        st.info("Keine Audit-Daten verfügbar.")

# Tab 6: System Health
with tabs[5]:
    st.header("System Performance & Hardware")

    # GPU Section
    gpus = get_gpu_info()
    if gpus:
        st.subheader("🚀 Hardware-Beschleunigung (GPU)")
        cols = st.columns(len(gpus))
        for idx, gpu in enumerate(gpus):
            with cols[idx]:
                st.metric(f"GPU {gpu['ID']}: {gpu['Name']}", f"{gpu['GPU Util (%)']}% Util")
                st.write(f"VRAM: {gpu['Memory Used (MB)']} / {gpu['Memory Total (MB)']} MB")
        st.dataframe(pd.DataFrame(gpus), use_container_width=True, hide_index=True)
    else:
        st.info("Keine NVIDIA-GPU erkannt oder Treiber nicht installiert. System nutzt CPU-Modus.")

    st.divider()
    st.subheader("Software-Metriken")
    try:
        with open(BENCHMARKS_FILE) as f:
            benchmarks = yaml.safe_load(f)

        if benchmarks and "benchmarks" in benchmarks:
            for b in benchmarks["benchmarks"]:
                if b.get("metric_name") == "System-Integrity":
                    st.metric("System Integrity", f"{b.get('value')}%")
                if b.get("workflow_name") == "MasterTestSuite_FullRun":
                    st.metric("P95 Latency", f"{b.get('p95')}s")

            st.subheader("Alle Metriken")
            st.json(benchmarks)
    except:
        st.info("Keine Benchmark-Daten verfügbar.")

st.divider()
st.caption(f"VO3LK3R Control Dashboard v2.0 | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
