"""
Simple trading strategy for entry-level learning.
"""

import random
from typing import Dict, Optional, Tuple
import config


class SimpleStrategy:
    """
    Simple random/basic trading strategy.
    Generates buy/sell signals based on basic rules and randomness.
    """
    
    def __init__(self):
        self.config = config.STRATEGY_CONFIG
        self.price_history: Dict[str, list] = {}  # Store recent prices for each pair
        self.max_history = 5  # Keep last 5 prices (reduced for faster signal detection)
    
    def update_price_history(self, pair: str, price: float):
        """Update price history for a pair."""
        if pair not in self.price_history:
            self.price_history[pair] = []
        
        self.price_history[pair].append(price)
        
        # Keep only recent prices
        if len(self.price_history[pair]) > self.max_history:
            self.price_history[pair] = self.price_history[pair][-self.max_history:]
    
    def calculate_price_change(self, pair: str) -> Optional[float]:
        """Calculate price change percentage from recent history."""
        if pair not in self.price_history or len(self.price_history[pair]) < 2:
            return None
        
        prices = self.price_history[pair]
        old_price = prices[0]
        new_price = prices[-1]
        
        if old_price == 0:
            return None
        
        change_percent = ((new_price - old_price) / old_price) * 100
        return change_percent
    
    def should_buy(self, pair: str, current_price: float, 
                   has_open_position: bool) -> Tuple[bool, str]:
        """
        Determine if we should buy.
        
        Returns:
            Tuple of (should_buy: bool, reason: str)
        """
        # Don't buy if we already have an open position for this pair
        if has_open_position:
            return False, "Already have open position"
        
        # Update price history
        self.update_price_history(pair, current_price)
        
        # Calculate price change
        price_change = self.calculate_price_change(pair)
        
        # Simple strategy: buy if price dropped significantly (buy the dip)
        # or randomly with some probability
        if price_change is not None:
            if price_change < -self.config["min_price_change_percent"]:
                return True, f"Price dropped {price_change:.2f}% - buying dip"
        
        # Random buy signal (20% chance - increased for more activity)
        if random.random() < 0.2:
            return True, "Random buy signal"
        
        return False, "No buy signal"
    
    def should_sell(self, pair: str, current_price: float, 
                   entry_price: float, side: str) -> Tuple[bool, str]:
        """
        Determine if we should sell (close position).
        
        Args:
            pair: Trading pair
            current_price: Current market price
            entry_price: Entry price of the position
            side: 'buy' (long) or 'sell' (short)
        
        Returns:
            Tuple of (should_sell: bool, reason: str)
        """
        if side == "buy":
            # Long position
            pnl_percent = ((current_price - entry_price) / entry_price) * 100
            
            # Take profit
            if pnl_percent >= self.config["take_profit_percent"]:
                return True, f"Take profit: {pnl_percent:.2f}% gain"
            
            # Stop loss
            if pnl_percent <= -self.config["stop_loss_percent"]:
                return True, f"Stop loss: {pnl_percent:.2f}% loss"
            
            # Random sell (10% chance - increased for more activity)
            if random.random() < 0.1:
                return True, f"Random sell signal (current P&L: {pnl_percent:.2f}%)"
        
        else:
            # Short position
            pnl_percent = ((entry_price - current_price) / entry_price) * 100
            
            # Take profit
            if pnl_percent >= self.config["take_profit_percent"]:
                return True, f"Take profit: {pnl_percent:.2f}% gain"
            
            # Stop loss
            if pnl_percent <= -self.config["stop_loss_percent"]:
                return True, f"Stop loss: {pnl_percent:.2f}% loss"
            
            # Random sell (10% chance - increased for more activity)
            if random.random() < 0.1:
                return True, f"Random sell signal (current P&L: {pnl_percent:.2f}%)"
        
        return False, "Hold position"
    
    def calculate_position_size(self, balance: float, price: float) -> float:
        """
        Calculate position size based on balance and max position size.
        
        Returns:
            Quantity to trade
        """
        max_position_value = balance * (self.config["max_position_size_percent"] / 100)
        quantity = max_position_value / price
        
        # Round to reasonable precision
        if quantity < 0.001:
            return 0
        
        # Round based on price magnitude
        if price > 1000:
            quantity = round(quantity, 4)
        elif price > 100:
            quantity = round(quantity, 3)
        else:
            quantity = round(quantity, 2)
        
        return quantity

