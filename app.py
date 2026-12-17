"""
AlphaQuant Intelligence Terminal | Minimalist Light-Mode Quantitative Dashboard
Configured for dynamic multi-currency asset tracking:
- India Equities (e.g. HDFCBANK, HCLTECH, TITAN) -> Native INR (₹)
- Forex Exchange Pairs (e.g. CAD to INR) -> Native INR (₹ per 1 CAD)
- Canada Equities (e.g. Shopify) -> Native CAD ($)
- US Equities (e.g. Berkshire Hathaway, AAPL, United Healthcare) -> CAD Hedged ($)
- User-Added Custom Equities -> Dynamic Currency & Hedging configuration
"""

import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import urllib.parse
from datetime import datetime

from quant_engine import (
    DEFAULT_STOCKS,
    load_user_watchlist,
    save_user_watchlist,
    reset_user_watchlist,
    fetch_stock_data,
    get_all_overview_tiles,
    analyze_quant_signals,
    create_stock_config
)
from charts import create_financial_dashboard_figure
from agent_summary import render_vertex_agent_markdown


# =============================================================================
# STREAMLIT PAGE CONFIGURATION
# =============================================================================
st.set_page_config(
    page_title="AlphaQuant | Market Overview & Quantitative Intelligence",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed"
)


# =============================================================================
# INITIALIZE SESSION STATE FOR DYNAMIC ASSET PORTFOLIO & PERSISTENCE
# =============================================================================
# Handle inspect query param from tile card clicks (e.g. ?inspect=TITAN)
if "inspect" in st.query_params:
    target_inspect = st.query_params.get("inspect")
    if target_inspect and target_inspect in load_user_watchlist():
        st.session_state.selected_asset = target_inspect
        st.session_state.scroll_to_analysis = True
    del st.query_params["inspect"]

if "portfolio_stocks" not in st.session_state:
    st.session_state.portfolio_stocks = load_user_watchlist()

if "selected_asset" not in st.session_state:
    st.session_state.selected_asset = "HDFCBANK"

if "scroll_to_analysis" not in st.session_state:
    st.session_state.scroll_to_analysis = False


# Validate that selected_asset exists in current portfolio
if st.session_state.selected_asset not in st.session_state.portfolio_stocks:
    available = list(st.session_state.portfolio_stocks.keys())
    st.session_state.selected_asset = available[0] if available else None


# =============================================================================
# HIGH-END MINIMALIST LIGHT MODE CSS (WHITE BACKGROUND & THIN TYPOGRAPHY)
# =============================================================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@200;300;400;500;600&display=swap');

html, body, [class*="css"], .stApp {
    background-color: #FFFFFF !important;
    color: #0F172A !important;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
    -webkit-font-smoothing: antialiased;
}

.block-container {
    padding-top: 1.5rem !important;
    padding-bottom: 3.5rem !important;
    max-width: 1420px;
}

h1, h2, h3, h4 {
    font-family: 'Inter', -apple-system, sans-serif !important;
    font-weight: 300 !important;
    letter-spacing: -0.025em !important;
    color: #0F172A !important;
}

p, span, label {
    font-weight: 300 !important;
}

::-webkit-scrollbar {
    width: 6px;
    height: 6px;
}
::-webkit-scrollbar-track {
    background: #FFFFFF;
}
::-webkit-scrollbar-thumb {
    background: #E2E8F0;
    border-radius: 4px;
}
::-webkit-scrollbar-thumb:hover {
    background: #CBD5E1;
}

.header-container {
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    border-bottom: 1px solid #F1F5F9;
    padding-bottom: 1rem;
    margin-bottom: 1.2rem;
}

.brand-title {
    font-size: 1.7rem;
    font-weight: 300;
    letter-spacing: -0.03em;
    color: #0F172A;
    line-height: 1.2;
}

.brand-title strong {
    font-weight: 500;
    color: #0F172A;
}

.brand-subtitle {
    font-size: 0.82rem;
    font-weight: 300;
    color: #64748B;
    margin-top: 0.2rem;
}

.header-badge {
    font-size: 0.72rem;
    font-weight: 400;
    padding: 4px 10px;
    border-radius: 20px;
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    color: #64748B;
    letter-spacing: 0.02em;
}

/* Action Controls Bar */
.action-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 1.2rem;
    padding: 0.5rem 0;
}

.action-bar-title {
    font-size: 1.05rem;
    font-weight: 400;
    color: #334155;
    letter-spacing: -0.01em;
}

/* Tile Link Wrapper */
a.tile-link {
    text-decoration: none !important;
    color: inherit !important;
    display: block !important;
}

a.tile-link:hover,
a.tile-link:focus,
a.tile-link:active,
a.tile-link:visited {
    text-decoration: none !important;
    color: inherit !important;
}

/* Interactive Stock Tiles */
.stock-tile {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 16px 18px;
    margin-bottom: 8px;
    box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.03);
    transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
    cursor: pointer;
    user-select: none;
}

.stock-tile:hover {
    border-color: #2563EB;
    box-shadow: 0 6px 18px -2px rgba(37, 99, 235, 0.08);
    transform: translateY(-2px);
}

.stock-tile.active-tile {
    border-color: #2563EB !important;
    background: #F8FAFC !important;
    box-shadow: 0 0 0 1px #2563EB, 0 4px 12px rgba(37, 99, 235, 0.08) !important;
}

.tile-top {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 8px;
}

.tile-ticker {
    font-size: 1.02rem;
    font-weight: 500;
    color: #0F172A;
    letter-spacing: -0.01em;
}

.tile-name {
    font-size: 0.74rem;
    font-weight: 300;
    color: #64748B;
    margin-top: 1px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    max-width: 140px;
}

.currency-pill {
    font-size: 0.66rem;
    font-weight: 400;
    padding: 2px 7px;
    border-radius: 6px;
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    color: #475569;
    white-space: nowrap;
}

.tile-price {
    font-size: 1.75rem;
    font-weight: 300;
    letter-spacing: -0.025em;
    color: #0F172A;
    margin: 4px 0 8px 0;
    font-variant-numeric: tabular-nums;
}

.tile-price-currency {
    font-size: 0.8rem;
    font-weight: 300;
    color: #64748B;
    margin-left: 3px;
}

.change-badge-up {
    display: inline-flex;
    align-items: center;
    gap: 3px;
    font-size: 0.75rem;
    font-weight: 400;
    color: #059669;
    background: #ECFDF5;
    border: 1px solid #A7F3D0;
    padding: 2px 8px;
    border-radius: 6px;
}

.change-badge-down {
    display: inline-flex;
    align-items: center;
    gap: 3px;
    font-size: 0.75rem;
    font-weight: 400;
    color: #E11D48;
    background: #FFF1F2;
    border: 1px solid #FECDD3;
    padding: 2px 8px;
    border-radius: 6px;
}

.range-bar-container {
    margin-top: 12px;
    padding-top: 8px;
    border-top: 1px solid #F1F5F9;
}

.range-labels {
    display: flex;
    justify-content: space-between;
    font-size: 0.68rem;
    font-weight: 300;
    color: #94A3B8;
    margin-bottom: 4px;
}

.range-track {
    height: 3px;
    background: #F1F5F9;
    border-radius: 2px;
    position: relative;
    overflow: hidden;
}

.range-fill {
    height: 100%;
    background: #CBD5E1;
    border-radius: 2px;
}

/* Tile Action Buttons */
.tile-btn-row {
    margin-bottom: 18px;
}

.section-header {
    margin-top: 2.2rem;
    margin-bottom: 1.2rem;
    padding-bottom: 0.8rem;
    border-bottom: 1px solid #F1F5F9;
}

.section-title {
    font-size: 1.35rem;
    font-weight: 300;
    color: #0F172A;
    letter-spacing: -0.02em;
}

.section-subtitle {
    font-size: 0.82rem;
    font-weight: 300;
    color: #64748B;
    margin-top: 0.2rem;
}

.stat-pill {
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 12px 14px;
    text-align: left;
}

.stat-pill-label {
    font-size: 0.68rem;
    font-weight: 400;
    color: #64748B;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    margin-bottom: 2px;
}

.stat-pill-value {
    font-size: 1.12rem;
    font-weight: 400;
    color: #0F172A;
    letter-spacing: -0.01em;
}

section[data-testid="stSidebar"] {
    background-color: #F8FAFC !important;
    border-right: 1px solid #E2E8F0;
}

.stButton button {
    border-radius: 8px !important;
    font-weight: 400 !important;
    letter-spacing: 0.01em !important;
    transition: all 0.2s ease !important;
}
</style>
""", unsafe_allow_html=True)


# =============================================================================
# DATA FETCHING WITH CACHING
# =============================================================================
@st.cache_data(ttl=180, show_spinner=False)
def load_all_overview_tiles(stocks_dict, period="3mo"):
    """Fetches high-speed overview prices and daily changes for portfolio assets."""
    return get_all_overview_tiles(period=period, stocks_dict=stocks_dict)


@st.cache_data(ttl=180, show_spinner=False)
def load_single_asset_data(asset_key: str, period: str, stocks_dict):
    """Fetches full historical bars and computes indicators for deep charting."""
    return fetch_stock_data(asset_key, period=period, stocks_dict=stocks_dict)


# =============================================================================
# TOP HEADER BAR
# =============================================================================
now_str = datetime.now().strftime("%B %d, %Y • %H:%M:%S")

st.markdown(
    f'<div class="header-container">'
    f'<div>'
    f'<div class="brand-title"><strong>AlphaQuant</strong> Intelligence</div>'
    f'<div class="brand-subtitle">Live multi-currency monitoring across India, Canada, United States & Foreign Exchange</div>'
    f'</div>'
    f'<div><span class="header-badge">● Live Synced • {now_str}</span></div>'
    f'</div>',
    unsafe_allow_html=True
)


# =============================================================================
# ACTION CONTROLS: ADD STOCKS & MANAGE WATCHLIST
# =============================================================================
ctrl_col1, ctrl_col2, ctrl_col3 = st.columns([2.5, 0.8, 0.8])

with ctrl_col1:
    num_tracked = len(st.session_state.portfolio_stocks)
    st.markdown(
        f'<div class="action-bar-title">Market Overview ({num_tracked} Assets Tracked)</div>',
        unsafe_allow_html=True
    )

with ctrl_col2:
    with st.popover("➕ Add Stock", use_container_width=True):
        st.markdown("##### Add Stock / Asset to Watchlist")
        new_symbol = st.text_input(
            "Ticker Symbol",
            placeholder="e.g. MSFT, TCS.NS, NVDA, TSLA, INFY.NS",
            help="Enter any ticker recognized by Yahoo Finance. Use .NS for India NSE, .TO for Canada TSX."
        )
        new_regime = st.selectbox(
            "Currency / Hedging Regime",
            [
                "Auto-Detect (Recommended)",
                "Native INR (₹ - Indian Equities)",
                "CAD Hedged ($ - US Equities)",
                "Native CAD ($ - TSX)",
                "Native USD ($)"
            ]
        )
        new_name = st.text_input("Custom Display Name (Optional)", placeholder="e.g. Microsoft")
        
        if st.button("Add to Portfolio", type="primary", use_container_width=True):
            if not new_symbol.strip():
                st.error("Please enter a valid ticker symbol.")
            else:
                with st.spinner(f"Verifying {new_symbol.strip().upper()}..."):
                    success, msg, cfg = create_stock_config(new_symbol, new_regime, new_name)
                    if success:
                        st.session_state.portfolio_stocks[cfg["key"]] = cfg
                        save_user_watchlist(st.session_state.portfolio_stocks)
                        st.session_state.selected_asset = cfg["key"]
                        st.session_state.scroll_to_analysis = True
                        st.cache_data.clear()
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

with ctrl_col3:
    with st.popover("⚙️ Watchlist", use_container_width=True):
        st.markdown("##### Manage Watchlist")
        st.caption("Remove individual stocks or restore initial defaults.")
        
        for k, v in list(st.session_state.portfolio_stocks.items()):
            r_col1, r_col2 = st.columns([0.75, 0.25])
            with r_col1:
                st.write(f"{v.get('flag', '🌐')} **{k}** ({v.get('currency_symbol', '$')})")
            with r_col2:
                if st.button("✕", key=f"pop_del_{k}", help=f"Remove {k}"):
                    st.session_state.portfolio_stocks.pop(k, None)
                    save_user_watchlist(st.session_state.portfolio_stocks)
                    if st.session_state.selected_asset == k:
                        rem = list(st.session_state.portfolio_stocks.keys())
                        st.session_state.selected_asset = rem[0] if rem else None
                    st.cache_data.clear()
                    st.rerun()

        st.divider()
        if st.button("🔄 Reset to Default 8 Assets", use_container_width=True):
            st.session_state.portfolio_stocks = reset_user_watchlist()
            st.session_state.selected_asset = "HDFCBANK"
            st.cache_data.clear()
            st.rerun()


# =============================================================================
# 1. LANDING PAGE: ALL PRICES & CHANGES ARRANGED IN TILES ONLY
# (RSI and other indicators are strictly excluded here and pushed down below)
# =============================================================================
with st.spinner("Streaming live quotes..."):
    tiles = load_all_overview_tiles(st.session_state.portfolio_stocks, period="3mo")

# Render all tiles in 4 responsive columns across dynamic rows
for row_start in range(0, len(tiles), 4):
    row_tiles = tiles[row_start:row_start + 4]
    cols = st.columns(4)
    for col_idx, tile in enumerate(row_tiles):
        with cols[col_idx]:
            sym = tile["currency_symbol"]
            t_curr = tile["target_currency"]
            price_val = tile["curr_price"]
            chg_abs = tile["change_abs"]
            chg_pct = tile["change_pct"]
            p_hi = tile["period_high"]
            p_lo = tile["period_low"]
            is_active = (tile["key"] == st.session_state.selected_asset)

            # Price formatting
            if tile["is_forex"]:
                price_str = f"{sym}{price_val:.4f}"
                diff_str = f"{chg_abs:+.4f}"
            else:
                price_str = f"{sym}{price_val:,.2f}"
                diff_str = f"{chg_abs:+,.2f}"

            # Change badge styling
            if chg_abs >= 0:
                badge_html = f'<span class="change-badge-up">▲ {diff_str} (+{chg_pct:.2f}%)</span>'
            else:
                badge_html = f'<span class="change-badge-down">▼ {diff_str} ({chg_pct:.2f}%)</span>'

            # Range progress bar
            if p_hi > p_lo and p_lo > 0:
                pct_pos = max(0.0, min(100.0, ((price_val - p_lo) / (p_hi - p_lo)) * 100.0))
            else:
                pct_pos = 50.0

            active_class = " active-tile" if is_active else ""
            quoted_key = urllib.parse.quote(tile["key"])

            # Pure minified card HTML with data-asset-key attribute and native anchor link wrapper
            card_html = (
                f'<a href="?inspect={quoted_key}#deep-analysis-section" target="_self" class="tile-link">'
                f'<div class="stock-tile{active_class}" data-asset-key="{tile["key"]}">'
                f'<div class="tile-top">'
                f'<div><div class="tile-ticker">{tile["flag"]} {tile["short_name"]}</div>'
                f'<div class="tile-name">{tile["company"]}</div></div>'
                f'<div class="currency-pill">{tile["hedged_label"]}</div>'
                f'</div>'
                f'<div class="tile-price">{price_str}<span class="tile-price-currency">{t_curr}</span></div>'
                f'<div style="margin-bottom: 8px;">{badge_html}</div>'
                f'<div class="range-bar-container">'
                f'<div class="range-labels"><span>3M Low: {sym}{p_lo:,.2f}</span><span>3M High: {sym}{p_hi:,.2f}</span></div>'
                f'<div class="range-track"><div class="range-fill" style="width: {pct_pos:.1f}%;"></div></div>'
                f'</div>'
                f'</div>'
                f'</a>'
            )
            st.markdown(card_html, unsafe_allow_html=True)

            # Interactive Click & Remove Controls on the Tile
            btn_col1, btn_col2 = st.columns([0.80, 0.20])
            with btn_col1:
                btn_label = f"✓ Selected" if is_active else f"📊 Inspect {tile['short_name']} ↓"
                btn_type = "primary" if is_active else "secondary"
                if st.button(btn_label, key=f"sel_{tile['key']}", type=btn_type, use_container_width=True):
                    st.session_state.selected_asset = tile["key"]
                    st.session_state.scroll_to_analysis = True
                    st.rerun()

            with btn_col2:
                if st.button("✕", key=f"del_{tile['key']}", help=f"Remove {tile['short_name']} from watchlist", use_container_width=True):
                    st.session_state.portfolio_stocks.pop(tile["key"], None)
                    save_user_watchlist(st.session_state.portfolio_stocks)
                    if st.session_state.selected_asset == tile["key"]:
                        remaining = list(st.session_state.portfolio_stocks.keys())
                        st.session_state.selected_asset = remaining[0] if remaining else None
                    st.cache_data.clear()
                    st.rerun()

            st.markdown("<div class='tile-btn-row'></div>", unsafe_allow_html=True)


# =============================================================================
# JAVASCRIPT: MAKE TILES CLICKABLE ANYWHERE & SHIFT FOCUS DOWN
# =============================================================================
components.html(
    """
    <script>
    function attachTileListeners() {
        const doc = window.parent.document;
        const tiles = doc.querySelectorAll('.stock-tile');
        tiles.forEach(tile => {
            if (tile.dataset.hasListener) return;
            tile.dataset.hasListener = "true";
            tile.style.cursor = "pointer";
            
            tile.addEventListener('click', function(e) {
                // If clicked on remove or button, let default handler work
                if (e.target.closest('button')) return;
                
                // 1. Immediately smooth scroll down to deep analysis section
                const target = doc.getElementById('deep-analysis-section');
                if (target) {
                    target.scrollIntoView({ behavior: 'smooth', block: 'start' });
                }
                
                // 2. Trigger the inspect button in the same column
                const parent = tile.closest('[data-testid="column"], [data-testid="stColumn"]');
                if (parent) {
                    const buttons = parent.querySelectorAll('button');
                    for (let b of buttons) {
                        const txt = b.innerText || b.textContent || '';
                        if (txt.includes('Inspect') || txt.includes('Selected')) {
                            b.click();
                            break;
                        }
                    }
                }
            });
        });
    }

    // Attach listeners on load and on DOM mutations
    attachTileListeners();
    const observer = new MutationObserver(attachTileListeners);
    observer.observe(window.parent.document.body, { childList: true, subtree: true });
    </script>
    """,
    height=0,
    width=0
)


# Handle smooth scroll if triggered via python state
if st.session_state.get("scroll_to_analysis"):
    components.html(
        """
        <script>
        setTimeout(function() {
            var target = window.parent.document.getElementById('deep-analysis-section');
            if (target) {
                target.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
        }, 150);
        </script>
        """,
        height=0,
        width=0
    )
    st.session_state.scroll_to_analysis = False


# =============================================================================
# 2. PUSHED DOWN SECTION: DEEP TECHNICALS, RSI, MACD & AGENT DOSSIER
# =============================================================================
st.markdown('<div id="deep-analysis-section" style="scroll-margin-top: 20px;"></div>', unsafe_allow_html=True)

st.markdown(
    '<div class="section-header">'
    '<div class="section-title">Deep Technical Analysis & Charts</div>'
    '<div class="section-subtitle">Inspect Candlesticks, 12/26 Exponential Moving Averages, RSI (14), MACD Momentum, and AI Agentic Synthesis.</div>'
    '</div>',
    unsafe_allow_html=True
)

if not st.session_state.portfolio_stocks:
    st.warning("No assets currently in watchlist. Use '➕ Add Stock' above to add tickers.")
    st.stop()

# Asset and Timeframe Selectors
col_select, col_period, col_btn = st.columns([2.5, 1.2, 1.3])

stock_options = list(st.session_state.portfolio_stocks.keys())
if st.session_state.selected_asset not in stock_options:
    st.session_state.selected_asset = stock_options[0]

with col_select:
    selected_asset = st.selectbox(
        "Select Asset for Deep Technical Inspection:",
        stock_options,
        key="selected_asset",
        format_func=lambda x: f"{st.session_state.portfolio_stocks[x].get('flag', '🌐')} {st.session_state.portfolio_stocks[x].get('display_name', x)} [{st.session_state.portfolio_stocks[x].get('hedged_label', '')}]",
        label_visibility="collapsed"
    )

with col_period:
    selected_period = st.selectbox(
        "Lookback Period:",
        ["1mo", "3mo", "6mo", "1y"],
        index=1,
        label_visibility="collapsed"
    )

with col_btn:
    run_analysis = st.button("🚀 Run Agentic Analysis", use_container_width=True)

# Fetch detailed data for selected asset
try:
    df, meta = load_single_asset_data(
        st.session_state.selected_asset,
        period=selected_period,
        stocks_dict=st.session_state.portfolio_stocks
    )
    signals = analyze_quant_signals(df, st.session_state.selected_asset, meta)

    # Secondary Mini Telemetry Ribbon for the selected asset
    curr_sym = meta["currency_symbol"]
    target_curr = meta["target_currency"]
    
    st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
    m_col1, m_col2, m_col3, m_col4, m_col5, m_col6 = st.columns(6)
    
    with m_col1:
        st.markdown(
            f'<div class="stat-pill">'
            f'<div class="stat-pill-label">Selected Price</div>'
            f'<div class="stat-pill-value">{curr_sym}{signals["curr_price"]:,.2f} <span style="font-size: 0.72rem; color: #64748B;">{target_curr}</span></div>'
            f'</div>',
            unsafe_allow_html=True
        )
        
    with m_col2:
        st.markdown(
            f'<div class="stat-pill">'
            f'<div class="stat-pill-label">Fast EMA (12)</div>'
            f'<div class="stat-pill-value">{curr_sym}{signals["ema12"]:,.2f}</div>'
            f'</div>',
            unsafe_allow_html=True
        )
        
    with m_col3:
        st.markdown(
            f'<div class="stat-pill">'
            f'<div class="stat-pill-label">Slow EMA (26)</div>'
            f'<div class="stat-pill-value">{curr_sym}{signals["ema26"]:,.2f}</div>'
            f'</div>',
            unsafe_allow_html=True
        )
        
    with m_col4:
        st.markdown(
            f'<div class="stat-pill">'
            f'<div class="stat-pill-label">RSI (14-Period)</div>'
            f'<div class="stat-pill-value" style="color: {signals["rsi_badge_color"]};">{signals["rsi"]:.1f}</div>'
            f'</div>',
            unsafe_allow_html=True
        )
        
    with m_col5:
        st.markdown(
            f'<div class="stat-pill">'
            f'<div class="stat-pill-label">MACD Momentum</div>'
            f'<div class="stat-pill-value">{curr_sym}{signals["macd"]:+.2f}</div>'
            f'</div>',
            unsafe_allow_html=True
        )

    with m_col6:
        sharpe_val = signals["sharpe_ratio"]
        sharpe_lbl = signals["sharpe_label"]
        sharpe_col = signals["sharpe_badge_color"]
        st.markdown(
            f'<div class="stat-pill">'
            f'<div class="stat-pill-label">Sharpe Ratio (Ann.)</div>'
            f'<div class="stat-pill-value" style="color: {sharpe_col};">{sharpe_val:+.2f} <span style="font-size: 0.68rem; font-weight: 400; color: {sharpe_col};">({sharpe_lbl})</span></div>'
            f'</div>',
            unsafe_allow_html=True
        )

    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    # Render Unified 3-Panel Vertical Plotly Chart (Light Mode)
    fig = create_financial_dashboard_figure(df, st.session_state.selected_asset, meta)
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})

    # Render Vertex AI Agentic Analysis
    if run_analysis:
        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
        with st.spinner("Synthesizing quantitative telemetry with Vertex AI Agent..."):
            dossier_markdown = render_vertex_agent_markdown(signals, meta)
            st.markdown(
                f'<div style="background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; padding: 24px; margin-top: 15px; box-shadow: 0 2px 8px rgba(0,0,0,0.03);">'
                f'{dossier_markdown}'
                f'</div>',
                unsafe_allow_html=True
            )
    else:
        st.info("💡 Tap **'🚀 Run Agentic Analysis'** above to generate the full institutional research dossier and crossover telemetry for this asset.")

except Exception as e:
    st.error(f"Error analyzing {st.session_state.selected_asset}: {str(e)}")


# =============================================================================
# SIDEBAR (CLEAN, MINIMALIST INFO)
# =============================================================================
with st.sidebar:
    st.markdown(
        '<div style="padding: 10px 0 16px 0; border-bottom: 1px solid #E2E8F0; margin-bottom: 16px;">'
        '<div style="font-size: 1.15rem; font-weight: 500; color: #0F172A;">AlphaQuant</div>'
        '<div style="font-size: 0.75rem; font-weight: 300; color: #64748B;">Multi-Currency Portfolio Terminal</div>'
        '</div>',
        unsafe_allow_html=True
    )

    st.markdown("""
    **Portfolio Currency Framework:**
    - 🇮🇳 **India (NSE)**: Displayed in native **₹ INR**.
    - 💱 **Foreign Exchange**: e.g. `CAD to INR` (1 CAD in **₹ INR**).
    - 🇨🇦 **Canada (TSX)**: Displayed in native **$ CAD**.
    - 🇺🇸 **USA (NYSE/NASDAQ)**: Displayed in **$ CAD Hedged** via `USDCAD=X` or native USD.
    """)

    st.markdown("---")
    st.markdown("""
    **Quantitative Formulas Active:**
    - `EMA12` = 12-period Exponential MA
    - `EMA26` = 26-period Exponential MA
    - `MACD` = `EMA12` - `EMA26`
    - `Signal Line` = 9-period EMA of MACD
    - `Histogram` = `MACD` - `Signal Line`
    - `RSI` = 14-period Wilder Smoothed
    - `Sharpe Ratio` = (Ann. Return - 4.0% Rf) / Ann. Volatility
    """)

    if st.button("🔄 Clear Cache & Refresh Quotes"):
        st.cache_data.clear()
        st.rerun()
