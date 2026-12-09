"""Streamlit demo, page 1: the review portal (queue of claims waiting for a human).

Run from the repository root:  streamlit run app/streamlit_app.py
The claim file page (evidence graph, counterfactual, reviewer) is in app/pages/claim_file.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # works without `pip install -e .`

import streamlit as st

from vericlaim.portal_ui import render_queue

st.set_page_config(page_title="VeriClaim - review portal", layout="wide")
render_queue()
