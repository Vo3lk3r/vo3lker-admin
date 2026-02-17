from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

import streamlit as st


def page_setup(page_title: str = "Vo3lk3r Command Center", page_icon: str = "🧠") -> None:
    """Call once at the top of your entrypoint file (before any other Streamlit calls)."""
    st.set_page_config(page_title=page_title, page_icon=page_icon, layout="wide")

    # Subtle spacing + readable typography + cleaner cards
    st.markdown(
        """
        <style>
          /* tighter top padding */
          .block-container { padding-top: 1.0rem; padding-bottom: 2.0rem; }

          /* nicer section headers */
          h1, h2, h3 { letter-spacing: -0.02em; }

          /* dataframe: less "cramped" */
          div[data-testid="stDataFrame"] { border-radius: 14px; overflow: hidden; }

          /* metric: a bit more compact */
          div[data-testid="stMetric"] { padding: 0.25rem 0.0rem; }

          /* remove empty space on mobile */
          @media (max-width: 768px) {
            .block-container { padding-left: 1rem; padding-right: 1rem; }
          }
        </style>
        """,
        unsafe_allow_html=True,
    )


@dataclass(frozen=True)
class KPI:
    label: str
    value: str
    delta: str | None = None
    help: str | None = None


def kpi_row(kpis: Iterable[KPI], cols: int = 4) -> None:
    """Renders KPIs in a bordered "card" grid using st.metric."""
    kpis = list(kpis)
    if not kpis:
        return

    chunks = [kpis[i : i + cols] for i in range(0, len(kpis), cols)]
    for chunk in chunks:
        columns = st.columns(len(chunk))
        for c, k in zip(columns, chunk, strict=False):
            with c:
                with st.container(border=True):
                    st.metric(label=k.label, value=k.value, delta=k.delta, help=k.help)


def section(title: str, right: str | None = None) -> None:
    """Header line with optional right-aligned helper text."""
    left_col, right_col = st.columns([3, 1])
    with left_col:
        st.subheader(title)
    if right:
        with right_col:
            st.caption(right)
