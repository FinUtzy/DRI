# app.py
import streamlit as st

from global_module import global_ui
from india_module import india_ui
from var_module import var_ui
from greek_module import greek_sensitivity_ui
from strategies import strategy_ui

st.set_page_config(page_title="Derivatives Risk Intelligence Platform", layout="wide")

st.sidebar.title("🧮 Derivatives Risk Intelligence")
selected = st.sidebar.radio("Go to", [
    "🌐 Global Snapshot",
    "🇮🇳 India Snapshot",
    "📉 VaR Estimation",
    "🧠 Option Strategy Simulator",
    "🧮 Greeks & IV Visualization"
])

if selected == "🌐 Global Snapshot":
    global_ui()
elif selected == "🇮🇳 India Snapshot":
    india_ui()
elif selected == "📉 VaR Estimation":
    var_ui()
elif selected == "🧮 Greeks & IV Visualization":
    greek_sensitivity_ui()
elif selected == "🧠 Option Strategy Simulator":
    strategy_ui()
