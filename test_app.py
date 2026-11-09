"""
Automated Verification Suite for Multi-Currency Portfolio
Tests:
1. HDFCBANK (India - NSE) -> Native INR (₹)
2. HCLTECH (India - NSE) -> Native INR (₹)
3. TITAN (India - NSE) -> Native INR (₹)
4. CAD to INR (FOREX) -> Native INR (₹)
5. Shopify (Canada - TSX) -> Native CAD ($)
6. Berkshire Hathaway (USA - NYSE) -> CAD Hedged ($)
7. AAPL (USA - NASDAQ) -> CAD Hedged ($)
8. United Healthcare (USA - NYSE) -> CAD Hedged ($)
"""

import sys
from quant_engine import TRACKED_STOCKS, fetch_stock_data, analyze_quant_signals, get_all_overview_tiles
from charts import create_financial_dashboard_figure
from agent_summary import render_vertex_agent_markdown


def run_tests():
    print("=" * 65)
    print("STARTING MULTI-CURRENCY PORTFOLIO TEST SUITE (8 ASSETS)")
    print("=" * 65)

    assert len(TRACKED_STOCKS) == 8, f"Expected 8 tracked stocks, got {len(TRACKED_STOCKS)}"

    # Test overview tiles
    print("\n[Testing Overview Tiles Extraction]")
    tiles = get_all_overview_tiles("3mo")
    assert len(tiles) == 8, f"Expected 8 tiles, got {len(tiles)}"
    print(f"  ✓ Successfully extracted {len(tiles)} overview tiles for the landing page.")

    for asset_key, cfg in TRACKED_STOCKS.items():
        print(f"\n[Testing Asset: {asset_key} ({cfg['symbol']}) - Currency: {cfg['currency_symbol']} {cfg['target_currency']}]")
        
        # 1. Test data fetch & currency regime
        df, meta = fetch_stock_data(asset_key, period="3m")
        assert not df.empty, f"DataFrame for {asset_key} is empty!"
        assert meta["target_currency"] == cfg["target_currency"], f"Expected {cfg['target_currency']}, got {meta['target_currency']}"
        assert meta["currency_symbol"] == cfg["currency_symbol"], f"Expected {cfg['currency_symbol']}, got {meta['currency_symbol']}"
        
        # Specific currency checks:
        if asset_key in ["HDFCBANK", "HCLTECH", "TITAN"]:
            assert meta["target_currency"] == "INR"
            assert meta["currency_symbol"] == "₹"
            assert df['Close'].iloc[-1] > 300, f"Expected INR price > 300, got {df['Close'].iloc[-1]}"
        elif asset_key == "CAD to INR":
            assert meta["target_currency"] == "INR"
            assert meta["currency_symbol"] == "₹"
            assert 40.0 < df['Close'].iloc[-1] < 120.0, f"Expected CAD/INR exchange rate between 40 and 120, got {df['Close'].iloc[-1]}"
        elif asset_key == "Shopify":
            assert meta["target_currency"] == "CAD"
            assert meta["currency_symbol"] == "$"
        else:
            assert meta["target_currency"] == "CAD"
            assert meta["is_cad_hedged"] is True
            assert meta["currency_symbol"] == "$"

        # Check required columns from spec
        required_cols = ['Close', 'EMA12', 'EMA26', 'MACD', 'Signal_Line', 'Histogram', 'RSI']
        for col in required_cols:
            assert col in df.columns, f"Missing required column: {col}"
            assert not df[col].isna().all(), f"Column {col} has all NaN values!"
        
        curr_sym = meta["currency_symbol"]
        curr_code = meta["target_currency"]
        print(f"  ✓ Data fetched: {len(df)} bars. Regime: {meta['hedged_label']}")
        print(f"  ✓ Latest Close: {curr_sym}{df['Close'].iloc[-1]:,.2f} {curr_code}")
        print(f"  ✓ Latest EMA12: {curr_sym}{df['EMA12'].iloc[-1]:,.2f} {curr_code}")
        print(f"  ✓ Latest EMA26: {curr_sym}{df['EMA26'].iloc[-1]:,.2f} {curr_code}")
        print(f"  ✓ Latest MACD: {curr_sym}{df['MACD'].iloc[-1]:+.4f} {curr_code}")
        print(f"  ✓ Latest Signal: {curr_sym}{df['Signal_Line'].iloc[-1]:+.4f} {curr_code}")
        print(f"  ✓ Latest Histogram: {curr_sym}{df['Histogram'].iloc[-1]:+.4f} {curr_code}")
        print(f"  ✓ Latest RSI (14): {df['RSI'].iloc[-1]:.2f}")

        # 2. Test quantitative signals & crossover extraction
        signals = analyze_quant_signals(df, asset_key, meta)
        assert "verdict" in signals, "Signals missing verdict!"
        assert "macd_state" in signals, "Signals missing macd_state!"
        assert "sharpe_ratio" in signals, "Signals missing sharpe_ratio!"
        assert "sharpe_label" in signals, "Signals missing sharpe_label!"
        assert "ann_volatility" in signals, "Signals missing ann_volatility!"
        print(f"  ✓ Quant Signal: Stance={signals['verdict']}, Score={signals['quant_score']}%, Crossover={signals['crossover_event']}")
        print(f"  ✓ Sharpe Ratio (Ann.): {signals['sharpe_ratio']:+.2f} ({signals['sharpe_label']}), Volatility: {signals['ann_volatility']:.1f}%")

        # 3. Test unified Plotly figure generation (light theme)
        fig = create_financial_dashboard_figure(df, asset_key, meta)
        assert fig is not None, "Figure creation failed!"
        print(f"  ✓ Plotly Figure generated successfully with {len(fig.data)} traces.")

        # 4. Test Vertex AI Agent markdown synthesis
        report = render_vertex_agent_markdown(signals, meta)
        assert "Vertex AI" in report, "Report missing Vertex AI header!"
        assert curr_code in report, f"Report missing {curr_code} currency reference!"
        assert len(report) > 300, "Report is suspiciously short!"
        print(f"  ✓ Vertex AI Agent markdown summary generated ({len(report)} characters).")

    # 5. Test Dynamic Stock Management (Add & Remove)
    print("\n[Testing Dynamic Stock Management & Config Creation]")
    from quant_engine import create_stock_config
    
    # Test valid ticker addition
    ok, msg, cfg = create_stock_config("MSFT", "CAD Hedged ($ - US Equities)")
    assert ok is True, f"Failed to create config for MSFT: {msg}"
    assert cfg["symbol"] == "MSFT"
    assert cfg["target_currency"] == "CAD"
    assert cfg["is_cad_hedged"] is True
    print(f"  ✓ Dynamic stock config created: {cfg['display_name']} ({cfg['target_currency']})")
    
    # Test Indian ticker auto-detect
    ok_inr, msg_inr, cfg_inr = create_stock_config("TCS.NS", "Auto-Detect (Recommended)")
    assert ok_inr is True, f"Failed to create config for TCS.NS: {msg_inr}"
    assert cfg_inr["target_currency"] == "INR"
    assert cfg_inr["currency_symbol"] == "₹"
    print(f"  ✓ Dynamic Indian stock auto-detected: {cfg_inr['display_name']} ({cfg_inr['currency_symbol']} {cfg_inr['target_currency']})")

    # Test invalid ticker handling
    ok_bad, msg_bad, _ = create_stock_config("INVALIDXYZ999")
    assert ok_bad is False, "Expected invalid ticker to fail"
    print(f"  ✓ Invalid ticker correctly rejected with message: {msg_bad}")

    # Test dynamic portfolio tile extraction
    custom_portfolio = dict(TRACKED_STOCKS)
    custom_portfolio["MSFT"] = cfg
    dynamic_tiles = get_all_overview_tiles("3mo", stocks_dict=custom_portfolio)
    assert len(dynamic_tiles) == 9, f"Expected 9 tiles, got {len(dynamic_tiles)}"
    print(f"  ✓ Dynamic tile count verified: {len(dynamic_tiles)} tiles")

    # Test removal
    del custom_portfolio["MSFT"]
    tiles_after_del = get_all_overview_tiles("3mo", stocks_dict=custom_portfolio)
    assert len(tiles_after_del) == 8, f"Expected 8 tiles after deletion, got {len(tiles_after_del)}"
    print(f"  ✓ Dynamic tile removal verified: back to {len(tiles_after_del)} tiles")

    print("\n" + "=" * 65)
    print("ALL TESTS (DEFAULT ASSETS + DYNAMIC MANAGEMENT) PASSED 100%!")
    print("=" * 65)


if __name__ == "__main__":
    run_tests()
