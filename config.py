"""
Configuration file for the crypto trading bot.
"""

# Trading pairs to monitor and trade
TRADING_PAIRS = [
    "BTC/USDT",
    "ETH/USDT",
    "BNB/USDT",
    "SOL/USDT",
]

# Initial paper trading balance (in USDT)
INITIAL_BALANCE = 10000.0

# Binance API configuration
BINANCE_API_BASE = "https://api.binance.com/api/v3"

# Strategy parameters
STRATEGY_CONFIG = {
    "min_price_change_percent": 0.2,  # Minimum price change % to trigger trade (lowered for more activity)
    "max_position_size_percent": 20,  # Max % of balance per position
    "stop_loss_percent": 2.0,  # Stop loss at 2% below entry
    "take_profit_percent": 2.5,  # Take profit at 2.5% above entry (lowered for faster exits)
}

# Bot settings
BOT_CONFIG = {
    "update_interval": 5,  # Seconds between price updates
    "trade_interval": 15,  # Seconds between trade decisions (reduced for more frequent checks)
}

