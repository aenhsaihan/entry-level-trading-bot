"""
Portfolio manager for tracking positions, balance, and P&L.
"""

from typing import Dict, List, Optional
from datetime import datetime
import database


class Position:
    """Represents an open trading position."""
    
    def __init__(self, trade_id: int, pair: str, side: str, entry_price: float, 
                 quantity: float, entry_value: float):
        self.trade_id = trade_id
        self.pair = pair
        self.side = side  # 'buy' or 'sell'
        self.entry_price = entry_price
        self.quantity = quantity
        self.entry_value = entry_value
        self.entry_time = datetime.now()
    
    def calculate_pnl(self, current_price: float) -> float:
        """Calculate unrealized P&L for this position."""
        if self.side == "buy":
            # Long position: profit if price goes up
            pnl = (current_price - self.entry_price) * self.quantity
        else:
            # Short position: profit if price goes down
            pnl = (self.entry_price - current_price) * self.quantity
        return pnl
    
    def calculate_pnl_percent(self, current_price: float) -> float:
        """Calculate P&L as percentage."""
        if self.side == "buy":
            return ((current_price - self.entry_price) / self.entry_price) * 100
        else:
            return ((self.entry_price - current_price) / self.entry_price) * 100
    
    def to_dict(self) -> Dict:
        """Convert position to dictionary."""
        return {
            "trade_id": self.trade_id,
            "pair": self.pair,
            "side": self.side,
            "entry_price": self.entry_price,
            "quantity": self.quantity,
            "entry_value": self.entry_value,
            "entry_time": self.entry_time.isoformat()
        }


class Portfolio:
    """Manages paper trading portfolio."""
    
    def __init__(self, initial_balance: float, db: database.Database):
        self.initial_balance = initial_balance
        self.balance = initial_balance  # Available USDT
        self.positions: Dict[str, List[Position]] = {}  # pair -> list of positions
        self.db = db
        self.closed_trades_pnl = 0.0  # Cumulative P&L from closed trades
    
    def get_available_balance(self) -> float:
        """Get available balance (excluding open positions)."""
        return self.balance
    
    def get_total_value(self, current_prices: Dict[str, float]) -> float:
        """
        Calculate total portfolio value including open positions.
        
        Args:
            current_prices: Dictionary mapping pairs to current prices
            
        Returns:
            Total portfolio value in USDT
        """
        total = self.balance
        
        for pair, positions in self.positions.items():
            if pair in current_prices:
                current_price = current_prices[pair]
                for position in positions:
                    if position.side == "buy":
                        # Long position value
                        total += position.quantity * current_price
                    else:
                        # Short position: we sold, so we owe
                        # Value is entry_value - (current_price * quantity)
                        total += position.entry_value - (position.quantity * current_price)
        
        return total
    
    def get_total_pnl(self, current_prices: Dict[str, float]) -> float:
        """Calculate total P&L (realized + unrealized)."""
        unrealized_pnl = 0.0
        
        for pair, positions in self.positions.items():
            if pair in current_prices:
                current_price = current_prices[pair]
                for position in positions:
                    unrealized_pnl += position.calculate_pnl(current_price)
        
        return self.closed_trades_pnl + unrealized_pnl
    
    def open_position(self, pair: str, side: str, price: float, 
                     quantity: float, max_position_size_percent: float) -> Optional[int]:
        """
        Open a new position.
        
        Args:
            pair: Trading pair
            side: 'buy' or 'sell'
            price: Entry price
            quantity: Quantity to trade
            max_position_size_percent: Maximum position size as % of balance
            
        Returns:
            Trade ID if successful, None otherwise
        """
        value = price * quantity
        
        if side == "buy":
            # Check if we have enough balance for long position
            if value > self.balance:
                return None
        else:
            # For short positions, we need to reserve funds to buy back
            # Reserve the full value to ensure we can close the position
            if value > self.balance:
                return None
        
        # Check position size limit
        max_position_value = (self.balance + self.get_total_value({})) * (max_position_size_percent / 100)
        if value > max_position_value:
            return None
        
        # Deduct from balance (for both long and short, we reserve the value)
        self.balance -= value
        
        # Create position
        trade_id = self.db.add_trade(
            pair=pair,
            side=side,
            price=price,
            quantity=quantity,
            value=value,
            status="open"
        )
        
        position = Position(trade_id, pair, side, price, quantity, value)
        
        if pair not in self.positions:
            self.positions[pair] = []
        self.positions[pair].append(position)
        
        return trade_id
    
    def close_position(self, trade_id: int, current_price: float) -> Optional[float]:
        """
        Close a position.
        
        Args:
            trade_id: Trade ID to close
            current_price: Current market price
            
        Returns:
            Realized P&L if successful, None otherwise
        """
        # Find the position
        position = None
        pair = None
        
        for p, positions in self.positions.items():
            for pos in positions:
                if pos.trade_id == trade_id:
                    position = pos
                    pair = p
                    break
            if position:
                break
        
        if not position:
            return None
        
        # Calculate P&L
        pnl = position.calculate_pnl(current_price)
        
        # Update balance
        if position.side == "buy":
            # Sell the long position (receive current price * quantity)
            self.balance += position.quantity * current_price
        else:
            # Close short position: we reserved entry_value, now we get it back plus P&L
            # P&L = entry_value - (current_price * quantity)
            # So: balance += entry_value + pnl = entry_value + (entry_value - current_price*quantity)
            # Simplified: balance += 2*entry_value - current_price*quantity
            # Or more simply: return the reserved value and apply P&L
            self.balance += position.entry_value + pnl
        
        # Create a sell trade entry for the close
        close_value = position.quantity * current_price
        close_reason = f"Closed position {trade_id}"
        self.db.add_trade(
            pair=position.pair,
            side="sell",
            price=current_price,
            quantity=position.quantity,
            value=close_value,
            status="closed",
            pnl=pnl,
            notes=close_reason
        )
        
        # Update the original trade to closed status
        self.db.update_trade(trade_id, "closed", pnl)
        
        # Remove from positions
        self.positions[pair].remove(position)
        if not self.positions[pair]:
            del self.positions[pair]
        
        # Update closed trades P&L
        self.closed_trades_pnl += pnl
        
        return pnl
    
    def get_open_positions(self) -> List[Dict]:
        """Get all open positions as dictionaries."""
        all_positions = []
        for positions in self.positions.values():
            all_positions.extend([pos.to_dict() for pos in positions])
        return all_positions
    
    def get_positions_for_pair(self, pair: str) -> List[Position]:
        """Get all open positions for a specific pair."""
        return self.positions.get(pair, [])
    
    def update_positions_pnl(self, current_prices: Dict[str, float]) -> Dict[int, float]:
        """
        Update P&L for all open positions.
        
        Returns:
            Dictionary mapping trade_id to current P&L
        """
        pnl_dict = {}
        for pair, positions in self.positions.items():
            if pair in current_prices:
                current_price = current_prices[pair]
                for position in positions:
                    pnl_dict[position.trade_id] = position.calculate_pnl(current_price)
        return pnl_dict
    
    def save_state(self, current_prices: Dict[str, float]):
        """Save current portfolio state to database."""
        total_value = self.get_total_value(current_prices)
        total_pnl = self.get_total_pnl(current_prices)
        open_positions_count = sum(len(positions) for positions in self.positions.values())
        
        self.db.save_portfolio_state(
            balance=self.balance,
            total_value=total_value,
            open_positions=open_positions_count,
            total_pnl=total_pnl
        )

