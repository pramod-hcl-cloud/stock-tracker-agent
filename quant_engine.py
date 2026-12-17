"""
Quantitative Engine for Technical Analysis, Multi-Currency FX Hedging, and Signal Generation.
Configured for:
- India Equities (HDFCBANK, HCLTECH, TITAN) -> Displayed in Native INR (₹)
- Forex Exchange Pair (CAD to INR) -> Displayed in Native INR (₹ per 1 CAD)
- Canada Equities (Shopify) -> Displayed in Native CAD ($)
- US Equities (Berkshire Hathaway, AAPL, United Healthcare) -> Displayed in CAD Hedged ($)
"""

import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import yfinance as yf
import json
from pathlib import Path
from datetime import datetime

# =============================================================================
# ASSET SPECIFICATIONS & CURRENCY REGIMES
# =============================================================================
TRACKED_STOCKS = {
    "HDFCBANK": {
        "symbol": "HDFCBANK.NS",
        "display_name": "HDFCBANK (HDFC Bank - India)",
        "short_name": "HDFCBANK",
        "company": "HDFC Bank Ltd.",
        "base_currency": "INR",
        "target_currency": "INR",
        "currency_symbol": "₹",
        "exchange": "NSE (India)",
        "hedged_label": "Native INR",
        "is_cad_hedged": False,
        "is_forex": False,
        "flag": "🇮🇳"
    },
    "HCLTECH": {
        "symbol": "HCLTECH.NS",
        "display_name": "HCLTECH (HCL Technologies - India)",
        "short_name": "HCLTECH",
        "company": "HCL Technologies Ltd.",
        "base_currency": "INR",
        "target_currency": "INR",
        "currency_symbol": "₹",
        "exchange": "NSE (India)",
        "hedged_label": "Native INR",
        "is_cad_hedged": False,
        "is_forex": False,
        "flag": "🇮🇳"
    },
    "TITAN": {
        "symbol": "TITAN.NS",
        "display_name": "TITAN (Titan Company - India)",
        "short_name": "TITAN",
        "company": "Titan Company Ltd.",
        "base_currency": "INR",
        "target_currency": "INR",
        "currency_symbol": "₹",
        "exchange": "NSE (India)",
        "hedged_label": "Native INR",
        "is_cad_hedged": False,
        "is_forex": False,
        "flag": "🇮🇳"
    },
    "CAD to INR": {
        "symbol": "CADINR=X",
        "display_name": "CAD to INR (Exchange Rate)",
        "short_name": "CAD / INR",
        "company": "Canadian Dollar to Indian Rupee",
        "base_currency": "CAD",
        "target_currency": "INR",
        "currency_symbol": "₹",
        "exchange": "FOREX",
        "hedged_label": "1 CAD in INR",
        "is_cad_hedged": False,
        "is_forex": True,
        "flag": "💱"
    },
    "Shopify": {
        "symbol": "SHOP.TO",
        "display_name": "Shopify (SHOP - TSX)",
        "short_name": "Shopify",
        "company": "Shopify Inc.",
        "base_currency": "CAD",
        "target_currency": "CAD",
        "currency_symbol": "$",
        "exchange": "TSX (Canada)",
        "hedged_label": "Native CAD",
        "is_cad_hedged": False,
        "is_forex": False,
        "flag": "🇨🇦"
    },
    "Berkshire Hathaway": {
        "symbol": "BRK-B",
        "display_name": "Berkshire Hathaway (BRK-B)",
        "short_name": "Berkshire",
        "company": "Berkshire Hathaway Inc. (Class B)",
        "base_currency": "USD",
        "target_currency": "CAD",
        "currency_symbol": "$",
        "exchange": "NYSE (USA)",
        "hedged_label": "CAD Hedged",
        "is_cad_hedged": True,
        "is_forex": False,
        "flag": "🇺🇸"
    },
    "AAPL": {
        "symbol": "AAPL",
        "display_name": "AAPL (Apple Inc.)",
        "short_name": "Apple",
        "company": "Apple Inc.",
        "base_currency": "USD",
        "target_currency": "CAD",
        "currency_symbol": "$",
        "exchange": "NASDAQ (USA)",
        "hedged_label": "CAD Hedged",
        "is_cad_hedged": True,
        "is_forex": False,
        "flag": "🇺🇸"
    },
    "United Healthcare": {
        "symbol": "UNH",
        "display_name": "United Healthcare (UNH)",
        "short_name": "UnitedHealth",
        "company": "UnitedHealth Group Inc.",
        "base_currency": "USD",
        "target_currency": "CAD",
        "currency_symbol": "$",
        "exchange": "NYSE (USA)",
        "hedged_label": "CAD Hedged",
        "is_cad_hedged": True,
        "is_forex": False,
        "flag": "🇺🇸"
    }
}


def get_usdcad_fx_rate() -> float:
    """
    Retrieves the latest USD to CAD exchange rate (USDCAD=X) for CAD hedging US equities.
    """
    try:
        hist = yf.Ticker("USDCAD=X").history(period="5d")
        if not hist.empty:
            return float(hist['Close'].iloc[-1])
    except Exception:
        pass
    return 1.4150  # Institutional fallback


DEFAULT_STOCKS = dict(TRACKED_STOCKS)
WATCHLIST_STORAGE_PATH = Path(__file__).parent / "user_watchlist.json"


def load_user_watchlist() -> dict:
    """
    Loads saved portfolio watchlist from persistent JSON storage.
    Falls back to DEFAULT_STOCKS if file does not exist or is invalid.
    """
    if WATCHLIST_STORAGE_PATH.exists():
        try:
            with open(WATCHLIST_STORAGE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict) and len(data) > 0:
                    return data
        except Exception as e:
            print(f"Warning: Failed to load user_watchlist.json: {e}")
    # Initialize persistent storage with defaults if not present
    save_user_watchlist(DEFAULT_STOCKS)
    return dict(DEFAULT_STOCKS)


def save_user_watchlist(stocks_dict: dict) -> bool:
    """
    Saves the portfolio watchlist to persistent JSON storage.
    """
    try:
        with open(WATCHLIST_STORAGE_PATH, "w", encoding="utf-8") as f:
            json.dump(stocks_dict, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"Error saving user_watchlist.json: {e}")
        return False


def reset_user_watchlist() -> dict:
    """
    Resets the persistent watchlist storage to the institutional default 8 assets.
    """
    defaults = dict(DEFAULT_STOCKS)
    save_user_watchlist(defaults)
    return defaults


def create_stock_config(
    symbol: str,
    regime: str = "Auto-Detect (Recommended)",
    custom_name: str = ""
) -> tuple:
    """
    Validates ticker with yfinance and constructs configuration dictionary.
    Returns (success: bool, message: str, config_dict: dict).
    """
    sym = symbol.strip().upper()
    if not sym:
        return False, "Ticker symbol cannot be empty.", {}

    try:
        ticker_obj = yf.Ticker(sym)
        hist = ticker_obj.history(period="5d")
        if hist is None or hist.empty:
            return False, f"Could not find market data for '{sym}'. Please verify the ticker symbol (e.g. MSFT, TCS.NS, NVDA).", {}
    except Exception as e:
        return False, f"Error validating ticker '{sym}': {str(e)}", {}

    # Extract currency info
    fast_curr = getattr(getattr(ticker_obj, 'fast_info', None), 'currency', None)
    if not fast_curr:
        try:
            fast_curr = ticker_obj.info.get('currency', 'USD')
        except Exception:
            fast_curr = 'USD'
    fast_curr = str(fast_curr).upper()

    # Company name
    comp_name = custom_name.strip()
    if not comp_name:
        try:
            comp_name = ticker_obj.info.get('shortName') or ticker_obj.info.get('longName') or sym
        except Exception:
            comp_name = sym

    # Clean short name
    short_name = comp_name.split()[0] if len(comp_name.split()) > 0 else sym
    if len(short_name) > 14:
        short_name = short_name[:12] + ".."

    # Currency & Hedging Regime logic
    if regime == "Native INR (₹ - Indian Equities)" or (
        "Auto-Detect" in regime and (sym.endswith((".NS", ".BO")) or fast_curr == "INR")
    ):
        target_curr = "INR"
        curr_sym = "₹"
        base_curr = "INR"
        exchange = "NSE/BSE (India)"
        hedged_label = "Native INR"
        is_cad_hedged = False
        is_forex = False
        flag = "🇮🇳"
    elif regime == "Native CAD ($ - TSX)" or (
        "Auto-Detect" in regime and (sym.endswith((".TO", ".V")) or fast_curr == "CAD")
    ):
        target_curr = "CAD"
        curr_sym = "$"
        base_curr = "CAD"
        exchange = "TSX (Canada)"
        hedged_label = "Native CAD"
        is_cad_hedged = False
        is_forex = False
        flag = "🇨🇦"
    elif sym.endswith("=X") or "INR=X" in sym or "CAD=X" in sym:
        is_forex = True
        flag = "💱"
        exchange = "Forex"
        if "INR" in sym:
            target_curr = "INR"
            curr_sym = "₹"
            base_curr = "CAD"
            hedged_label = "Forex (INR)"
        else:
            target_curr = "USD"
            curr_sym = "$"
            base_curr = "USD"
            hedged_label = "Forex"
        is_cad_hedged = False
    elif regime == "Native USD ($)" or ("Auto-Detect" in regime and fast_curr == "USD" and "USD" in regime):
        target_curr = "USD"
        curr_sym = "$"
        base_curr = "USD"
        exchange = "US Market"
        hedged_label = "Native USD"
        is_cad_hedged = False
        is_forex = False
        flag = "🇺🇸"
    else:
        # Default to CAD Hedged for US / Global equities
        target_curr = "CAD"
        curr_sym = "$"
        base_curr = "USD"
        exchange = "US Market"
        hedged_label = "CAD Hedged"
        is_cad_hedged = True
        is_forex = False
        flag = "🇺🇸"

    config = {
        "key": sym,
        "symbol": sym,
        "display_name": f"{comp_name} ({sym})",
        "short_name": short_name,
        "company": comp_name,
        "base_currency": base_curr,
        "target_currency": target_curr,
        "currency_symbol": curr_sym,
        "exchange": exchange,
        "hedged_label": hedged_label,
        "is_cad_hedged": is_cad_hedged,
        "is_forex": is_forex,
        "flag": flag
    }
    return True, f"Added {comp_name} ({sym}) successfully!", config


def fetch_stock_data(asset_key: str, period: str = "3m", stocks_dict: dict = None) -> tuple[pd.DataFrame, dict]:
    """
    Fetches market data from yfinance, applies currency conversion / hedging
    according to asset specification (HDFC, HCLTech, TITAN, CAD/INR in INR, Shopify in CAD, US in CAD Hedged),
    and computes the quantitative technical indicators:
    - EMA12 = Close.ewm(span=12, adjust=False).mean()
    - EMA26 = Close.ewm(span=26, adjust=False).mean()
    - MACD = EMA12 - EMA26
    - Signal_Line = MACD.ewm(span=9, adjust=False).mean()
    - Histogram = MACD - Signal_Line
    - RSI (14-period)
    """
    active_stocks = stocks_dict if stocks_dict is not None else TRACKED_STOCKS
    if asset_key in active_stocks:
        cfg = active_stocks[asset_key]
        symbol = cfg["symbol"]
        base_curr = cfg["base_currency"]
        target_curr = cfg["target_currency"]
        curr_sym = cfg["currency_symbol"]
        display_name = cfg["display_name"]
        short_name = cfg.get("short_name", asset_key)
        company = cfg["company"]
        exchange = cfg["exchange"]
        hedged_label = cfg["hedged_label"]
        is_cad_hedged = cfg["is_cad_hedged"]
        is_forex = cfg.get("is_forex", False)
        flag = cfg.get("flag", "🌐")
    else:
        # Fallback for custom ticker entry
        symbol = asset_key.strip().upper()
        base_curr = "USD"
        target_curr = "USD"
        curr_sym = "$"
        display_name = symbol
        short_name = symbol
        company = symbol
        exchange = "Global Equity"
        hedged_label = "Native USD"
        is_cad_hedged = False
        is_forex = False
        flag = "🌐"

    fetch_period = "3mo" if period in ["3m", "3mo"] else period

    ticker_obj = yf.Ticker(symbol)
    df = None
    for attempt in range(2):
        try:
            df = ticker_obj.history(period=fetch_period)
            if df is not None and not df.empty:
                break
        except Exception:
            df = None
        if attempt == 0:
            import time
            time.sleep(0.6)
            fetch_period = "3mo"

    if df is None or df.empty:
        # Fallback to download function if ticker history fails
        try:
            df = yf.download(symbol, period=fetch_period, progress=False)
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
        except Exception:
            pass

    if df is None or df.empty:
        raise ValueError(f"No historical price data returned for symbol '{symbol}'.")

    # Clean index timezone
    df.index = pd.to_datetime(df.index)
    if df.index.tz is not None:
        df.index = df.index.tz_localize(None)

    # Clean volume for Forex or zero-volume assets
    if 'Volume' not in df.columns or df['Volume'].isna().all():
        df['Volume'] = 0.0
    else:
        df['Volume'] = df['Volume'].fillna(0.0)

    # Preserve raw local prices
    df['Close_Local'] = df['Close']
    df['Open_Local'] = df['Open']
    df['High_Local'] = df['High']
    df['Low_Local'] = df['Low']

    # -------------------------------------------------------------
    # CURRENCY CONVERSION / HEDGING ENGINE
    # -------------------------------------------------------------
    # For HDFCBANK, HCLTECH, TITAN, CAD to INR: multiplier = 1.0 (Stay in pure INR)
    # For Shopify: multiplier = 1.0 (Native CAD)
    # For Berkshire Hathaway, AAPL, United Healthcare: USD -> CAD Hedged via USDCAD=X
    if is_cad_hedged and base_curr == "USD" and target_curr == "CAD":
        fx_multiplier = get_usdcad_fx_rate()
    else:
        fx_multiplier = 1.0

    price_cols = ['Open', 'High', 'Low', 'Close']
    for col in price_cols:
        df[col] = df[f'{col}_Local'] * fx_multiplier

    # -------------------------------------------------------------
    # BASE QUANTITATIVE DATA LOGIC (Strictly conforming to user spec)
    # Calculated on the display Close series
    # -------------------------------------------------------------
    df['EMA12'] = df['Close'].ewm(span=12, adjust=False).mean()
    df['EMA26'] = df['Close'].ewm(span=26, adjust=False).mean()
    df['MACD'] = df['EMA12'] - df['EMA26']
    df['Signal_Line'] = df['MACD'].ewm(span=9, adjust=False).mean()
    df['Histogram'] = df['MACD'] - df['Signal_Line']

    # -------------------------------------------------------------
    # RSI (14-Period) Indicator (Wilder's Standard Smoothing)
    # -------------------------------------------------------------
    delta = df['Close'].diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)

    avg_gain = gain.ewm(com=13, adjust=False).mean()
    avg_loss = loss.ewm(com=13, adjust=False).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)
    df['RSI'] = 100.0 - (100.0 / (1.0 + rs))
    df['RSI'] = df['RSI'].fillna(50.0)

    # Moving averages & volume profiling
    df['SMA50'] = df['Close'].rolling(window=min(50, len(df)), min_periods=1).mean()
    df['Vol_MA20'] = df['Volume'].rolling(window=min(20, len(df)), min_periods=1).mean()

    meta = {
        "asset_key": asset_key,
        "symbol": symbol,
        "name": company,
        "company": company,
        "display_name": display_name,
        "short_name": short_name,
        "base_currency": base_curr,
        "target_currency": target_curr,
        "currency_symbol": curr_sym,
        "fx_multiplier": fx_multiplier,
        "is_cad_hedged": is_cad_hedged,
        "is_forex": is_forex,
        "exchange": exchange,
        "hedged_label": hedged_label,
        "flag": flag,
        "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    return df, meta


def get_all_overview_tiles(period: str = "3mo", stocks_dict: dict = None) -> list[dict]:
    """
    Fetches the overview tile metrics (price, change, percentage, range)
    for all tracked assets to populate the minimalist top landing grid.
    """
    active_stocks = stocks_dict if stocks_dict is not None else TRACKED_STOCKS
    tiles = []
    for key in list(active_stocks.keys()):
        try:
            df, meta = fetch_stock_data(key, period=period, stocks_dict=active_stocks)
            if len(df) >= 2:
                latest = df.iloc[-1]
                prev = df.iloc[-2]
                curr_p = float(latest['Close'])
                prev_p = float(prev['Close'])
                chg_abs = curr_p - prev_p
                chg_pct = (chg_abs / prev_p) * 100.0 if prev_p != 0 else 0.0
                period_hi = float(df['High'].max())
                period_lo = float(df['Low'].min())
                
                # Mini sparkline data (last 15 points)
                sparkline = df['Close'].tail(15).tolist()

                tiles.append({
                    "key": key,
                    "symbol": meta["symbol"],
                    "short_name": meta["short_name"],
                    "display_name": meta["display_name"],
                    "company": meta["company"],
                    "curr_price": curr_p,
                    "prev_price": prev_p,
                    "change_abs": chg_abs,
                    "change_pct": chg_pct,
                    "currency_symbol": meta["currency_symbol"],
                    "target_currency": meta["target_currency"],
                    "exchange": meta["exchange"],
                    "hedged_label": meta["hedged_label"],
                    "flag": meta["flag"],
                    "is_forex": meta.get("is_forex", False),
                    "period_high": period_hi,
                    "period_low": period_lo,
                    "sparkline": sparkline
                })
        except Exception as e:
            # Fallback safe tile if network transiently drops for one ticker
            cfg = active_stocks.get(key, {})
            tiles.append({
                "key": key,
                "symbol": cfg.get("symbol", key),
                "short_name": cfg.get("short_name", key),
                "display_name": cfg.get("display_name", key),
                "company": cfg.get("company", key),
                "curr_price": 0.0,
                "prev_price": 0.0,
                "change_abs": 0.0,
                "change_pct": 0.0,
                "currency_symbol": cfg.get("currency_symbol", "$"),
                "target_currency": cfg.get("target_currency", "USD"),
                "exchange": cfg.get("exchange", "Global"),
                "hedged_label": cfg.get("hedged_label", "Market"),
                "flag": cfg.get("flag", "🌐"),
                "is_forex": cfg.get("is_forex", False),
                "period_high": 0.0,
                "period_low": 0.0,
                "sparkline": []
            })
    return tiles


def analyze_quant_signals(df: pd.DataFrame, asset_key: str, meta: dict = None) -> dict:
    """
    Performs comprehensive quantitative signal extraction, crossover detection,
    and momentum evaluation in the asset's active reporting currency.
    """
    if len(df) < 5:
        return {"status": "INSUFFICIENT_DATA"}

    latest = df.iloc[-1]
    prev = df.iloc[-2]

    curr_price = float(latest['Close'])
    prev_price = float(prev['Close'])
    change_abs = curr_price - prev_price
    change_pct = (change_abs / prev_price) * 100.0 if prev_price != 0 else 0.0

    curr_price_local = float(latest['Close_Local'])
    prev_price_local = float(prev['Close_Local'])
    change_abs_local = curr_price_local - prev_price_local

    # 1. MACD Crossover Detection
    macd_curr = float(latest['MACD'])
    signal_curr = float(latest['Signal_Line'])
    hist_curr = float(latest['Histogram'])
    hist_prev = float(prev['Histogram'])

    crossover_event = "NO_RECENT_CROSSOVER"
    crossover_lookback_bars = None

    for i in range(1, min(15, len(df))):
        idx_now = -i
        idx_before = -(i + 1)
        m_now = df['MACD'].iloc[idx_now]
        s_now = df['Signal_Line'].iloc[idx_now]
        m_prev = df['MACD'].iloc[idx_before]
        s_prev = df['Signal_Line'].iloc[idx_before]

        if m_prev <= s_prev and m_now > s_now:
            crossover_event = "BULLISH_CROSSOVER"
            crossover_lookback_bars = i - 1
            break
        elif m_prev >= s_prev and m_now < s_now:
            crossover_event = "BEARISH_CROSSOVER"
            crossover_lookback_bars = i - 1
            break

    macd_state = "BULLISH" if macd_curr >= signal_curr else "BEARISH"
    zero_line_state = "ABOVE_ZERO" if macd_curr >= 0 else "BELOW_ZERO"
    hist_momentum = "EXPANDING_POSITIVE" if hist_curr > 0 and hist_curr >= hist_prev else (
        "CONTRACTING_POSITIVE" if hist_curr > 0 and hist_curr < hist_prev else (
            "EXPANDING_NEGATIVE" if hist_curr < 0 and hist_curr <= hist_prev else "CONTRACTING_NEGATIVE"
        )
    )

    # 2. RSI Evaluation
    rsi_curr = float(latest['RSI'])
    if rsi_curr >= 70:
        rsi_zone = "OVERBOUGHT (Exhaustion Warning)"
        rsi_badge_color = "#DC2626"
    elif rsi_curr <= 30:
        rsi_zone = "OVERSOLD (Rebound Opportunity)"
        rsi_badge_color = "#16A34A"
    elif rsi_curr >= 50:
        rsi_zone = "BULLISH EXPANSION CORRIDOR (50-70)"
        rsi_badge_color = "#059669"
    else:
        rsi_zone = "BEARISH DRIFT CORRIDOR (30-50)"
        rsi_badge_color = "#D97706"

    # 3. Moving Average Alignment
    ema12_curr = float(latest['EMA12'])
    ema26_curr = float(latest['EMA26'])
    if curr_price > ema12_curr and ema12_curr > ema26_curr:
        trend_regime = "STRONG BULLISH ALIGNMENT (Price > EMA12 > EMA26)"
        trend_bias = "BULLISH"
    elif curr_price < ema12_curr and ema12_curr < ema26_curr:
        trend_regime = "STRONG BEARISH ALIGNMENT (Price < EMA12 < EMA26)"
        trend_bias = "BEARISH"
    elif curr_price > ema26_curr:
        trend_regime = "MODERATE BULLISH RECOVERY (Above 26-EMA)"
        trend_bias = "LEAN_BULLISH"
    else:
        trend_regime = "CHOPPY / CONSOLIDATION PHASE"
        trend_bias = "NEUTRAL"

    # 4. Volume Confirmation (Forex handles zero-volume smoothly)
    vol_curr = float(latest['Volume'])
    vol_ma = float(latest['Vol_MA20'])
    is_forex = meta.get("is_forex", False) if meta else False

    if is_forex or vol_ma == 0:
        vol_ratio = 1.0
        vol_confirmation = "FOREX QUOTE STREAM (Tick Volume)"
    else:
        vol_ratio = (vol_curr / vol_ma) if vol_ma > 0 else 1.0
        vol_confirmation = "HIGH VOLUME SURGE" if vol_ratio >= 1.25 else (
            "BELOW AVERAGE VOLUME" if vol_ratio <= 0.75 else "NORMAL INSTITUTIONAL VOLUME"
        )

    # 5. Key Price Levels
    period_high = float(df['High'].max())
    period_low = float(df['Low'].min())
    recent_swing_high = float(df['High'].tail(15).max())
    recent_swing_low = float(df['Low'].tail(15).min())

    # Composite Quant Scoring (0 - 100)
    score = 50
    if macd_state == "BULLISH": score += 15
    if zero_line_state == "ABOVE_ZERO": score += 10
    if "POSITIVE" in hist_momentum: score += 10
    if curr_price > ema12_curr: score += 10
    if curr_price > ema26_curr: score += 10
    if 45 <= rsi_curr <= 65: score += 10
    elif rsi_curr > 75: score -= 15
    elif rsi_curr < 30: score += 5
    if not is_forex and vol_ratio >= 1.2:
        score += (5 if trend_bias in ["BULLISH", "LEAN_BULLISH"] else -5)

    score = max(5, min(95, score))

    curr_sym = meta.get("currency_symbol", "$") if meta else "$"
    target_curr = meta.get("target_currency", "USD") if meta else "USD"

    if score >= 75:
        verdict = "STRONG BUY / AGGRESSIVE ACCUMULATION"
        action_color = "#059669"
        recommended_action = f"Maintain long positioning in {target_curr} with trailing stop below EMA26."
    elif score >= 60:
        verdict = "MODERATE BUY / ACCUMULATE ON PULLBACKS"
        action_color = "#16A34A"
        recommended_action = f"Scale into position near EMA12 dynamic support ({curr_sym}{ema12_curr:,.2f})."
    elif score >= 45:
        verdict = "NEUTRAL / HOLD & CONSOLIDATE"
        action_color = "#D97706"
        recommended_action = "Maintain position; observe support consolidation before adding capital."
    elif score >= 30:
        verdict = "MODERATE SELL / DEFENSIVE DE-RISK"
        action_color = "#EA580C"
        recommended_action = "Tighten stop-loss boundaries; de-risk exposure on counter-trend rallies."
    else:
        verdict = "STRONG SELL / CAPITAL PRESERVATION"
        action_color = "#DC2626"
    # -------------------------------------------------------------
    # 6. Risk-Adjusted Return Metric: Sharpe Ratio (Annualized)
    # -------------------------------------------------------------
    # Annualized Sharpe = (Annualized Return - Risk Free Rate) / Annualized Volatility
    # 252 trading days per year, 4.0% annualized risk-free benchmark (Rf = 0.04)
    daily_returns = df['Close'].pct_change().dropna()
    if len(daily_returns) >= 5 and float(daily_returns.std()) > 1e-8:
        ann_return = float(daily_returns.mean()) * 252.0
        ann_volatility = float(daily_returns.std()) * np.sqrt(252.0)
        rf_rate = 0.04  # 4% annualized risk-free rate
        sharpe_ratio = (ann_return - rf_rate) / ann_volatility
    else:
        ann_return = 0.0
        ann_volatility = 0.0
        sharpe_ratio = 0.0

    if sharpe_ratio >= 1.5:
        sharpe_label = "Exceptional"
        sharpe_badge_color = "#059669"  # Emerald Green
    elif sharpe_ratio >= 1.0:
        sharpe_label = "Strong"
        sharpe_badge_color = "#2563EB"  # Royal Blue
    elif sharpe_ratio >= 0.0:
        sharpe_label = "Moderate"
        sharpe_badge_color = "#D97706"  # Amber
    else:
        sharpe_label = "Negative"
        sharpe_badge_color = "#E11D48"  # Rose Red

    return {
        "asset_key": asset_key,
        "curr_price": curr_price,
        "prev_price": prev_price,
        "change_abs": change_abs,
        "change_pct": change_pct,
        "curr_price_local": curr_price_local,
        "change_abs_local": change_abs_local,
        "target_currency": target_curr,
        "currency_symbol": curr_sym,
        "ema12": ema12_curr,
        "ema26": ema26_curr,
        "macd": macd_curr,
        "signal": signal_curr,
        "histogram": hist_curr,
        "hist_momentum": hist_momentum,
        "macd_state": macd_state,
        "zero_line_state": zero_line_state,
        "crossover_event": crossover_event,
        "crossover_lookback_bars": crossover_lookback_bars,
        "rsi": rsi_curr,
        "rsi_zone": rsi_zone,
        "rsi_badge_color": rsi_badge_color,
        "trend_regime": trend_regime,
        "trend_bias": trend_bias,
        "vol_ratio": vol_ratio,
        "vol_confirmation": vol_confirmation,
        "period_high": period_high,
        "period_low": period_low,
        "recent_swing_high": recent_swing_high,
        "recent_swing_low": recent_swing_low,
        "quant_score": score,
        "verdict": verdict,
        "action_color": action_color,
        "recommended_action": recommended_action,
        "sharpe_ratio": sharpe_ratio,
        "sharpe_label": sharpe_label,
        "sharpe_badge_color": sharpe_badge_color,
        "ann_return": ann_return * 100.0,
        "ann_volatility": ann_volatility * 100.0,
        "last_bar_date": df.index[-1].strftime("%Y-%m-%d"),
    }
