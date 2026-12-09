"""Streamlit demo entry point: the review portal (queue of claims waiting for a human) and the claim file page.

Run from the repository root:  streamlit run app/streamlit_app.py
The claim file page (evidence graph, counterfactual, letter, reviewer) is in app/pages/claim_file.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # works without `pip install -e .`

import streamlit as st

from vericlaim.portal_ui import render_queue

st.set_page_config(page_title="VeriClaim", layout="wide")
st.navigation([st.Page(render_queue, title="Review portal", url_path="portal", default=True),
               st.Page("pages/claim_file.py", title="Claim file", url_path="claim-file"),
               st.Page("pages/dashboard.py", title="Dashboard", url_path="dashboard")]).run()
