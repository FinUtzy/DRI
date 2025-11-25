# greek_module.py
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objs as go
from scipy.stats import norm

def black_scholes_greeks(spot, strike, time, rate, vol, option_type):
    # protect against zero time or vol
    if time <= 0 or vol <= 0:
        return {"Delta": 0.0, "Gamma": 0.0, "Vega": 0.0, "Theta (per day)": 0.0}

    d1 = (np.log(spot / strike) + (rate + 0.5 * vol ** 2) * time) / (vol * np.sqrt(time))
    d2 = d1 - vol * np.sqrt(time)

    if option_type.lower() == 'call':
        delta = norm.cdf(d1)
        theta = (-spot * norm.pdf(d1) * vol / (2 * np.sqrt(time)) -
                 rate * strike * np.exp(-rate * time) * norm.cdf(d2))
    else:
        delta = -norm.cdf(-d1)
        theta = (-spot * norm.pdf(d1) * vol / (2 * np.sqrt(time)) +
                 rate * strike * np.exp(-rate * time) * norm.cdf(-d2))

    gamma = norm.pdf(d1) / (spot * vol * np.sqrt(time))
    vega = spot * norm.pdf(d1) * np.sqrt(time)

    return {"Delta": delta, "Gamma": gamma, "Vega": vega / 100, "Theta (per day)": theta / 365}


def greeks_plot_vs_spot(strike, time, rate, vol, option_type):
    spot_range = np.linspace(max(0.1, 0.5 * strike), 1.5 * strike, 200)
    deltas, gammas, vegas, thetas = [], [], [], []
    for spot in spot_range:
        g = black_scholes_greeks(spot, strike, time, rate, vol, option_type)
        deltas.append(g['Delta'])
        gammas.append(g['Gamma'])
        vegas.append(g['Vega'])
        thetas.append(g['Theta (per day)'])

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=spot_range, y=deltas, mode='lines', name='Delta'))
    fig.add_trace(go.Scatter(x=spot_range, y=gammas, mode='lines', name='Gamma'))
    fig.add_trace(go.Scatter(x=spot_range, y=vegas, mode='lines', name='Vega'))
    fig.add_trace(go.Scatter(x=spot_range, y=thetas, mode='lines', name='Theta'))
    fig.update_layout(title='Greeks vs Spot Price', xaxis_title='Spot Price', yaxis_title='Value', template='plotly_dark')
    return fig


def greek_sensitivity_ui():
    st.subheader("📊 Greek Sensitivity Engine (Black–Scholes Based)")
    col1, col2 = st.columns(2)
    with col1:
        spot = st.number_input("Current Spot Price", value=100.0)
        strike = st.number_input("Strike Price", value=100.0)
        vol = st.number_input("Volatility (in %)", value=20.0) / 100
    with col2:
        time = st.number_input("Time to Expiry (in years)", value=0.5)
        rate = st.number_input("Risk-free Rate (in %)", value=6.0) / 100
        option_type = st.selectbox("Option Type", ['Call', 'Put'])

    if st.button("Calculate Greeks"):
        greeks = black_scholes_greeks(spot, strike, time, rate, vol, option_type)
        st.write("### 📋 Greeks Output")
        df = pd.DataFrame(list(greeks.items()), columns=["Greek", "Value"])
        st.dataframe(df, width='stretch')
        st.write("### 📈 Greek Sensitivity vs Spot")
        fig = greeks_plot_vs_spot(strike, time, rate, vol, option_type)
        st.plotly_chart(fig, width='stretch')
