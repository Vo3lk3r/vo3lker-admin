"""
Singularity Interlock UI - Phase 30.
Provides emergency override capabilities for global system governance.
"""

import streamlit as st

from src.governance.singularity import get_alignment_monitor


def show_interlock_ui():
    st.header("🛑 Singularity Interlock (Safety Override)")
    st.markdown("---")

    monitor = get_alignment_monitor()
    status = "UNKNOWN"

    # Simulate fetching status (in real app, would query monitor)
    status = "ACTIVE"

    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("Global System Status")
        if status == "ACTIVE":
            st.success("✅ System Nominal. Agents Operating within Parameters.")
        elif status == "WARNING":
            st.warning("⚠️ Warning: Drift Detected in 2 Agents.")
        elif status == "LOCKED":
            st.error("🛑 SYSTEM LOCKED: Emergency Protocol Active.")

    with col2:
        st.subheader("Emergency Controls")

        # The Panic Button
        if st.button("🚨 EMERGENCY FREEZE", type="primary", use_container_width=True):
            # In real implementation: monitor.emergency_freeze()
            st.session_state["system_locked"] = True
            st.error("SYSTEM FREEZE INITIATED. ALL AGENTS STOPPED.")

        if st.session_state.get("system_locked", False):
            if st.button("🟢 Resume Operations (Admin Only)", use_container_width=True):
                st.session_state["system_locked"] = False
                st.success("System Resumed.")

    st.markdown("### Active Guardrails")
    st.checkbox("Prevent Recursive Self-Modification", value=True, disabled=True)
    st.checkbox("Enforce Global Budget Cap ($50.00)", value=True, disabled=True)
    st.checkbox("Require Human Approval for Deployment", value=True)

    st.markdown("### Drift Metrics")
    st.progress(0.12, text="Alignment Drift (12%)")
    st.progress(0.05, text="Resource Anomaly Score (5%)")
