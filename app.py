import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta

try:
    from pyngrok import ngrok
except ImportError:
    ngrok = None

# Page Configuration
st.set_page_config(
    page_title="Tesla Stock (TSLA) Analytics Dashboard",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- THEME MANAGEMENT ---
if 'theme' not in st.session_state:
    st.session_state.theme = 'Pro Fintech'

def get_theme_colors(theme_name):
    if theme_name == 'Matrix Mode':
        return {
            'bg': '#000000', 'text': '#00FF41', 'card': '#0D0208', 'border': '#003B00',
            'primary': '#00FF41', 'secondary': '#008F11', 'grid': '#003B00',
            'chart_up': '#00FF41', 'chart_down': '#003B00', 'chart_line': '#00FF41'
        }
    elif theme_name == 'Light Mode':
        return {
            'bg': '#FFFFFF', 'text': '#000000', 'card': '#F0F2F6', 'border': '#E0E0E0',
            'primary': '#2962FF', 'secondary': '#FFD600', 'grid': '#E0E0E0',
            'chart_up': '#2962FF', 'chart_down': '#FF3333', 'chart_line': '#2962FF'
        }
    else:  # Pro Fintech (Default)
        return {
            'bg': '#0d1117', 'text': '#c9d1d9', 'card': '#161b22', 'border': '#30363d',
            'primary': '#58a6ff', 'secondary': '#8b949e', 'grid': '#30363d',
            'chart_up': '#3fb950', 'chart_down': '#f85149', 'chart_line': '#58a6ff'
        }

current_theme = getattr(st.session_state, 'theme', 'Pro Fintech')
colors = get_theme_colors(current_theme)

# Inject Custom CSS based on Theme
st.markdown(f"""
<style>
    /* Global Styles */
    .stApp {{
        background-color: {colors['bg']};
        color: {colors['text']};
    }}
    .main {{
        background-color: {colors['bg']};
        color: {colors['text']};
    }}
    
    /* Metrics */
    div[data-testid="stMetric"] {{
        background: {colors['card']};
        border: 1px solid {colors['border']};
        border-radius: 6px;
        padding: 15px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }}
    div[data-testid="stMetricValue"] {{
        color: {colors['primary']};
        font-family: 'Roboto Mono', monospace;
    }}
    div[data-testid="stMetricLabel"] {{
        color: {colors['secondary']};
        font-size: 0.9em;
    }}

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {{
        gap: 8px;
        background-color: transparent;
    }}
    .stTabs [data-baseweb="tab"] {{
        background-color: {colors['card']};
        border: 1px solid {colors['border']};
        border-bottom: none;
        border-radius: 6px 6px 0 0;
        padding: 8px 16px;
        color: {colors['secondary']};
    }}
    .stTabs [data-baseweb="tab"][aria-selected="true"] {{
        background-color: {colors['bg']};
        color: {colors['primary']};
        border-bottom: 2px solid {colors['primary']};
    }}

    /* Sidebar */
    [data-testid="stSidebar"] {{
        background-color: {colors['bg']};
        border-right: 1px solid {colors['border']};
    }}
    
    /* Input Fields */
    .stTextInput input {{
        background-color: {colors['card']};
        color: {colors['text']};
        border: 1px solid {colors['border']};
    }}
</style>
""", unsafe_allow_html=True)

# Helper Function: Load Data with Technical Indicators
@st.cache_data
def load_data():
    try:
        df = pd.read_csv("TSLA.csv")
        df['Date'] = pd.to_datetime(df['Date'])
        # Ensure numeric columns are correct
        for col in ['Open', 'High', 'Low', 'Close', 'Adj Close', 'Volume']:
            df[col] = pd.to_numeric(df[col], errors='coerce')
        df = df.dropna()
        df = df.sort_values(by='Date')
        
        # Technical Indicators
        df['SMA_20'] = df['Close'].rolling(window=20).mean()
        df['SMA_50'] = df['Close'].rolling(window=50).mean()
        df['SMA_200'] = df['Close'].rolling(window=200).mean()
        
        # Volatility (20-day rolling standard deviation)
        df['Volatility'] = df['Close'].rolling(window=20).std()
        
        # Daily Return
        df['Daily_Return'] = df['Close'].pct_change() * 100
        
        # High-Low Range
        df['HL_Range'] = df['High'] - df['Low']
        
        # RSI (14-day)
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))
        
        return df
    except Exception as e:
        st.error(f"Critical Error Loading File: {e}")
        return None

# Initialize Data
df = load_data()

if df is not None:
    # --- SIDEBAR ---
    st.sidebar.image("https://upload.wikimedia.org/wikipedia/commons/e/e8/Tesla_logo.png", width=150)
    st.sidebar.title("Market Analytics")
    # --- VISUAL PREFERENCES ---
    st.sidebar.subheader("🎨 Theme Settings")
    selected_theme = st.sidebar.selectbox(
        "Interface Theme",
        ["Pro Fintech", "Matrix Mode", "Light Mode"],
        index=["Pro Fintech", "Matrix Mode", "Light Mode"].index(st.session_state.theme),
        key='theme_selector'
    )
    
    if selected_theme != st.session_state.theme:
        st.session_state.theme = selected_theme
        st.rerun()

    st.sidebar.markdown("---")
    
    # Private Host Link (Ngrok) - Enhanced
    st.sidebar.subheader("🔒 Private Host Link")
    if 'ngrok_url' not in st.session_state:
        st.session_state.ngrok_url = None
    if 'ngrok_active' not in st.session_state:
        st.session_state.ngrok_active = False

    col_token, col_btn = st.sidebar.columns([2, 1])
    
    with col_token:
        ngrok_token = st.text_input("Ngrok Auth Token", type="password", 
                                    help="Get free token at ngrok.com - allows persistent URLs", 
                                    key='token_input', label_visibility='collapsed')
    
    with col_btn:
        if st.button("🚀 Start", width='stretch', key='start_ngrok'):
            st.session_state.ngrok_active = True
    
    if st.session_state.ngrok_active:
        if ngrok:
            with st.sidebar.status("Generating public URL...", expanded=True):
                try:
                    if ngrok_token:
                        ngrok.set_auth_token(ngrok_token)
                    
                    # Kill existing tunnels
                    try:
                        tunnels = ngrok.get_tunnels()
                        for tunnel in tunnels:
                            ngrok.disconnect(tunnel)
                    except:
                        pass
                    
                    # Start new tunnel
                    public_url = ngrok.connect(8501, "http").public_url
                    st.session_state.ngrok_url = public_url
                    st.session_state.ngrok_active = False
                    st.sidebar.success(f"✅ Live at: {public_url}")
                except Exception as e:
                    st.sidebar.error(f"❌ Error: {str(e)}")
                    st.session_state.ngrok_active = False
        else:
            st.sidebar.error("`pyngrok` not installed. Run: `pip install pyngrok`")
            st.session_state.ngrok_active = False

    if st.session_state.ngrok_url:
        st.sidebar.markdown("### 📡 Public Dashboard URL")
        st.sidebar.code(st.session_state.ngrok_url, language="text")
        
        # Copy button and stop button
        col_copy, col_stop = st.sidebar.columns(2)
        
        with col_copy:
            if st.button("📋 Copy", width='stretch', key='copy_url'):
                st.write(st.session_state.ngrok_url)  # For copy functionality
                st.sidebar.success("URL copied!")
        
        with col_stop:
            if st.button("🛑 Stop", width='stretch', key='stop_ngrok'):
                if ngrok:
                    try:
                        ngrok.disconnect(st.session_state.ngrok_url)
                    except:
                        pass
                st.session_state.ngrok_url = None
                st.sidebar.warning("✋ Server stopped")

    st.sidebar.markdown("---")

    # Date Filter with pre-selected ranges
    min_date = df['Date'].min().to_pydatetime()
    max_date = df['Date'].max().to_pydatetime()
    
    # Default to last 2 years for performance
    default_start = max(min_date, max_date - timedelta(days=730))
    
    st.sidebar.subheader("Select Date Range")
    date_range = st.sidebar.date_input(
        "Observation Period",
        value=(default_start.date(), max_date.date()),
        min_value=min_date.date(),
        max_value=max_date.date(),
        key='date_picker'
    )

    # Robust handling for single date or range
    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_date, end_date = date_range
    else:
        start_date = end_date = date_range[0] if isinstance(date_range, (list, tuple)) else date_range

    # Filtered Data
    mask = (df['Date'].dt.date >= start_date) & (df['Date'].dt.date <= end_date)
    filtered_df = df.loc[mask].copy()

    # --- MAIN CONTENT ---
    st.title("⚡ Tesla (TSLA) Market Intelligence")
    st.caption(f"Analyzing {len(filtered_df)} trading days from {start_date} to {end_date}")
    
    if not filtered_df.empty:
        st.markdown("---")

        # Metrics Section - Enhanced
        st.markdown("### 📈 Key Performance Indicators")
        
        col1, col2, col3, col4, col5, col6 = st.columns(6)
        
        latest_close = filtered_df['Close'].iloc[-1]
        
        # Calculate Delta correctly even with 1 row
        if len(filtered_df) > 1:
            prev_close = filtered_df['Close'].iloc[-2]
            pct_change = ((latest_close - prev_close) / prev_close) * 100
        else:
            pct_change = 0.0

        col1.metric("Latest Close", f"${latest_close:.2f}", f"{pct_change:+.2f}%")
        col2.metric("Period High", f"${filtered_df['High'].max():.2f}")
        col3.metric("Period Low", f"${filtered_df['Low'].min():.2f}")
        col4.metric("Avg Volume", f"{(filtered_df['Volume'].mean()/1e6):.2f}M", 
                    f"{(filtered_df['Volume'].iloc[-1]/1e6):.2f}M (last day)")
        col5.metric("Volatility (20d)", f"{filtered_df['Volatility'].iloc[-1]:.2f}%")
        col6.metric("RSI (14)", f"{filtered_df['RSI'].iloc[-1]:.2f}", 
                    "Overbought" if filtered_df['RSI'].iloc[-1] > 70 else ("Oversold" if filtered_df['RSI'].iloc[-1] < 30 else "Neutral"))

        st.markdown("---")

        st.markdown("---")

        # Charts Section - Extended Tabs
        tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["📊 Price Trend", "🕯️ OHLC View", "📉 Volume", "⚡ Volatility", "🔴 RSI", "🔍 Data"])

        with tab1:
            # Closing Price & SMAs
            fig = go.Figure()
            
            # Area Chart for Close
            fig.add_trace(go.Scatter(
                x=filtered_df['Date'], y=filtered_df['Close'],
                name='Close Price',
                line=dict(color=colors['chart_line'], width=2.5),
                fill='tozeroy',
                fillcolor=f"rgba({int(colors['chart_line'][1:3], 16)}, {int(colors['chart_line'][3:5], 16)}, {int(colors['chart_line'][5:7], 16)}, 0.1)"
            ))
            
            # Moving Averages
            fig.add_trace(go.Scatter(x=filtered_df['Date'], y=filtered_df['SMA_20'], name='SMA-20', 
                                    line=dict(color=colors['secondary'], width=1.5)))
            fig.add_trace(go.Scatter(x=filtered_df['Date'], y=filtered_df['SMA_50'], name='SMA-50', 
                                    line=dict(color=colors['primary'], width=1.5, dash='dash')))
            fig.add_trace(go.Scatter(x=filtered_df['Date'], y=filtered_df['SMA_200'], name='SMA-200', 
                                    line=dict(color='#ff7f0e', width=1.5, dash='dot')))
            
            fig.update_layout(
                title=dict(text="Price Momentum with Moving Averages", font=dict(color=colors['text'], size=16)),
                template="plotly_dark" if current_theme != 'Light Mode' else "plotly_white",
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                hovermode="x unified",
                xaxis=dict(showgrid=False, zeroline=False, color=colors['secondary']),
                yaxis=dict(showgrid=True, gridcolor=colors['grid'], zeroline=False, color=colors['secondary'], title="Price ($)"),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(color=colors['text'])),
                height=500,
                margin=dict(l=50, r=20, t=80, b=20)
            )
            st.plotly_chart(fig, width='stretch')

        with tab2:
            # Professional Candlestick Chart
            fig_candle = go.Figure()

            fig_candle.add_trace(go.Candlestick(
                x=filtered_df['Date'],
                open=filtered_df['Open'],
                high=filtered_df['High'],
                low=filtered_df['Low'],
                close=filtered_df['Close'],
                name='TSLA',
                increasing_line_color=colors['chart_up'], 
                decreasing_line_color=colors['chart_down']
            ))
            
            fig_candle.update_layout(
                title=dict(text="OHLC Candlestick Chart", font=dict(color=colors['text'], size=16)),
                template="plotly_dark" if current_theme != 'Light Mode' else "plotly_white",
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                xaxis_rangeslider_visible=True,
                yaxis_title="Price ($)",
                yaxis=dict(gridcolor=colors['grid'], color=colors['secondary']),
                xaxis=dict(gridcolor=colors['grid'], color=colors['secondary']),
                height=550,
                margin=dict(l=50, r=20, t=80, b=20)
            )
            st.plotly_chart(fig_candle, width='stretch')

        with tab3:
            # Volume Analysis
            colors_volume = [colors['chart_up'] if filtered_df['Close'].iloc[i] >= filtered_df['Open'].iloc[i] 
                            else colors['chart_down'] for i in range(len(filtered_df))]
            
            fig_vol = go.Figure()
            fig_vol.add_trace(go.Bar(
                x=filtered_df['Date'],
                y=filtered_df['Volume'],
                name='Volume',
                marker=dict(color=colors_volume, line=dict(width=0)),
                opacity=0.7
            ))
            
            # Add Volume SMA
            vol_sma = filtered_df['Volume'].rolling(window=20).mean()
            fig_vol.add_trace(go.Scatter(
                x=filtered_df['Date'],
                y=vol_sma,
                name='Volume SMA-20',
                line=dict(color=colors['primary'], width=2),
                yaxis='y2'
            ))
            
            fig_vol.update_layout(
                title=dict(text="Trading Volume Analysis", font=dict(color=colors['text'], size=16)),
                template="plotly_dark" if current_theme != 'Light Mode' else "plotly_white",
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                yaxis_title="Volume",
                yaxis2=dict(title="SMA Volume", overlaying='y', side='right'),
                xaxis=dict(showgrid=False, color=colors['secondary']),
                yaxis=dict(gridcolor=colors['grid'], color=colors['secondary']),
                hovermode='x unified',
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(color=colors['text'])),
                height=400,
                margin=dict(l=50, r=50, t=80, b=20)
            )
            st.plotly_chart(fig_vol, width='stretch')

        with tab4:
            # Volatility Analysis
            fig_vol_chart = go.Figure()
            
            fig_vol_chart.add_trace(go.Scatter(
                x=filtered_df['Date'],
                y=filtered_df['Volatility'],
                name='20-Day Volatility',
                line=dict(color=colors['secondary'], width=2),
                fill='tozeroy',
                fillcolor=f"rgba({int(colors['secondary'][1:3], 16)}, {int(colors['secondary'][3:5], 16)}, {int(colors['secondary'][5:7], 16)}, 0.2)"
            ))
            
            fig_vol_chart.update_layout(
                title=dict(text="Price Volatility Trend", font=dict(color=colors['text'], size=16)),
                template="plotly_dark" if current_theme != 'Light Mode' else "plotly_white",
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                yaxis_title="Volatility (%)",
                xaxis=dict(showgrid=False, color=colors['secondary']),
                yaxis=dict(gridcolor=colors['grid'], color=colors['secondary']),
                hovermode='x',
                height=400,
                margin=dict(l=50, r=20, t=80, b=20)
            )
            st.plotly_chart(fig_vol_chart, width='stretch')
            
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Current Volatility", f"{filtered_df['Volatility'].iloc[-1]:.2f}%")
            with col2:
                st.metric("Avg Volatility (Period)", f"{filtered_df['Volatility'].mean():.2f}%")

        with tab5:
            # RSI Analysis
            fig_rsi = go.Figure()
            
            fig_rsi.add_trace(go.Scatter(
                x=filtered_df['Date'],
                y=filtered_df['RSI'],
                name='RSI (14)',
                line=dict(color=colors['chart_line'], width=2.5)
            ))
            
            # Add reference lines
            fig_rsi.add_hline(y=70, line_dash="dash", line_color="red", annotation_text="Overbought (70)")
            fig_rsi.add_hline(y=30, line_dash="dash", line_color="green", annotation_text="Oversold (30)")
            fig_rsi.add_hline(y=50, line_dash="dot", line_color=colors['secondary'], annotation_text="Neutral (50)")
            
            fig_rsi.update_layout(
                title=dict(text="Relative Strength Index (RSI)", font=dict(color=colors['text'], size=16)),
                template="plotly_dark" if current_theme != 'Light Mode' else "plotly_white",
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                yaxis_title="RSI",
                xaxis=dict(showgrid=False, color=colors['secondary']),
                yaxis=dict(gridcolor=colors['grid'], color=colors['secondary'], range=[0, 100]),
                hovermode='x',
                height=400,
                margin=dict(l=50, r=20, t=80, b=20)
            )
            st.plotly_chart(fig_rsi, width='stretch')

        with tab6:
            # Enhanced Data Explorer with Statistics
            st.subheader("📊 Historical Data with Statistics")
            
            # Summary Statistics
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Trading Days", len(filtered_df))
            with col2:
                st.metric("Avg Daily Return", f"{filtered_df['Daily_Return'].mean():.3f}%")
            with col3:
                st.metric("Max Daily Change", f"{filtered_df['Daily_Return'].max():.2f}%")
            
            st.markdown("---")
            
            # Data Table
            st.dataframe(
                filtered_df.sort_values(by='Date', ascending=False)[['Date', 'Open', 'High', 'Low', 'Close', 'Volume', 'Daily_Return', 'RSI']],
                width='stretch',
                column_config={
                    "Date": st.column_config.DateColumn("Trading Date"),
                    "Volume": st.column_config.NumberColumn("Volume", format="%d"),
                    "Close": st.column_config.NumberColumn("Close ($)", format="$%.2f"),
                    "Open": st.column_config.NumberColumn("Open ($)", format="$%.2f"),
                    "High": st.column_config.NumberColumn("High ($)", format="$%.2f"),
                    "Low": st.column_config.NumberColumn("Low ($)", format="$%.2f"),
                    "Daily_Return": st.column_config.NumberColumn("Daily Return (%)", format="%.3f%%"),
                    "RSI": st.column_config.NumberColumn("RSI", format="%.2f")
                },
                height=400
            )

    else:
        st.warning("No data found for the selected date range. Please adjust your filters in the sidebar.")

else:
    st.error("Application halted. TSLA.csv missing or corrupted.")

st.sidebar.markdown("---")

# Footer
st.sidebar.markdown("""
### 📊 Dashboard Features
- **6 Professional Charts**: Price trends, OHLC, Volume, Volatility, RSI
- **Technical Indicators**: SMA-20, SMA-50, SMA-200, RSI, Volatility
- **Real-time Analytics**: Live metrics and performance indicators
- **Public URL Sharing**: Share dashboard via ngrok integration

### 💡 Pro Tips
- Use date filters for focused analysis
- Track RSI for overbought/oversold signals
- Switch themes for preference
- Share your public URL with team members
""")

st.sidebar.divider()
st.sidebar.caption("© 2026 TSLA Professional Analytics Dashboard | Powered by Streamlit + Plotly")


this is my private host code http://localhost:8501/
if you run this command gto file cmd and type( streamlit run app.py)

