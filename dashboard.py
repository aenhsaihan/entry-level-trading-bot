"""
Streamlit dashboard for visualizing trading bot performance.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import time
import bot
import config


# Initialize session state
if 'trading_bot' not in st.session_state:
    st.session_state.trading_bot = bot.TradingBot()

if 'last_update' not in st.session_state:
    st.session_state.last_update = 0


def main():
    st.set_page_config(
        page_title="Crypto Trading Bot Dashboard",
        page_icon="📈",
        layout="wide"
    )
    
    st.title("📈 Crypto Trading Bot - Paper Trading Dashboard")
    st.markdown("---")
    
    trading_bot = st.session_state.trading_bot
    
    # Control panel
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if trading_bot.running:
            if st.button("⏹️ Stop Bot", type="primary"):
                trading_bot.stop()
                st.rerun()
        else:
            if st.button("▶️ Start Bot", type="primary"):
                trading_bot.start()
                st.rerun()
    
    with col2:
        status_color = "🟢" if trading_bot.running else "🔴"
        st.metric("Bot Status", f"{status_color} {'Running' if trading_bot.running else 'Stopped'}")
    
    with col3:
        if st.button("🔄 Refresh Data"):
            trading_bot._update_prices()
            st.rerun()
    
    st.markdown("---")
    
    # Portfolio overview
    st.subheader("💰 Portfolio Overview")
    
    status = trading_bot.get_status()
    portfolio = trading_bot.get_portfolio()
    
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric("Balance", f"${status['balance']:,.2f}")
    
    with col2:
        total_value = status['total_value']
        st.metric("Total Value", f"${total_value:,.2f}")
    
    with col3:
        total_pnl = status['total_pnl']
        pnl_color = "normal" if total_pnl >= 0 else "inverse"
        st.metric("Total P&L", f"${total_pnl:,.2f}", delta=f"{total_pnl/config.INITIAL_BALANCE*100:.2f}%")
    
    with col4:
        st.metric("Open Positions", status['open_positions'])
    
    with col5:
        initial_balance = config.INITIAL_BALANCE
        roi = ((total_value - initial_balance) / initial_balance) * 100
        st.metric("ROI", f"{roi:.2f}%")
    
    st.markdown("---")
    
    # Current prices
    st.subheader("📊 Current Prices")
    
    if status['current_prices']:
        # Display prices in a simple format without requiring pyarrow
        price_data = []
        for pair, price in status['current_prices'].items():
            price_data.append(f"**{pair}**: ${price:,.2f}")
        
        # Display as columns
        num_cols = min(4, len(price_data))
        cols = st.columns(num_cols)
        for idx, price_text in enumerate(price_data):
            cols[idx % num_cols].markdown(price_text)
    else:
        st.info("No price data available. Make sure the bot is running and can connect to Binance API.")
    
    st.markdown("---")
    
    # Price charts
    if status['current_prices']:
        st.subheader("📈 Price Charts")
        
        # Get historical data for charts
        db = trading_bot.get_database()
        portfolio_history = db.get_portfolio_history(limit=100)
        
        if portfolio_history:
            history_df = pd.DataFrame(portfolio_history)
            history_df['timestamp'] = pd.to_datetime(history_df['timestamp'])
            
            # Portfolio value over time
            fig = px.line(
                history_df.sort_values('timestamp'),
                x='timestamp',
                y='total_value',
                title='Portfolio Value Over Time',
                labels={'total_value': 'Total Value (USDT)', 'timestamp': 'Time'}
            )
            fig.add_hline(y=config.INITIAL_BALANCE, line_dash="dash", 
                         annotation_text="Initial Balance", line_color="gray")
            st.plotly_chart(fig, width='stretch')
            
            # P&L over time
            fig2 = px.line(
                history_df.sort_values('timestamp'),
                x='timestamp',
                y='total_pnl',
                title='Total P&L Over Time',
                labels={'total_pnl': 'P&L (USDT)', 'timestamp': 'Time'},
                color_discrete_sequence=['green' if history_df['total_pnl'].iloc[-1] >= 0 else 'red']
            )
            fig2.add_hline(y=0, line_dash="dash", line_color="gray")
            st.plotly_chart(fig2, width='stretch')
    
    st.markdown("---")
    
    # Open positions
    st.subheader("📋 Open Positions")
    
    open_positions = portfolio.get_open_positions()
    
    if open_positions:
        # Create markdown table for positions
        table_rows = []
        table_rows.append("| Trade ID | Pair | Side | Entry Price | Current Price | Quantity | P&L | P&L % |")
        table_rows.append("|----------|------|------|-------------|---------------|----------|-----|-------|")
        
        for pos in open_positions:
            pair = pos['pair']
            current_price = status['current_prices'].get(pair, pos['entry_price'])
            
            # Calculate P&L
            entry_price = pos['entry_price']
            quantity = pos['quantity']
            side = pos['side']
            
            if side == "buy":
                pnl = (current_price - entry_price) * quantity
                pnl_percent = ((current_price - entry_price) / entry_price) * 100
            else:
                pnl = (entry_price - current_price) * quantity
                pnl_percent = ((entry_price - current_price) / entry_price) * 100
            
            table_rows.append(
                f"| {pos['trade_id']} | {pair} | {side.upper()} | "
                f"${entry_price:,.2f} | ${current_price:,.2f} | "
                f"{quantity:.4f} | ${pnl:,.2f} | {pnl_percent:.2f}% |"
            )
        
        st.markdown("\n".join(table_rows))
    else:
        st.info("No open positions")
    
    st.markdown("---")
    
    # Trade history
    st.subheader("📜 Trade History")
    
    db = trading_bot.get_database()
    all_trades = db.get_all_trades(limit=50)
    
    if all_trades:
        # Create markdown table for trade history
        table_rows = []
        table_rows.append("| ID | Timestamp | Pair | Side | Price | Quantity | Value | Status | P&L | Notes |")
        table_rows.append("|----|-----------|------|------|-------|----------|-------|--------|-----|-------|")
        
        for trade in all_trades[:50]:  # Limit to 50 most recent
            timestamp = pd.to_datetime(trade['timestamp']).strftime('%Y-%m-%d %H:%M:%S')
            price_str = f"${trade['price']:,.2f}"
            value_str = f"${trade['value']:,.2f}"
            pnl_str = f"${trade['pnl']:,.2f}" if trade['pnl'] != 0 else "-"
            status_str = trade['status'].upper()
            notes_str = trade.get('notes', '') or ''
            if len(notes_str) > 20:
                notes_str = notes_str[:17] + "..."
            
            table_rows.append(
                f"| {trade['id']} | {timestamp} | {trade['pair']} | "
                f"{trade['side']} | {price_str} | {trade['quantity']:.4f} | "
                f"{value_str} | {status_str} | {pnl_str} | {notes_str} |"
            )
        
        st.markdown("\n".join(table_rows))
        
        # Trade statistics
        stats = db.get_statistics()
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Trades", stats['total_trades'])
        with col2:
            st.metric("Winning Trades", stats['winning_trades'])
        with col3:
            st.metric("Losing Trades", stats['losing_trades'])
        with col4:
            st.metric("Win Rate", f"{stats['win_rate']:.2f}%")
    else:
        st.info("No trades yet")
    
    st.markdown("---")
    
    # Auto-refresh when bot is running
    if trading_bot.running:
        time.sleep(2)
        st.rerun()


if __name__ == "__main__":
    main()

