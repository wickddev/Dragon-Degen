"""Persistent storage for trades and positions using SQLite."""
import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
from contextlib import contextmanager

from core.errors import StorageError


class Storage:
    """SQLite-based storage for trades and positions."""
    
    def __init__(self, db_path: str = "trades.db"):
        """
        Initialize storage.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Trades table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    token_address TEXT NOT NULL,
                    token_symbol TEXT,
                    token_name TEXT,
                    action TEXT NOT NULL,
                    amount_sol REAL NOT NULL,
                    amount_tokens REAL,
                    price REAL,
                    tx_hash TEXT,
                    timestamp DATETIME NOT NULL,
                    status TEXT NOT NULL,
                    profit_loss REAL,
                    notes TEXT
                )
            """)
            
            # Positions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS positions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    token_address TEXT NOT NULL UNIQUE,
                    token_symbol TEXT,
                    token_name TEXT,
                    entry_price REAL NOT NULL,
                    entry_amount_sol REAL NOT NULL,
                    entry_amount_tokens REAL NOT NULL,
                    entry_tx_hash TEXT,
                    entry_timestamp DATETIME NOT NULL,
                    exit_price REAL,
                    exit_amount_sol REAL,
                    exit_tx_hash TEXT,
                    exit_timestamp DATETIME,
                    status TEXT NOT NULL,
                    profit_loss REAL,
                    profit_loss_percent REAL
                )
            """)
            
            # Daily stats table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS daily_stats (
                    date TEXT PRIMARY KEY,
                    trades_count INTEGER NOT NULL DEFAULT 0,
                    total_profit_loss REAL NOT NULL DEFAULT 0.0,
                    wins INTEGER NOT NULL DEFAULT 0,
                    losses INTEGER NOT NULL DEFAULT 0
                )
            """)
            
            # State table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS bot_state (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
            """)
            
            conn.commit()
    
    @contextmanager
    def _get_connection(self):
        """Get database connection with proper error handling."""
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        except sqlite3.Error as e:
            raise StorageError(f"Database error: {e}") from e
        finally:
            conn.close()
    
    def save_trade(
        self,
        token_address: str,
        action: str,
        amount_sol: float,
        tx_hash: Optional[str] = None,
        token_symbol: Optional[str] = None,
        token_name: Optional[str] = None,
        amount_tokens: Optional[float] = None,
        price: Optional[float] = None,
        status: str = "pending",
        profit_loss: Optional[float] = None,
        notes: Optional[str] = None
    ) -> int:
        """
        Save a trade to the database.
        
        Returns:
            Trade ID
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO trades (
                    token_address, token_symbol, token_name, action,
                    amount_sol, amount_tokens, price, tx_hash,
                    timestamp, status, profit_loss, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                token_address, token_symbol, token_name, action,
                amount_sol, amount_tokens, price, tx_hash,
                datetime.now().isoformat(), status, profit_loss, notes
            ))
            conn.commit()
            return cursor.lastrowid
    
    def update_trade(self, trade_id: int, **kwargs):
        """Update a trade record."""
        allowed_fields = {
            "status", "tx_hash", "amount_tokens", "price",
            "profit_loss", "notes"
        }
        
        updates = {k: v for k, v in kwargs.items() if k in allowed_fields}
        if not updates:
            return
        
        set_clause = ", ".join(f"{k} = ?" for k in updates.keys())
        values = list(updates.values()) + [trade_id]
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(f"UPDATE trades SET {set_clause} WHERE id = ?", values)
            conn.commit()
    
    def create_position(
        self,
        token_address: str,
        entry_price: float,
        entry_amount_sol: float,
        entry_amount_tokens: float,
        entry_tx_hash: Optional[str] = None,
        token_symbol: Optional[str] = None,
        token_name: Optional[str] = None
    ) -> int:
        """
        Create a new open position.
        
        Returns:
            Position ID
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO positions (
                    token_address, token_symbol, token_name,
                    entry_price, entry_amount_sol, entry_amount_tokens,
                    entry_tx_hash, entry_timestamp, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'open')
            """, (
                token_address, token_symbol, token_name,
                entry_price, entry_amount_sol, entry_amount_tokens,
                entry_tx_hash, datetime.now().isoformat()
            ))
            conn.commit()
            return cursor.lastrowid
    
    def close_position(
        self,
        token_address: str,
        exit_price: float,
        exit_amount_sol: float,
        exit_tx_hash: Optional[str] = None
    ):
        """Close a position and calculate PnL."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Get position
            cursor.execute(
                "SELECT * FROM positions WHERE token_address = ? AND status = 'open'",
                (token_address,)
            )
            position = cursor.fetchone()
            
            if not position:
                raise StorageError(f"No open position found for {token_address}")
            
            # Calculate PnL
            entry_amount_sol = position["entry_amount_sol"]
            profit_loss = exit_amount_sol - entry_amount_sol
            profit_loss_percent = (profit_loss / entry_amount_sol) * 100 if entry_amount_sol > 0 else 0
            
            # Update position
            cursor.execute("""
                UPDATE positions SET
                    exit_price = ?,
                    exit_amount_sol = ?,
                    exit_tx_hash = ?,
                    exit_timestamp = ?,
                    status = 'closed',
                    profit_loss = ?,
                    profit_loss_percent = ?
                WHERE token_address = ? AND status = 'open'
            """, (
                exit_price, exit_amount_sol, exit_tx_hash,
                datetime.now().isoformat(), profit_loss, profit_loss_percent,
                token_address
            ))
            
            # Update daily stats
            today = datetime.now().date().isoformat()
            cursor.execute("""
                INSERT INTO daily_stats (date, trades_count, total_profit_loss, wins, losses)
                VALUES (?, 1, ?, ?, ?)
                ON CONFLICT(date) DO UPDATE SET
                    trades_count = trades_count + 1,
                    total_profit_loss = total_profit_loss + ?,
                    wins = wins + ?,
                    losses = losses + ?
            """, (
                today, profit_loss,
                1 if profit_loss > 0 else 0,
                1 if profit_loss <= 0 else 0,
                profit_loss,
                1 if profit_loss > 0 else 0,
                1 if profit_loss <= 0 else 0
            ))
            
            conn.commit()
    
    def get_open_positions(self) -> List[Dict[str, Any]]:
        """Get all open positions."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM positions WHERE status = 'open'")
            return [dict(row) for row in cursor.fetchall()]
    
    def get_today_trade_count(self) -> int:
        """Get number of trades executed today."""
        today = datetime.now().date().isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT COUNT(*) as count FROM trades
                WHERE DATE(timestamp) = ?
            """, (today,))
            result = cursor.fetchone()
            return result["count"] if result else 0
    
    def get_state(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """Get state value."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT value FROM bot_state WHERE key = ?", (key,))
            result = cursor.fetchone()
            return result["value"] if result else default
    
    def set_state(self, key: str, value: str):
        """Set state value."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO bot_state (key, value) VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value = ?
            """, (key, value, value))
            conn.commit()
    
    def get_total_pnl(self) -> float:
        """Get total profit/loss from all closed positions."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COALESCE(SUM(profit_loss), 0) as total FROM positions WHERE status = 'closed'")
            result = cursor.fetchone()
            return result["total"] if result else 0.0

