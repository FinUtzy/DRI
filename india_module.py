# india_module.py
import time
from math import ceil
import streamlit as st
import pandas as pd
import yfinance as yf
from datetime import datetime

# put your tickers here
INDIAN_INDEX_TICKERS = {
    "NIFTY 50": "^NSEI",
    "SENSEX": "^BSESN",
    "NIFTY BANK": "^NSEBANK",
    "NIFTY FIN SERVICE": "^NSEFIN",
    "NIFTY IT": "^CNXIT",
    "NIFTY FMCG": "^CNXFMCG",
    "NIFTY PHARMA": "^CNXPHARMA",
    "NIFTY AUTO": "^CNXAUTO",
    "NIFTY REALTY": "^CNXREALTY",
    "NIFTY METAL": "^CNXMETAL",
    "NIFTY ENERGY": "^CNXENERGY",
    "NIFTY PSU BANK": "^CNXPSUBANK",
    "NIFTY COMMODITIES": "^CNXCOMMODITIES"
}

NIFTY_CONST = [
    "RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS", "ICICIBANK.NS", "SBIN.NS", "ITC.NS", "KOTAKBANK.NS",
    "AXISBANK.NS", "HINDUNILVR.NS", "LT.NS", "ASIANPAINT.NS", "BHARTIARTL.NS", "HCLTECH.NS", "BAJFINANCE.NS",
    "WIPRO.NS", "SUNPHARMA.NS", "ULTRACEMCO.NS", "TITAN.NS", "TATAMOTORS.NS", "POWERGRID.NS", "JSWSTEEL.NS",
    "MARUTI.NS", "ADANIENT.NS", "HINDALCO.NS", "ONGC.NS", "NTPC.NS", "COALINDIA.NS", "BPCL.NS", "TECHM.NS"
]

# Cache price map for 2 minutes to reduce YFinance calls
@st.cache_data(ttl=120)
def download_in_batches(tickers, period="2d", interval="1d", batch_size=6, pause=1.0):
    all_data = {}
    n = len(tickers)
    for i in range(0, n, batch_size):
        batch = tickers[i:i+batch_size]
        try:
            data = yf.download(batch, period=period, interval=interval, group_by='ticker',
                               progress=False, auto_adjust=True, threads=False)
            if isinstance(data.columns, pd.MultiIndex):
                for t in batch:
                    try:
                        all_data[t] = data[t]
                    except Exception:
                        all_data[t] = None
            else:
                all_data[batch[0]] = data
        except Exception:
            # simple retry with backoff
            time.sleep(pause * 2)
            try:
                data = yf.download(batch, period=period, interval=interval, group_by='ticker',
                                   progress=False, auto_adjust=True, threads=False)
                if isinstance(data.columns, pd.MultiIndex):
                    for t in batch:
                        try:
                            all_data[t] = data[t]
                        except Exception:
                            all_data[t] = None
                else:
                    all_data[batch[0]] = data
            except Exception:
                for t in batch:
                    all_data[t] = None
        time.sleep(pause)
    return all_data


@st.cache_data(ttl=120)
def fetch_indian_indices():
    records = []
    for name, symbol in INDIAN_INDEX_TICKERS.items():
        try:
            data = yf.Ticker(symbol).history(period="2d", auto_adjust=True)
            if len(data) >= 2:
                last = float(data['Close'].iloc[-1])
                prev = float(data['Close'].iloc[-2])
                pct_change = ((last - prev) / prev) * 100
                records.append({"Index": name, "Last": round(last, 2), "% Change": f"{pct_change:.2f}%"})
            else:
                records.append({"Index": name, "Last": "N/A", "% Change": "N/A"})
        except Exception:
            records.append({"Index": name, "Last": "N/A", "% Change": "N/A"})
    return pd.DataFrame(records)


def fetch_nifty_gainers_losers(constituents=NIFTY_CONST):
    data_map = download_in_batches(constituents, period="2d", interval="1d", batch_size=6, pause=1.0)
    gainers = []
    losers = []
    for ticker in constituents:
        df = data_map.get(ticker)
        try:
            if df is None or df.empty or len(df) < 2:
                continue
            close_today = float(df['Close'].iloc[-1])
            close_yesterday = float(df['Close'].iloc[-2])
            change = (close_today - close_yesterday) / close_yesterday * 100
            row = {"Stock": ticker.replace(".NS", ""), "Last": round(close_today, 2), "% Change": round(change, 2)}
            if change >= 0:
                gainers.append(row)
            else:
                losers.append(row)
        except Exception:
            continue

    gainers_df = pd.DataFrame(sorted(gainers, key=lambda x: -x["% Change"])[:5])
    losers_df = pd.DataFrame(sorted(losers, key=lambda x: x["% Change"])[:5])
    return gainers_df, losers_df


def india_ui():
    st.title("🇮🇳 Indian Markets Dashboard")
    st.markdown("Real-time view of Indian indices and top market movers. (Note: Yahoo Finance may rate-limit rapid repeated requests.)")

    col1, col2 = st.columns([3, 2])

    with col1:
        st.subheader("📈 Indian Indices")
        df = fetch_indian_indices()
        st.dataframe(df, width='stretch')

    with col2:
        st.subheader("🏆 Top Gainers / 📉 Top Losers")
        gainers, losers = fetch_nifty_gainers_losers()
        st.write("Top Gainers")
        if not gainers.empty:
            st.dataframe(gainers, width='stretch')
        else:
            st.write("No gainer data available (maybe rate-limited).")

        st.write("Top Losers")
        if not losers.empty:
            st.dataframe(losers, width='stretch')
        else:
            st.write("No loser data available (maybe rate-limited).")

    st.markdown("---")
    st.caption(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
