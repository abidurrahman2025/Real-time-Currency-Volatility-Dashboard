import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import numpy as np
from datetime import datetime, timedelta
import time
import warnings

warnings.filterwarnings('ignore')

# Page configuration
st.set_page_config(
    page_title="Real-time Currency Volatility Dashboard",
    page_icon="💹",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1E3A8A;
        text-align: center;
        margin-bottom: 1rem;
    }
    .metric-card {
        background-color: #f8f9fa;
        border-radius: 10px;
        padding: 1rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .stAlert {
        border-radius: 10px;
    }
</style>
""", unsafe_allow_html=True)

# Title
st.markdown('<h1 class="main-header">💹 Real-time Currency Volatility Dashboard</h1>', unsafe_allow_html=True)

# Sidebar configuration
with st.sidebar:
    st.header("Dashboard Settings")

    # Currency pairs selection
    currency_pairs = st.multiselect(
        "Select Currency Pairs",
        ["EURUSD=X", "GBPUSD=X", "USDJPY=X", "AUDUSD=X", "USDCAD=X", "USDCHF=X", "NZDUSD=X"],
        default=["EURUSD=X", "GBPUSD=X", "USDJPY=X"]
    )

    # Time period
    period = st.selectbox(
        "Time Period",
        ["1d", "5d", "1mo", "3mo", "6mo", "1y"],
        index=2
    )

    # Interval
    interval = st.selectbox(
        "Data Interval",
        ["1m", "5m", "15m", "30m", "1h", "1d"],
        index=2
    )

    # Volatility calculation window
    vol_window = st.slider(
        "Volatility Window (hours)",
        min_value=1,
        max_value=72,
        value=24
    )

    # Update frequency
    update_freq = st.slider(
        "Update Frequency (seconds)",
        min_value=5,
        max_value=60,
        value=30
    )

    # Refresh control
    auto_refresh = st.checkbox("Auto Refresh", value=True)
    if st.button("Refresh Now"):
        st.rerun()


# Function to calculate volatility metrics
def calculate_volatility(df, window=24):
    """Calculate various volatility metrics"""
    # Log returns
    df['returns'] = np.log(df['Close'] / df['Close'].shift(1))

    # Rolling standard deviation (historical volatility)
    df['volatility'] = df['returns'].rolling(window=window).std() * np.sqrt(252) * 100

    # Garman-Klass volatility estimator
    df['log_hl'] = np.log(df['High'] / df['Low'])
    df['log_co'] = np.log(df['Close'] / df['Open'])
    df['gk_volatility'] = np.sqrt(0.5 * df['log_hl'] ** 2 - (2 * np.log(2) - 1) * df['log_co'] ** 2)

    # True range
    df['tr1'] = df['High'] - df['Low']
    df['tr2'] = abs(df['High'] - df['Close'].shift(1))
    df['tr3'] = abs(df['Low'] - df['Close'].shift(1))
    df['true_range'] = df[['tr1', 'tr2', 'tr3']].max(axis=1)
    df['atr'] = df['true_range'].rolling(window=window).mean()

    return df


# Function to fetch currency data
@st.cache_data(ttl=300)  # Cache for 5 minutes
def fetch_currency_data(pairs, period, interval):
    """Fetch currency data from Yahoo Finance"""
    data_dict = {}

    for pair in pairs:
        try:
            ticker = yf.Ticker(pair)
            # Get currency name
            name_map = {
                "EURUSD=X": "EUR/USD",
                "GBPUSD=X": "GBP/USD",
                "USDJPY=X": "USD/JPY",
                "AUDUSD=X": "AUD/USD",
                "USDCAD=X": "USD/CAD",
                "USDCHF=X": "USD/CHF",
                "NZDUSD=X": "NZD/USD"
            }
            name = name_map.get(pair, pair)

            # Download data
            df = ticker.history(period=period, interval=interval)

            if not df.empty:
                # Calculate volatility
                df = calculate_volatility(df)
                df['pair'] = name
                data_dict[name] = df

        except Exception as e:
            st.warning(f"Error fetching {pair}: {str(e)}")

    return data_dict


# Main dashboard layout
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("📈 Real-time Currency Prices")

    # Fetch data
    data_dict = fetch_currency_data(currency_pairs, period, interval)

    # Create price chart
    if data_dict:
        fig = make_subplots(
            rows=2, cols=1,
            subplot_titles=('Price Movement', 'Volatility'),
            vertical_spacing=0.1,
            row_heights=[0.7, 0.3]
        )

        colors = px.colors.qualitative.Plotly

        for idx, (name, df) in enumerate(data_dict.items()):
            color = colors[idx % len(colors)]

            # Price trace
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df['Close'],
                    name=name,
                    line=dict(color=color, width=2),
                    hovertemplate=f'{name}<br>Time: %{{x}}<br>Price: %{{y:.5f}}<extra></extra>'
                ),
                row=1, col=1
            )

            # Volatility trace
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df['volatility'],
                    name=f'{name} Volatility',
                    line=dict(color=color, width=1, dash='dot'),
                    showlegend=False,
                    hovertemplate=f'{name} Volatility<br>Time: %{{x}}<br>Vol: %{{y:.2f}}%<extra></extra>'
                ),
                row=2, col=1
            )

        fig.update_layout(
            height=600,
            hovermode='x unified',
            xaxis_title="Time",
            yaxis_title="Price",
            yaxis2_title="Volatility (%)",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )

        st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("No data available. Please check your currency pair selections.")

with col2:
    st.subheader("📊 Volatility Metrics")

    if data_dict:
        # Display current metrics
        metrics_data = []

        for name, df in data_dict.items():
            if not df.empty:
                latest = df.iloc[-1]
                prev = df.iloc[-2] if len(df) > 1 else latest

                price_change = ((latest['Close'] - prev['Close']) / prev['Close'] * 100)
                current_vol = latest['volatility'] if pd.notna(latest['volatility']) else 0
                atr = latest['atr'] if pd.notna(latest['atr']) else 0

                metrics_data.append({
                    'Currency': name,
                    'Price': f"{latest['Close']:.5f}",
                    'Change': f"{price_change:+.2f}%",
                    'Volatility': f"{current_vol:.2f}%",
                    'ATR': f"{atr:.5f}",
                    'Status': '🟢' if abs(price_change) < 0.5 else '🟡' if abs(price_change) < 1 else '🔴'
                })

        # Display metrics as cards
        cols = st.columns(2)
        for idx, metric in enumerate(metrics_data):
            with cols[idx % 2]:
                with st.container():
                    st.markdown(f"""
                    <div class="metric-card">
                        <h4>{metric['Currency']} {metric['Status']}</h4>
                        <h3>{metric['Price']}</h3>
                        <p><strong>Change:</strong> <span style="color: {'green' if float(metric['Change'].replace('%', '').replace('+', '')) >= 0 else 'red'}">{metric['Change']}</span></p>
                        <p><strong>Volatility:</strong> {metric['Volatility']}</p>
                        <p><strong>ATR:</strong> {metric['ATR']}</p>
                    </div>
                    """, unsafe_allow_html=True)
                    st.write("")

# Additional metrics section
st.subheader("📊 Detailed Analysis")

if data_dict:
    # Create columns for additional charts
    col3, col4, col5 = st.columns(3)

    with col3:
        # Volatility comparison
        vol_data = []
        for name, df in data_dict.items():
            if not df.empty and 'volatility' in df.columns:
                current_vol = df['volatility'].iloc[-1]
                if pd.notna(current_vol):
                    vol_data.append({
                        'Currency': name,
                        'Volatility': current_vol
                    })

        if vol_data:
            vol_df = pd.DataFrame(vol_data)
            fig = px.bar(
                vol_df,
                x='Currency',
                y='Volatility',
                title='Current Volatility by Currency',
                color='Volatility',
                color_continuous_scale='RdYlGn_r'
            )
            st.plotly_chart(fig, use_container_width=True)

    with col4:
        # Correlation heatmap
        if len(data_dict) > 1:
            # Create returns correlation matrix
            returns_data = {}
            for name, df in data_dict.items():
                if 'returns' in df.columns and len(df) > 10:
                    returns_data[name] = df['returns'].dropna()

            if returns_data:
                returns_df = pd.DataFrame(returns_data)
                corr_matrix = returns_df.corr()

                fig = px.imshow(
                    corr_matrix,
                    title='Returns Correlation Matrix',
                    color_continuous_scale='RdBu',
                    zmin=-1, zmax=1
                )
                st.plotly_chart(fig, use_container_width=True)

    with col5:
        # Recent changes
        st.markdown("### Recent Price Changes")
        changes_data = []
        for name, df in data_dict.items():
            if len(df) >= 3:
                current = df['Close'].iloc[-1]
                hour_ago = df['Close'].iloc[-12] if len(df) >= 12 else df['Close'].iloc[0]
                day_ago = df['Close'].iloc[-24] if len(df) >= 24 else df['Close'].iloc[0]

                changes_data.append({
                    'Currency': name,
                    '1h': f"{((current - hour_ago) / hour_ago * 100):+.2f}%",
                    '24h': f"{((current - day_ago) / day_ago * 100):+.2f}%",
                })

        if changes_data:
            changes_df = pd.DataFrame(changes_data)
            st.dataframe(
                changes_df.set_index('Currency'),
                use_container_width=True
            )

# Historical volatility analysis
st.subheader("📈 Historical Volatility Analysis")

if data_dict:
    # Calculate and display volatility statistics
    stats_data = []

    for name, df in data_dict.items():
        if 'volatility' in df.columns and len(df) > 10:
            vol_series = df['volatility'].dropna()
            if len(vol_series) > 0:
                stats_data.append({
                    'Currency': name,
                    'Current': f"{vol_series.iloc[-1]:.2f}%",
                    'Avg': f"{vol_series.mean():.2f}%",
                    'Max': f"{vol_series.max():.2f}%",
                    'Min': f"{vol_series.min():.2f}%",
                    'Std': f"{vol_series.std():.2f}%"
                })

    if stats_data:
        stats_df = pd.DataFrame(stats_data)
        st.dataframe(
            stats_df.set_index('Currency'),
            use_container_width=True
        )

# Last update time
st.markdown(f"""
<div style="text-align: center; color: #666; margin-top: 2rem;">
    Last updated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
</div>
""", unsafe_allow_html=True)

# Auto-refresh logic
if auto_refresh:
    time.sleep(update_freq)
    st.rerun()

# Footer
st.markdown("---")
st.caption("💡 Dashboard refreshes automatically. Use sidebar controls to adjust settings.")

# Add to dashboard.py for alert functionality

def check_volatility_alerts(data_dict, threshold=2.0):
    """Check if volatility exceeds threshold"""
    alerts = []
    for name, df in data_dict.items():
        if not df.empty and 'volatility' in df.columns:
            current_vol = df['volatility'].iloc[-1]
            if pd.notna(current_vol) and current_vol > threshold:
                alerts.append({
                    'currency': name,
                    'volatility': current_vol,
                    'threshold': threshold,
                    'time': df.index[-1]
                })
    return alerts

# In main app:
alerts = check_volatility_alerts(data_dict, threshold=1.5)
if alerts:
    with st.expander("🚨 High Volatility Alerts", expanded=True):
        for alert in alerts:
            st.error(f"{alert['currency']}: Volatility {alert['volatility']:.2f}% > {alert['threshold']}% threshold")