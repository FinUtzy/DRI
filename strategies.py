# strategies.py
import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import matplotlib.pyplot as plt

STRATEGY_TEMPLATES = {
    "Bullish": {
        "Long Call": [{"type": "Call", "action": "Buy"}],
        "Bull Call Spread": [{"type": "Call", "action": "Buy"}, {"type": "Call", "action": "Sell"}],
        "Covered Call": [{"type": "Call", "action": "Sell"}],
    },
    "Bearish": {
        "Long Put": [{"type": "Put", "action": "Buy"}],
        "Bear Put Spread": [{"type": "Put", "action": "Buy"}, {"type": "Put", "action": "Sell"}],
    },
    "Neutral": {
        "Iron Butterfly": [
            {"type": "Put", "action": "Buy"},
            {"type": "Put", "action": "Sell"},
            {"type": "Call", "action": "Sell"},
            {"type": "Call", "action": "Buy"}
        ],
    },
    "Volatile": {
        "Long Straddle": [{"type": "Call", "action": "Buy"}, {"type": "Put", "action": "Buy"}],
    },
}

INDEX_SYMBOLS = {"NIFTY": "^NSEI", "BANKNIFTY": "^NSEBANK"}

@st.cache_data(ttl=120)
def get_live_index_price(index_name):
    symbol = INDEX_SYMBOLS.get(index_name)
    if not symbol:
        return None
    try:
        ticker = yf.Ticker(symbol)
        data = ticker.history(period="1d", auto_adjust=True)
        if not data.empty:
            return float(data["Close"].iloc[-1])
    except Exception:
        return None

def option_payoff(option_type, action, strike, premium, underlying_prices):
    direction = 1 if action.lower() == "buy" else -1
    if option_type.lower() == "call":
        intrinsic = np.maximum(underlying_prices - strike, 0)
    else:
        intrinsic = np.maximum(strike - underlying_prices, 0)
    return direction * (intrinsic - premium)

def strategy_payoff(legs, underlying_prices):
    payoff = np.zeros_like(underlying_prices, dtype=float)
    for leg in legs:
        payoff += option_payoff(leg["type"], leg["action"], leg["strike"], leg["premium"], underlying_prices)
    return payoff

def invested_amount(legs):
    return sum(leg["premium"] if leg["action"].lower() == "buy" else -leg["premium"] for leg in legs)

def strategy_ui():
    st.title("Options Strategy Simulator")
    index = st.selectbox("Select Index", list(INDEX_SYMBOLS.keys()))
    live_price = get_live_index_price(index)
    if live_price:
        st.markdown(f"**{index} Live Last Price:** {live_price:.2f}")
    else:
        st.warning(f"Could not fetch live price for {index} (Yahoo may rate-limit)")

    outlook = st.selectbox("Market Outlook", list(STRATEGY_TEMPLATES.keys()))
    strategy = st.selectbox("Strategy", list(STRATEGY_TEMPLATES[outlook].keys()))
    st.header(f"{strategy} ({outlook})")

    default_strike = round(live_price, -2) if live_price else 18000
    legs = []

    with st.form("Fill legs", clear_on_submit=False):
        for i, leg_template in enumerate(STRATEGY_TEMPLATES[outlook][strategy]):
            st.subheader(f"Leg {i+1}: {leg_template['action']} {leg_template['type']}")
            strike = st.number_input(f"Strike for leg {i+1}", min_value=0, max_value=200000, value=int(default_strike), key=f"strike_{i}")
            premium = st.number_input(f"Premium for leg {i+1}", min_value=0.0, max_value=10000.0, value=0.0, key=f"premium_{i}", format="%.2f")
            legs.append({"type": leg_template["type"], "action": leg_template["action"], "strike": strike, "premium": premium})
        submitted = st.form_submit_button("Simulate Strategy")

    if submitted:
        st.write("#### Your Strategy Legs")
        df_legs = pd.DataFrame(legs)
        st.table(df_legs, width='stretch')
        if any(leg["premium"] <= 0.0 for leg in legs):
            st.warning("Please enter a premium for all legs before running the simulation.")
        else:
            spot_range = np.arange(default_strike * 0.75, default_strike * 1.25 + 1, step=50)
            payoff = strategy_payoff(legs, spot_range)
            invest_amt = invested_amount(legs)
            max_profit = np.max(payoff)
            max_loss = np.min(payoff)

            st.write(f"**Net Premium Paid (Invested)**: ₹{invest_amt:,.2f}")
            st.write(f"**Maximum Profit**: ₹{max_profit:,.2f}")
            st.write(f"**Maximum Loss**: ₹{max_loss:,.2f}")

            fig, ax = plt.subplots(figsize=(8, 5))
            ax.plot(spot_range, payoff, label="Net Payoff")
            ax.axhline(0, color='gray', ls='--')
            ax.axvline(default_strike, color='red', ls=':', label='ATM')
            ax.set_title("Payoff Diagram")
            ax.set_xlabel("Underlying Price at Expiry")
            ax.set_ylabel("P/L (per lot)")
            ax.legend()
            ax.grid(True)
            st.pyplot(fig)
