"""Streamlit demo, page 2: the claim file with the evidence graph, the counterfactual and the reviewer panel."""
import streamlit as st

from vericlaim.portal_ui import render_claim_file

st.set_page_config(page_title="VeriClaim - claim file", layout="wide")
render_claim_file()
