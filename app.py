import streamlit as st
import streamlit.components.v1 as components
import yfinance as yf
import pandas as pd
import requests

st.set_page_config(
    page_title="The 500 Market Scope",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Dark theme CSS for trading terminal look
st.markdown("""
<style>
    .stApp {
        background-color: #0e1117;
    }
    .metric-card {
        background: linear-gradient(135deg, #1a1f2e 0%, #151922 100%);
        border: 1px solid #2d3748;
        border-radius: 10px;
        padding: 15px;
        text-align: center;
    }
    .metric-label {
        color: #718096;
        font-size: 12px;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-bottom: 5px;
    }
    .metric-value {
        color: #fff;
        font-size: 20px;
        font-weight: bold;
    }
    .metric-positive {
        color: #00d395;
    }
    .metric-negative {
        color: #ff6b6b;
    }
    .main-header {
        color: #fff;
        font-size: 28px;
        font-weight: bold;
        margin-bottom: 20px;
    }
    div[data-testid="stHorizontalBlock"] {
        gap: 10px;
    }
</style>
""", unsafe_allow_html=True)

# Fallback list of top 10 tech stocks if Wikipedia scraping fails
FALLBACK_STOCKS = [
    ("AAPL", "Apple Inc.", "Information Technology"),
    ("MSFT", "Microsoft Corporation", "Information Technology"),
    ("NVDA", "NVIDIA Corporation", "Information Technology"),
    ("GOOGL", "Alphabet Inc. (Class A)", "Communication Services"),
    ("AMZN", "Amazon.com Inc.", "Consumer Discretionary"),
    ("META", "Meta Platforms Inc.", "Communication Services"),
    ("TSLA", "Tesla Inc.", "Consumer Discretionary"),
    ("AMD", "Advanced Micro Devices Inc.", "Information Technology"),
    ("NFLX", "Netflix Inc.", "Communication Services"),
    ("CRM", "Salesforce Inc.", "Information Technology"),
]

# Common NASDAQ-listed stocks (tech-heavy)
NASDAQ_STOCKS = {
    "AAPL", "MSFT", "AMZN", "GOOGL", "GOOG", "META", "TSLA", "NVDA", "PYPL", "INTC",
    "CMCSA", "NFLX", "ADBE", "CSCO", "PEP", "AVGO", "TXN", "COST", "TMUS", "QCOM",
    "AMGN", "SBUX", "AMD", "INTU", "ISRG", "MDLZ", "GILD", "ADP", "BKNG", "FISV",
    "VRTX", "REGN", "ATVI", "MU", "LRCX", "ADI", "CSX", "KLAC", "MNST", "KDP",
    "MAR", "SNPS", "PANW", "ORLY", "FTNT", "MELI", "KHC", "CDNS", "ASML", "ABNB",
    "DXCM", "NXPI", "EXC", "AEP", "MRVL", "PAYX", "CTAS", "BIIB", "XEL", "PCAR",
    "CRWD", "CPRT", "ROST", "SGEN", "WDAY", "VRSK", "ODFL", "IDXX", "DLTR", "EA",
    "FAST", "WBD", "ILMN", "ZS", "ANSS", "DDOG", "BKR", "TEAM", "LCID", "RIVN",
    "ZM", "DOCU", "OKTA", "SPLK", "SIRI", "ROKU", "JD", "BIDU", "PDD", "NTES"
}


def get_exchange(ticker):
    """Guess the exchange for TradingView widget. Default to NASDAQ for tech stocks."""
    # Clean ticker (remove any dots for class shares)
    clean_ticker = ticker.replace(".", "")

    if clean_ticker in NASDAQ_STOCKS:
        return "NASDAQ"

    # Common NYSE patterns (financials, industrials, consumer staples)
    nyse_patterns = ["BRK", "JPM", "JNJ", "V", "WMT", "PG", "UNH", "HD", "MA", "BAC",
                     "DIS", "VZ", "KO", "MRK", "PFE", "T", "ABT", "CVX", "XOM", "WFC",
                     "MMM", "IBM", "GE", "BA", "CAT", "DD", "HON", "GS", "AXP", "NKE",
                     "MCD", "UPS", "LOW", "LMT", "RTX", "BLK", "SPGI", "C", "TGT", "F"]

    if clean_ticker in nyse_patterns:
        return "NYSE"

    # Default to NASDAQ for S&P 500 stocks (most are there or it works anyway)
    return "NASDAQ"


def create_tradingview_widget(symbol, exchange="NASDAQ", height=600):
    """Create TradingView Advanced Chart widget HTML."""
    full_symbol = f"{exchange}:{symbol}"

    widget_html = f"""
    <!-- TradingView Widget BEGIN -->
    <div class="tradingview-widget-container" style="height:{height}px;width:100%">
      <div id="tradingview_chart" style="height:100%;width:100%"></div>
      <script type="text/javascript" src="https://s3.tradingview.com/tv.js"></script>
      <script type="text/javascript">
      new TradingView.widget({{
        "autosize": true,
        "symbol": "{full_symbol}",
        "interval": "D",
        "timezone": "America/New_York",
        "theme": "dark",
        "style": "1",
        "locale": "en",
        "toolbar_bg": "#0e1117",
        "enable_publishing": false,
        "allow_symbol_change": false,
        "hide_side_toolbar": false,
        "studies": ["MASimple@tv-basicstudies", "MASimple@tv-basicstudies"],
        "studies_overrides": {{
            "moving average.length": 20,
            "moving average.linewidth": 1,
            "moving average.source": "close"
        }},
        "container_id": "tradingview_chart",
        "hide_top_toolbar": false,
        "save_image": false,
        "backgroundColor": "#0e1117",
        "gridColor": "#1e2530"
      }});
      </script>
    </div>
    <!-- TradingView Widget END -->
    """
    return widget_html


@st.cache_data(ttl=3600, show_spinner="Fetching stock prices...")
def get_sp500_tickers():
    """Scrape S&P 500 tickers from Wikipedia and fetch prices for top 50."""
    try:
        url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        tables = pd.read_html(response.text)
        df = tables[0]
        df = df[["Symbol", "Security", "GICS Sector"]].copy()
        df.columns = ["Symbol", "Security", "Sector"]

        # Fetch prices for top 50 tickers using batch download
        top_50_tickers = df["Symbol"].head(50).tolist()
        # Fix tickers with dots (e.g., BRK.B -> BRK-B for yfinance)
        yf_tickers = [t.replace(".", "-") for t in top_50_tickers]

        try:
            # Batch download current prices (much faster than individual requests)
            price_data = yf.download(yf_tickers, period="1d", progress=False)
            if not price_data.empty and "Close" in price_data.columns:
                # Get the latest close prices
                latest_prices = price_data["Close"].iloc[-1]

                # Create price lookup dict (convert back to original ticker format)
                price_dict = {}
                for orig, yf_tick in zip(top_50_tickers, yf_tickers):
                    if yf_tick in latest_prices.index:
                        price = latest_prices[yf_tick]
                        if pd.notna(price) and price > 0:
                            price_dict[orig] = price
        except Exception:
            price_dict = {}

        # Create Label column with prices where available
        def create_label(row):
            symbol = row["Symbol"]
            security = row["Security"]
            if symbol in price_dict:
                price = price_dict[symbol]
                return f"{symbol} - {security} (${price:.2f})"
            return f"{symbol} - {security}"

        df["Label"] = df.apply(create_label, axis=1)
        df["Display"] = df["Symbol"] + " - " + df["Security"]

        return df, True
    except Exception as e:
        st.warning(f"Could not fetch S&P 500 list: {e}. Using fallback stocks.")
        df = pd.DataFrame(FALLBACK_STOCKS, columns=["Symbol", "Security", "Sector"])
        df["Label"] = df["Symbol"] + " - " + df["Security"]
        df["Display"] = df["Symbol"] + " - " + df["Security"]
        return df, False


def extract_ticker_from_label(label):
    """Extract ticker symbol from label string (handles price in parentheses)."""
    # Label format: "AAPL - Apple Inc. ($150.00)" or "AAPL - Apple Inc."
    return label.split(" - ")[0].strip()


@st.cache_data(ttl=60)
def get_stock_info(ticker):
    """Fetch stock info for metrics display."""
    try:
        stock = yf.Ticker(ticker)
        info = stock.info
        return info
    except Exception:
        return None


def format_large_number(value, prefix="$"):
    """Format large numbers with B/M/K suffixes."""
    if value is None or value == 0:
        return "N/A"
    if value >= 1_000_000_000_000:
        return f"{prefix}{value / 1_000_000_000_000:.2f}T"
    if value >= 1_000_000_000:
        return f"{prefix}{value / 1_000_000_000:.2f}B"
    if value >= 1_000_000:
        return f"{prefix}{value / 1_000_000:.2f}M"
    if value >= 1_000:
        return f"{prefix}{value / 1_000:.2f}K"
    return f"{prefix}{value:,.2f}"


def format_price(value):
    """Format price as currency."""
    if value is None or value == 0:
        return "N/A"
    return f"${value:,.2f}"


def format_percent(value):
    """Format percentage with color indicator."""
    if value is None:
        return "N/A", "neutral"
    color = "positive" if value >= 0 else "negative"
    return f"{value:+.2f}%", color


def create_metric_card(label, value, color_class=""):
    """Create a styled metric card."""
    value_class = f"metric-value {color_class}" if color_class else "metric-value"
    return f"""
    <div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="{value_class}">{value}</div>
    </div>
    """


# ============ MAIN APP ============

st.markdown('<div class="main-header">📈 The 500 Market Scope</div>', unsafe_allow_html=True)

# Load S&P 500 tickers
sp500_df, is_full_list = get_sp500_tickers()

if not is_full_list:
    st.info("Showing top 10 tech stocks as fallback.")

if sp500_df is not None and not sp500_df.empty:
    # Get unique sectors and add "All Sectors" option
    sectors = ["All Sectors"] + sorted(sp500_df["Sector"].unique().tolist())

    # Top row: Sector filter, Stock selector, Customize View
    col_sector, col_select, col_customize = st.columns([2, 3, 2])

    with col_sector:
        selected_sector = st.selectbox(
            "Filter by Sector",
            options=sectors,
            index=0,
            label_visibility="collapsed"
        )

    # Filter stocks by selected sector
    if selected_sector == "All Sectors":
        filtered_df = sp500_df
    else:
        filtered_df = sp500_df[sp500_df["Sector"] == selected_sector]

    with col_select:
        # Use Label column which includes prices for top 50 stocks
        options = filtered_df["Label"].tolist()
        selected = st.selectbox("Select Stock", options, index=0, label_visibility="collapsed")
        ticker = extract_ticker_from_label(selected)

    # Customize View multiselect
    METRIC_OPTIONS = ["Price", "24h Change", "Market Cap", "Volume", "Day High", "Day Low", "Open", "Prev Close"]

    with col_customize:
        selected_metrics = st.multiselect(
            "Customize View",
            options=METRIC_OPTIONS,
            default=METRIC_OPTIONS,
            label_visibility="collapsed",
            placeholder="Customize View"
        )

    # Fetch stock info for metrics
    with st.spinner(f"Loading {ticker}..."):
        info = get_stock_info(ticker)

    if info is not None:
        # Extract all metrics
        current_price = info.get("currentPrice") or info.get("regularMarketPrice") or 0
        prev_close = info.get("previousClose") or info.get("regularMarketPreviousClose") or 0
        day_high = info.get("dayHigh") or info.get("regularMarketDayHigh") or 0
        day_low = info.get("dayLow") or info.get("regularMarketDayLow") or 0
        open_price = info.get("open") or info.get("regularMarketOpen") or 0
        market_cap = info.get("marketCap") or 0
        volume = info.get("volume") or info.get("regularMarketVolume") or 0

        # Calculate 24h change
        if prev_close and current_price:
            change_24h = ((current_price - prev_close) / prev_close) * 100
        else:
            change_24h = None

        change_str, change_color = format_percent(change_24h)
        color_class = f"metric-{change_color}" if change_color != "neutral" else ""

        # Company name header
        company_name = info.get("shortName", ticker)
        st.markdown(f"### {company_name} ({ticker})")

        # ============ DYNAMIC METRICS GRID ============
        metrics_data = {
            "Price": ("Current Price", format_price(current_price), ""),
            "24h Change": ("24h Change", change_str, color_class),
            "Market Cap": ("Market Cap", format_large_number(market_cap), ""),
            "Volume": ("Volume", format_large_number(volume, ""), ""),
            "Day High": ("Day High", format_price(day_high), "metric-positive"),
            "Day Low": ("Day Low", format_price(day_low), "metric-negative"),
            "Open": ("Open Price", format_price(open_price), ""),
            "Prev Close": ("Prev Close", format_price(prev_close), ""),
        }

        # Filter to only selected metrics (preserve order from METRIC_OPTIONS)
        active_metrics = [m for m in METRIC_OPTIONS if m in selected_metrics]

        if active_metrics:
            num_metrics = len(active_metrics)

            # Split into rows of 4
            for row_start in range(0, num_metrics, 4):
                row_metrics = active_metrics[row_start:row_start + 4]
                cols = st.columns(len(row_metrics))

                for idx, metric_key in enumerate(row_metrics):
                    label, value, css_class = metrics_data[metric_key]
                    with cols[idx]:
                        st.markdown(create_metric_card(label, value, css_class), unsafe_allow_html=True)

                if row_start + 4 < num_metrics:
                    st.markdown("<div style='height: 10px'></div>", unsafe_allow_html=True)

        st.markdown("<div style='height: 20px'></div>", unsafe_allow_html=True)

        # ============ TRADINGVIEW CHART ============
        exchange = get_exchange(ticker)
        widget_html = create_tradingview_widget(ticker, exchange, height=600)
        components.html(widget_html, height=620)

    else:
        st.error(f"Unable to fetch data for {ticker}. Please try another stock.")

# Footer
st.divider()
st.caption("Chart powered by TradingView. Metrics from Yahoo Finance. Not financial advice.")
