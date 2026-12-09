"""Streamlit demo, page 3: the evaluation dashboard (reads reports/metrics.json and reports/robustness.json)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))  # works without `pip install -e .`

import streamlit as st

from vericlaim.dashboard_ui import render_dashboard

try:  # already set when the page runs through the entry point
    st.set_page_config(page_title="VeriClaim - dashboard", layout="wide")
except st.errors.StreamlitAPIException:
    pass
render_dashboard()
