"""Streamlit demo, page 2: the claim file with the evidence graph, the counterfactual and the reviewer panel."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))  # works without `pip install -e .`

import streamlit as st

from vericlaim.portal_ui import render_claim_file

try:  # already set when the page runs through the entry point
    st.set_page_config(page_title="VeriClaim - claim file", layout="wide")
except st.errors.StreamlitAPIException:
    pass
render_claim_file()
