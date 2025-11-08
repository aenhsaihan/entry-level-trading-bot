"""
Database module for storing trade history and portfolio state.
"""

import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Optional
import os


class Database:
    """SQLite database for storing trades and portfolio data."""
    
    def __init__(self, db_path: str = "trading_bot.db"):
        self.db_path = db_path
        self.init_database()
    
    def get_connection(self):
        """Get database connection."""
        return sqlite3.connect(self.db_path)
    
    def init_database(self):
        """Initialize database tables."""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Trades table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                pair TEXT NOT NULL,
                side TEXT NOT NULL,
                price REAL NOT NULL,
                quantity REAL NOT NULL,
                value REAL NOT NULL,
                status TEXT NOT NULL,
                pnl REAL DEFAULT 0,
                closed_at TEXT,
                notes TEXT
            )
        """)
        
        # Portfolio state table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS portfolio_state (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                balance REAL NOT NULL,
                total_value REAL NOT NULL,
                open_positions INTEGER NOT NULL,
                total_pnl REAL NOT NULL
            )
        """)
        
        conn.commit()
        conn.close()
    
    def add_trade(self, pair: str, side: str, price: float, quantity: float, 
                  value: float, status: str = "open", pnl: float = 0, 
                  closed_at: Optional[str] = None, notes: Optional[str] = None) -> int:
        """
        Add a trade to the database.
        
        Returns:
            Trade ID
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        
        timestamp = datetime.now().isoformat()
        cursor.execute("""
            INSERT INTO trades 
            (timestamp, pair, side, price, quantity, value, status, pnl, closed_at, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (timestamp, pair, side, price, quantity, value, status, pnl, closed_at, notes))
        
        trade_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return trade_id
    
    def update_trade(self, trade_id: int, status: str, pnl: float, closed_at: Optional[str] = None):
        """Update trade status and P&L."""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        if closed_at is None:
            closed_at = datetime.now().isoformat()
        
        cursor.execute("""
            UPDATE trades 
            SET status = ?, pnl = ?, closed_at = ?
            WHERE id = ?
        """, (status, pnl, closed_at, trade_id))
        
        conn.commit()
        conn.close()
    
    def get_open_trades(self) -> List[Dict]:
        """Get all open trades."""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, timestamp, pair, side, price, quantity, value, status, pnl, notes
            FROM trades
            WHERE status = 'open'
            ORDER BY timestamp DESC
        """)
        
        columns = [desc[0] for desc in cursor.description]
        trades = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        conn.close()
        return trades
    
    def get_all_trades(self, limit: Optional[int] = None) -> List[Dict]:
        """Get all trades, optionally limited."""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        query = """
            SELECT id, timestamp, pair, side, price, quantity, value, status, pnl, closed_at, notes
            FROM trades
            ORDER BY timestamp DESC
        """
        
        if limit:
            query += f" LIMIT {limit}"
        
        cursor.execute(query)
        
        columns = [desc[0] for desc in cursor.description]
        trades = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        conn.close()
        return trades
    
    def get_trade_by_id(self, trade_id: int) -> Optional[Dict]:
        """Get a specific trade by ID."""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, timestamp, pair, side, price, quantity, value, status, pnl, closed_at, notes
            FROM trades
            WHERE id = ?
        """, (trade_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            columns = ['id', 'timestamp', 'pair', 'side', 'price', 'quantity', 
                      'value', 'status', 'pnl', 'closed_at', 'notes']
            return dict(zip(columns, row))
        return None
    
    def save_portfolio_state(self, balance: float, total_value: float, 
                            open_positions: int, total_pnl: float):
        """Save portfolio state snapshot."""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        timestamp = datetime.now().isoformat()
        cursor.execute("""
            INSERT INTO portfolio_state 
            (timestamp, balance, total_value, open_positions, total_pnl)
            VALUES (?, ?, ?, ?, ?)
        """, (timestamp, balance, total_value, open_positions, total_pnl))
        
        conn.commit()
        conn.close()
    
    def get_portfolio_history(self, limit: int = 100) -> List[Dict]:
        """Get portfolio state history."""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT timestamp, balance, total_value, open_positions, total_pnl
            FROM portfolio_state
            ORDER BY timestamp DESC
            LIMIT ?
        """, (limit,))
        
        columns = [desc[0] for desc in cursor.description]
        history = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        conn.close()
        return history
    
    def get_statistics(self) -> Dict:
        """Get trading statistics."""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Total trades
        cursor.execute("SELECT COUNT(*) FROM trades WHERE status = 'closed'")
        total_trades = cursor.fetchone()[0]
        
        # Winning trades
        cursor.execute("SELECT COUNT(*) FROM trades WHERE status = 'closed' AND pnl > 0")
        winning_trades = cursor.fetchone()[0]
        
        # Total P&L
        cursor.execute("SELECT COALESCE(SUM(pnl), 0) FROM trades WHERE status = 'closed'")
        total_pnl = cursor.fetchone()[0] or 0
        
        # Win rate
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
        
        conn.close()
        
        return {
            "total_trades": total_trades,
            "winning_trades": winning_trades,
            "losing_trades": total_trades - winning_trades,
            "win_rate": win_rate,
            "total_pnl": total_pnl
        }

