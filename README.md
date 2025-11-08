# Crypto Trading Bot - Paper Trading System

A Python-based cryptocurrency trading bot that performs paper trades (simulated) using real-time data from Binance API. This is an entry-level project designed to help you understand how trading bots work.

## Features

- **Paper Trading**: Simulated trading with no real money at risk
- **Real-time Data**: Fetches live price data from Binance public API
- **Multiple Pairs**: Supports trading multiple cryptocurrency pairs simultaneously
- **Simple Strategy**: Basic trading strategy with buy/sell signals
- **Dashboard**: Streamlit web interface to visualize:
  - Real-time price charts
  - Trade history
  - Portfolio balance and P&L
  - Performance metrics
  - Open positions

## Requirements

- Python 3.8 or higher
- Internet connection (for Binance API access)

## Installation

1. Clone or download this repository

2. Create a virtual environment (recommended):
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install the required dependencies:
```bash
pip install -r requirements.txt
```

Note: If you encounter issues building `pyarrow`, it's optional and can be skipped. The dashboard will work without it.

## Usage

1. Activate your virtual environment (if not already activated):
```bash
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Start the Streamlit dashboard:
```bash
streamlit run dashboard.py
```

3. The dashboard will open in your web browser (usually at `http://localhost:8501`)

4. Click the "Start Bot" button to begin paper trading

5. Monitor the dashboard to see:
   - Current prices for configured trading pairs
   - Portfolio balance and total value
   - Open positions and their P&L
   - Trade history
   - Performance charts

6. Click "Stop Bot" to pause trading

## Configuration

Edit `config.py` to customize:

- **Trading Pairs**: Add or remove pairs from `TRADING_PAIRS` list
- **Initial Balance**: Set starting paper trading balance in `INITIAL_BALANCE`
- **Strategy Parameters**: Adjust trading rules in `STRATEGY_CONFIG`:
  - `min_price_change_percent`: Minimum price change to trigger trade
  - `max_position_size_percent`: Maximum position size as % of balance
  - `stop_loss_percent`: Stop loss percentage
  - `take_profit_percent`: Take profit percentage
- **Bot Settings**: Configure update intervals in `BOT_CONFIG`

## How It Works

1. **Data Fetcher**: Retrieves real-time price data from Binance API
2. **Strategy**: Analyzes prices and generates buy/sell signals based on simple rules
3. **Portfolio Manager**: Tracks positions, balance, and calculates P&L
4. **Trading Bot**: Orchestrates the trading logic and executes simulated trades
5. **Database**: Stores trade history and portfolio state in SQLite
6. **Dashboard**: Visualizes all data in a web interface

## Trading Strategy

The current strategy is simple and designed for learning:

- **Buy Signals**: 
  - Price drops significantly (buy the dip)
  - Random buy signals (10% chance)
  
- **Sell Signals**:
  - Take profit when P&L reaches target percentage
  - Stop loss when loss reaches threshold
  - Random sell signals (5% chance)

You can modify the strategy in `strategy.py` to experiment with different approaches.

## Database

Trade history and portfolio state are stored in `trading_bot.db` (SQLite database). This file is created automatically when you first run the bot.

## Notes

- This bot uses **paper trading only** - no real money is involved
- The Binance API is public and doesn't require authentication for price data
- The bot runs in a separate thread so the dashboard remains responsive
- All trades are simulated and stored locally in the database

## Troubleshooting

- **No price data**: Check your internet connection and ensure Binance API is accessible
- **Bot not starting**: Make sure all dependencies are installed correctly
- **Dashboard not updating**: Click the refresh button or restart the dashboard

## Next Steps

- Experiment with different trading strategies
- Add more sophisticated technical indicators
- Implement risk management features
- Add support for more exchanges
- Create more detailed analytics and reports

## Disclaimer

This is an educational project for learning purposes only. Do not use this code for real trading without thorough testing and understanding of the risks involved. Cryptocurrency trading carries significant risk of loss.

