"""
Persistence Layer
Database operations for trades, positions, and results
"""

import logging
import sqlite3
from typing import List, Dict, Optional
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class TradeDatabase:
    """
    SQLite database for trade persistence
    Stores trades, orders, positions, and performance metrics
    """

    def __init__(self, db_path: str = 'data/trading.db'):
        """
        Initialize database
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
        logger.info(f"TradeDatabase initialized at {db_path}")

    def _init_db(self):
        """Initialize database schema"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Trades table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT UNIQUE,
                symbol TEXT,
                exchange TEXT,
                side TEXT,
                quantity INTEGER,
                entry_price REAL,
                exit_price REAL,
                status TEXT,
                pnl REAL,
                pnl_percent REAL,
                entry_time TIMESTAMP,
                exit_time TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Positions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS positions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT UNIQUE,
                exchange TEXT,
                qty INTEGER,
                avg_price REAL,
                current_price REAL,
                mtm REAL,
                mtm_percent REAL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Daily performance table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_performance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT UNIQUE,
                trades_count INTEGER,
                winning_trades INTEGER,
                losing_trades INTEGER,
                total_pnl REAL,
                max_loss REAL,
                max_drawdown_percent REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Signals table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS signals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT,
                signal_type TEXT,
                side TEXT,
                price REAL,
                confidence REAL,
                executed BOOLEAN,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()

    def add_trade(self, trade: Dict) -> int:
        """
        Add trade to database
        
        Args:
            trade: Trade dict with order_id, symbol, side, quantity, entry_price, etc.
            
        Returns:
            Trade ID
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO trades (order_id, symbol, exchange, side, quantity, 
                                   entry_price, status, entry_time)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                trade.get('order_id', ''),
                trade.get('symbol'),
                trade.get('exchange', 'NSE'),
                trade.get('side'),
                trade.get('quantity'),
                trade.get('entry_price'),
                trade.get('status', 'OPEN'),
                datetime.now().isoformat()
            ))
            
            conn.commit()
            trade_id = cursor.lastrowid
            logger.info(f"Trade added: ID={trade_id}, {trade.get('symbol')} {trade.get('side')}")
            return trade_id
            
        except sqlite3.IntegrityError:
            logger.warning(f"Trade already exists: {trade.get('order_id')}")
            return -1
        finally:
            conn.close()

    def close_trade(self, order_id: str, exit_price: float):
        """Close a trade"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            # Get trade
            cursor.execute('SELECT * FROM trades WHERE order_id = ?', (order_id,))
            trade = cursor.fetchone()
            
            if not trade:
                logger.warning(f"Trade not found: {order_id}")
                return
            
            # Calculate P&L
            qty, entry_price = trade[5], trade[6]
            side = trade[4]
            
            if side == 'BUY':
                pnl = (exit_price - entry_price) * qty
            else:
                pnl = (entry_price - exit_price) * qty
            
            pnl_percent = (pnl / (entry_price * qty) * 100) if entry_price > 0 else 0
            
            # Update trade
            cursor.execute('''
                UPDATE trades 
                SET exit_price = ?, exit_time = ?, pnl = ?, pnl_percent = ?, status = ?
                WHERE order_id = ?
            ''', (exit_price, datetime.now().isoformat(), pnl, pnl_percent, 'CLOSED', order_id))
            
            conn.commit()
            logger.info(f"Trade closed: {order_id}, PnL={pnl:.2f} ({pnl_percent:.2f}%)")
            
        finally:
            conn.close()

    def add_position(self, position: Dict):
        """Add or update position"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT OR REPLACE INTO positions 
                (symbol, exchange, qty, avg_price, current_price, mtm, mtm_percent)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                position.get('symbol'),
                position.get('exchange', 'NSE'),
                position.get('qty', 0),
                position.get('avg_price', 0),
                position.get('current_price', 0),
                position.get('mtm', 0),
                position.get('mtm_percent', 0)
            ))
            
            conn.commit()
        finally:
            conn.close()

    def get_trades(self, status: Optional[str] = None, limit: int = 100) -> List[Dict]:
        """Get trades"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            if status:
                cursor.execute('SELECT * FROM trades WHERE status = ? ORDER BY created_at DESC LIMIT ?',
                             (status, limit))
            else:
                cursor.execute('SELECT * FROM trades ORDER BY created_at DESC LIMIT ?', (limit,))
            
            rows = cursor.fetchall()
            
            trades = []
            columns = ['id', 'order_id', 'symbol', 'exchange', 'side', 'quantity',
                      'entry_price', 'exit_price', 'status', 'pnl', 'pnl_percent',
                      'entry_time', 'exit_time', 'created_at']
            
            for row in rows:
                trades.append(dict(zip(columns, row)))
            
            return trades
        finally:
            conn.close()

    def get_today_stats(self) -> Dict:
        """Get today's performance stats"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            today = datetime.now().date().isoformat()
            
            # Get today's trades
            cursor.execute('''
                SELECT COUNT(*), SUM(pnl), SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END)
                FROM trades 
                WHERE status = 'CLOSED' AND DATE(exit_time) = ?
            ''', (today,))
            
            row = cursor.fetchone()
            total_trades, total_pnl, winning_trades = row if row else (0, 0, 0)
            
            losing_trades = total_trades - (winning_trades or 0)
            
            return {
                'date': today,
                'total_trades': total_trades or 0,
                'winning_trades': winning_trades or 0,
                'losing_trades': losing_trades or 0,
                'total_pnl': total_pnl or 0,
                'win_rate': ((winning_trades or 0) / total_trades * 100) if total_trades else 0
            }
        finally:
            conn.close()

    def add_signal(self, signal: Dict):
        """Record a signal"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO signals (symbol, signal_type, side, price, confidence, executed)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                signal.get('symbol'),
                signal.get('signal'),
                signal.get('side'),
                signal.get('price', 0),
                signal.get('confidence', 0),
                False
            ))
            
            conn.commit()
        finally:
            conn.close()

    def export_trades(self, start_date: datetime, end_date: datetime, output_file: str = 'data/trades_export.csv'):
        """Export trades to CSV"""
        import csv
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                SELECT * FROM trades 
                WHERE created_at BETWEEN ? AND ?
                ORDER BY created_at
            ''', (start_date.isoformat(), end_date.isoformat()))
            
            rows = cursor.fetchall()
            
            if not rows:
                logger.warning("No trades to export")
                return
            
            columns = ['id', 'order_id', 'symbol', 'exchange', 'side', 'quantity',
                      'entry_price', 'exit_price', 'status', 'pnl', 'pnl_percent',
                      'entry_time', 'exit_time', 'created_at']
            
            output_path = Path(output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_path, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(columns)
                writer.writerows(rows)
            
            logger.info(f"Exported {len(rows)} trades to {output_file}")
            
        finally:
            conn.close()

