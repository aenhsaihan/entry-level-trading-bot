"""
Main trading bot engine that orchestrates trading logic.
"""

import time
import threading
from typing import Dict
import config
import data_fetcher
import strategy
import portfolio
import database


class TradingBot:
    """Main trading bot that executes paper trades."""
    
    def __init__(self):
        self.db = database.Database()
        self.data_fetcher = data_fetcher.DataFetcher()
        self.strategy = strategy.SimpleStrategy()
        self.portfolio = portfolio.Portfolio(config.INITIAL_BALANCE, self.db)
        
        self.running = False
        self.bot_thread = None
        self.current_prices: Dict[str, float] = {}
        
    def start(self):
        """Start the trading bot."""
        if self.running:
            return
        
        self.running = True
        self.bot_thread = threading.Thread(target=self._run_loop, daemon=True)
        self.bot_thread.start()
        print("Trading bot started")
    
    def stop(self):
        """Stop the trading bot."""
        self.running = False
        if self.bot_thread:
            self.bot_thread.join(timeout=5)
        print("Trading bot stopped")
    
    def _run_loop(self):
        """Main bot loop."""
        last_trade_decision = 0
        
        while self.running:
            try:
                current_time = time.time()
                
                # Update prices
                self._update_prices()
                
                # Make trading decisions at intervals
                if current_time - last_trade_decision >= config.BOT_CONFIG["trade_interval"]:
                    self._make_trading_decisions()
                    last_trade_decision = current_time
                
                # Save portfolio state periodically
                if len(self.current_prices) > 0:
                    self.portfolio.save_state(self.current_prices)
                
                # Sleep before next iteration
                time.sleep(config.BOT_CONFIG["update_interval"])
                
            except Exception as e:
                print(f"Error in bot loop: {e}")
                time.sleep(5)
    
    def _update_prices(self):
        """Update current prices for all trading pairs."""
        prices = self.data_fetcher.get_prices(config.TRADING_PAIRS)
        self.current_prices = prices
    
    def _make_trading_decisions(self):
        """Make trading decisions based on strategy."""
        if not self.current_prices:
            return
        
        # Check existing positions for exit signals
        open_positions = self.portfolio.get_open_positions()
        
        for pos_dict in open_positions:
            trade_id = pos_dict["trade_id"]
            pair = pos_dict["pair"]
            entry_price = pos_dict["entry_price"]
            side = pos_dict["side"]
            
            if pair in self.current_prices:
                current_price = self.current_prices[pair]
                should_sell, reason = self.strategy.should_sell(
                    pair, current_price, entry_price, side
                )
                
                if should_sell:
                    pnl = self.portfolio.close_position(trade_id, current_price)
                    if pnl is not None:
                        print(f"Closed position {trade_id} ({pair}): {reason}, P&L: {pnl:.2f} USDT")
        
        # Check for new entry signals
        for pair in config.TRADING_PAIRS:
            if pair not in self.current_prices:
                continue
            
            current_price = self.current_prices[pair]
            
            # Check if we already have an open position for this pair
            existing_positions = self.portfolio.get_positions_for_pair(pair)
            has_open_position = len(existing_positions) > 0
            
            # Check buy signal
            should_buy, reason = self.strategy.should_buy(
                pair, current_price, has_open_position
            )
            
            if should_buy:
                balance = self.portfolio.get_available_balance()
                if balance > 0:
                    quantity = self.strategy.calculate_position_size(
                        balance, current_price
                    )
                    
                    if quantity > 0:
                        trade_id = self.portfolio.open_position(
                            pair=pair,
                            side="buy",
                            price=current_price,
                            quantity=quantity,
                            max_position_size_percent=config.STRATEGY_CONFIG["max_position_size_percent"]
                        )
                        
                        if trade_id:
                            print(f"Opened position {trade_id} ({pair}): {reason}, "
                                  f"Price: {current_price:.2f}, Quantity: {quantity:.4f}")
    
    def get_status(self) -> Dict:
        """Get current bot status."""
        return {
            "running": self.running,
            "current_prices": self.current_prices,
            "balance": self.portfolio.balance,
            "total_value": self.portfolio.get_total_value(self.current_prices),
            "total_pnl": self.portfolio.get_total_pnl(self.current_prices),
            "open_positions": len(self.portfolio.get_open_positions())
        }
    
    def get_portfolio(self) -> portfolio.Portfolio:
        """Get portfolio instance."""
        return self.portfolio
    
    def get_database(self) -> database.Database:
        """Get database instance."""
        return self.db

