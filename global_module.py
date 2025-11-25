# global_module.py
import streamlit as st
from datetime import datetime, timedelta
import pandas as pd
import yfinance as yf
import feedparser
import time

# Short cache so UI updates more frequently; user can force-refresh
@st.cache_data(ttl=30)
def fetch_global_indices_df():
    """
    Fetch recent prices for major global indices.
    Returns a DataFrame and the latest timestamp seen (or None).
    """
    tickers = [
        ("Nikkei 225 (Japan)", "^N225"),
        ("KOSPI (South Korea)", "^KS11"),
        ("Shanghai Composite", "000001.SS"),
        ("Hang Seng (HK)", "^HSI"),
        ("Straits Times (Singapore)", "^STI"),
        ("ASX 200 (Australia)", "^AXJO"),
        ("NIFTY 50", "^NSEI"),
        ("BSE SENSEX", "^BSESN"),
        ("DAX (Germany)", "^GDAXI"),
        ("CAC 40 (France)", "^FCHI"),
        ("FTSE 100 (UK)", "^FTSE"),
        ("S&P 500", "^GSPC"),
        ("Dow Jones", "^DJI"),
        ("Nasdaq", "^IXIC"),
    ]

    rows = []
    last_timestamp = None

    for name, symbol in tickers:
        try:
            # fetch last 5 calendar days to be robust across timezones/exchanges
            df = yf.Ticker(symbol).history(period="5d", auto_adjust=True)
            if df is not None and not df.empty and len(df) >= 1:
                current = float(df["Close"].iloc[-1])
                prev = float(df["Close"].iloc[-2]) if len(df) >= 2 else current
                change = ((current - prev) / prev) * 100 if prev else 0.0
                rows.append({"Index": name, "Last": round(current, 2), "% Change": f"{round(change, 2)}%"})
                # track the latest timestamp across indices
                ts = df.index[-1]
                try:
                    # coerce to pandas.Timestamp if possible
                    ts = pd.to_datetime(ts)
                except Exception:
                    pass
                if last_timestamp is None:
                    last_timestamp = ts
                else:
                    try:
                        # choose the max (latest)
                        last_timestamp = max(last_timestamp, ts)
                    except Exception:
                        # if comparison fails, keep the existing one
                        pass
            else:
                rows.append({"Index": name, "Last": "N/A", "% Change": "N/A"})
        except Exception:
            rows.append({"Index": name, "Last": "N/A", "% Change": "N/A"})
            # small sleep to avoid very fast consecutive failures (defensive)
            time.sleep(0.05)

    df_out = pd.DataFrame(rows)
    return df_out, last_timestamp


@st.cache_data(ttl=300)
def fetch_macro_news():
    """
    Fetch recent macro/money market news from RSS feeds (last 24 hours).
    """
    rss_feeds = [
        "https://www.cnbc.com/id/100003114/device/rss/rss.html",
        "http://feeds.reuters.com/reuters/businessNews",
        "https://www.bloomberg.com/feed/podcast/etf-report.xml"
    ]
    all_news = []
    for url in rss_feeds:
        try:
            feed = feedparser.parse(url)
            source = getattr(feed.feed, "title", "") if hasattr(feed, "feed") else ""
            for entry in getattr(feed, "entries", []):
                published = None
                if hasattr(entry, "published_parsed"):
                    published = datetime(*entry.published_parsed[:6])
                elif hasattr(entry, "updated_parsed"):
                    published = datetime(*entry.updated_parsed[:6])
                if published and published >= datetime.now() - timedelta(days=1):
                    all_news.append({
                        "headline": getattr(entry, "title", ""),
                        "link": getattr(entry, "link", ""),
                        "source": source.split()[0] if source else "",
                        "published": published.strftime("%Y-%m-%d %H:%M")
                    })
        except Exception:
            # ignore feed failures
            continue

    # sort by published timestamp (string sorting is fine here since format is YYYY-MM-DD HH:MM)
    try:
        all_news_sorted = sorted(all_news, key=lambda x: x["published"], reverse=True)
    except Exception:
        all_news_sorted = all_news
    return all_news_sorted[:10]


def global_ui():
    """
    Streamlit UI for Global Market & Macro View.
    """
    st.title("🌐 Global Market & Macro View")
    st.markdown("Track major global indices and top macroeconomic news headlines.")

    # Refresh button: clears cache and instructs user to reload
    if st.button("🔄 Refresh Data (force)"):
        st.cache_data.clear()
        st.success("Cache cleared. Please refresh the browser (F5) to fetch fresh data.")
        st.stop()

    col1, col2 = st.columns([2, 3])

    with col1:
        st.subheader("🌍 Global Indices")
        df, last_ts = fetch_global_indices_df()
        st.dataframe(df, width='stretch', height=500)

        if last_ts is not None:
            try:
                ts_str = pd.to_datetime(last_ts).strftime("%Y-%m-%d %H:%M:%S")
            except Exception:
                ts_str = str(last_ts)
            st.caption(f"Data timestamp (last row used): {ts_str}")
        else:
            st.caption("Data timestamp: N/A (some indices may be unavailable)")

    with col2:
        st.subheader("📰 Macro News Highlights")
        news_items = fetch_macro_news()
        if news_items:
            for news in news_items:
                st.markdown(f"🔹 **[{news['headline']}]({news['link']})** — *{news['source']}* | *{news['published']}*")
        else:
            st.info("No macro news available in the last 24 hours.")

    st.markdown("---")
    st.caption(f"UI Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
