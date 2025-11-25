# var_module.py
import streamlit as st
import numpy as np
import pandas as pd
import yfinance as yf
import matplotlib.pyplot as plt

def compute_covariance_var(returns, weights, portfolio_value, confidence_level):
    cov = returns.cov()
    portfolio_var = weights.T @ cov @ weights
    portfolio_std = np.sqrt(portfolio_var)
    mean_ret = np.dot(weights, returns.mean())
    z_scores = {0.90: 1.28, 0.95: 1.65, 0.99: 2.33}
    z = z_scores.get(confidence_level, 1.65)
    var = -(mean_ret - z * portfolio_std) * portfolio_value
    return var

def var_ui():
    st.set_page_config(page_title="Portfolio VaR Estimation", layout="wide")
    st.title("📉 Portfolio VaR Estimation")
    st.markdown("Estimate 1-day portfolio VaR using different methods.")

    input_method = st.radio("Input Mode", ["By Weight (%)", "By Amount (₹)"], horizontal=True)

    if "row_count" not in st.session_state:
        st.session_state.row_count = 3

    cols = st.columns([3, 2, 1])
    with cols[2]:
        if st.button("➕ Add Row"):
            st.session_state.row_count += 1
        if st.button("➖ Remove Row") and st.session_state.row_count > 1:
            st.session_state.row_count -= 1

    stocks, values = [], []
    for i in range(st.session_state.row_count):
        c1, c2 = st.columns([2, 1])
        stock = c1.text_input(f"Ticker {i+1}", key=f"stock_{i}").strip().upper()
        if input_method == "By Weight (%)":
            val = c2.number_input(f"Weight {i+1}", min_value=0.0, max_value=1.0, format="%.4f", key=f"weight_{i}")
        else:
            val = c2.number_input(f"Amount ₹{i+1}", min_value=0.0, key=f"amount_{i}")
        stocks.append(stock); values.append(val)

    confidence_level = st.selectbox("Confidence Level", [0.90, 0.95, 0.99], index=1)
    lookback_period = st.number_input("Lookback Period (trading days)", value=252)
    portfolio_value = st.number_input("Total Portfolio Value (₹)", value=1000000.0)

    if st.button("📊 Run VaR Analysis"):
        valid_stocks = [s for s in stocks if s != '']
        present_values = values[:len(valid_stocks)]

        if len(valid_stocks) == 0:
            st.error("Please enter at least one valid stock ticker.")
            return

        if input_method == "By Weight (%)":
            if not np.isclose(sum(present_values), 1.0):
                st.error("Portfolio weights must sum to 1.")
                return
            weights = np.array(present_values)
        else:
            total_val = sum(present_values)
            if total_val <= 0:
                st.error("Total amounts must be > 0.")
                return
            weights = np.array(present_values) / total_val

        try:
            data = yf.download(valid_stocks, period=f"{lookback_period + 30}d", progress=False, auto_adjust=True, threads=False)
            if isinstance(data.columns, pd.MultiIndex):
                if 'Close' in data:
                    prices = data['Close']
                elif 'Adj Close' in data:
                    prices = data['Adj Close']
                else:
                    raise ValueError("No usable price data found.")
            else:
                prices = data

            prices = prices.dropna()
            if prices.empty or prices.shape[0] < 2:
                raise ValueError("Not enough price data to compute VaR.")

            returns = prices.pct_change().dropna()
            returns = returns[valid_stocks]
            portfolio_returns = returns @ weights

            mean_ret = portfolio_returns.mean()
            std_ret = portfolio_returns.std()

            z_scores = {0.90: 1.28, 0.95: 1.65, 0.99: 2.33}
            z = z_scores[confidence_level]

            hist_var_pct = np.percentile(portfolio_returns, (1 - confidence_level) * 100)
            hist_var_amt = -hist_var_pct * portfolio_value

            param_var_amt = -(mean_ret - z * std_ret) * portfolio_value

            sims = np.random.normal(mean_ret, std_ret, 10000)
            mc_var_pct = np.percentile(sims, (1 - confidence_level) * 100)
            mc_var_amt = -mc_var_pct * portfolio_value

            covar_var_amt = compute_covariance_var(returns, weights, portfolio_value, confidence_level)

            st.success("✅ VaR Computed Successfully")
            st.write("### VaR Results (1-Day)")
            st.write(f"- Historical VaR: ₹{hist_var_amt:,.2f}")
            st.write(f"- Parametric VaR: ₹{param_var_amt:,.2f}")
            st.write(f"- Monte Carlo VaR: ₹{mc_var_amt:,.2f}")
            st.write(f"- Covariance (Correlation) VaR: ₹{covar_var_amt:,.2f}")

            max_var_pct = max(hist_var_amt, param_var_amt, mc_var_amt, covar_var_amt) / portfolio_value
            if max_var_pct > 0.05:
                st.error(f"⚠️ High Risk: VaR is {max_var_pct:.2%} of portfolio value")
            elif max_var_pct > 0.025:
                st.warning(f"🟠 Moderate Risk: VaR is {max_var_pct:.2%} of portfolio value")
            else:
                st.success(f"🟢 Low Risk: VaR is {max_var_pct:.2%} of portfolio value")

            fig, ax = plt.subplots()
            ax.hist(portfolio_returns, bins=50, alpha=0.6, label='Portfolio Returns')
            ax.axvline(hist_var_pct, color='red', linestyle='--', label='Historical VaR')
            ax.legend()
            ax.set_title("Portfolio Return Distribution")
            st.pyplot(fig)
            stress_loss = -(mean_ret - 3*std_ret) * portfolio_value
            st.markdown(f"### Stress Test: Loss at -3 Sigma Move: ₹{stress_loss:,.2f}")
        except Exception as e:
            st.error(f"Error computing VaR: {e}")
