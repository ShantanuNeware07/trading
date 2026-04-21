"""
Utility Functions
Logging, validation, formatting, and other helpers
"""

import logging
import sys
from pathlib import Path
from typing import Optional


def setup_logging(log_level: str = 'INFO', log_file: Optional[str] = None) -> logging.Logger:
    """
    Setup logging configuration
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Optional log file path
        
    Returns:
        Logger instance
    """
    # Create logs directory
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Configure logging
    log_format = '%(asctime)s | %(name)s | %(levelname)-8s | %(message)s'
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(logging.Formatter(log_format))
    
    # Create root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level))
    root_logger.handlers.clear()
    root_logger.addHandler(console_handler)
    
    # File handler
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(logging.Formatter(log_format))
        root_logger.addHandler(file_handler)
    
    return root_logger


def format_currency(amount: float) -> str:
    """Format amount as currency"""
    return f"Rs. {amount:,.2f}"


def format_percent(percent: float) -> str:
    """Format as percentage"""
    sign = "+" if percent >= 0 else ""
    return f"{sign}{percent:.2f}%"


def format_quantity(qty: int) -> str:
    """Format quantity with thousand separator"""
    return f"{qty:,}"


def validate_symbol(symbol: str) -> bool:
    """Validate trading symbol format"""
    # Basic validation - symbols are usually alphanumeric with hyphens
    return bool(symbol and len(symbol) > 0 and len(symbol) <= 20)


def validate_price(price: float) -> bool:
    """Validate price"""
    return price > 0


def validate_quantity(quantity: int) -> bool:
    """Validate quantity"""
    return quantity > 0 and quantity <= 1000000


def round_to_paise(price: float) -> float:
    """Round price to nearest paise (2 decimals)"""
    return round(price, 2)


def get_time_until_close(market_hours: bool = True) -> str:
    """Get time until market close"""
    from datetime import datetime
    
    now = datetime.now()
    
    if market_hours:
        close_time = now.replace(hour=15, minute=30, second=0, microsecond=0)
    else:
        close_time = now.replace(hour=16, minute=0, second=0, microsecond=0)
    
    if now > close_time:
        from datetime import timedelta
        close_time += timedelta(days=1)
    
    delta = close_time - now
    hours, remainder = divmod(int(delta.total_seconds()), 3600)
    minutes, seconds = divmod(remainder, 60)
    
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


class PerformanceTracker:
    """Track strategy performance metrics"""
    
    def __init__(self):
        self.trades = []
        self.total_pnl = 0
        self.winning_trades = 0
        self.losing_trades = 0
    
    def record_trade(self, pnl: float, is_win: bool):
        """Record a trade result"""
        self.trades.append(pnl)
        self.total_pnl += pnl
        
        if is_win:
            self.winning_trades += 1
        else:
            self.losing_trades += 1
    
    def get_stats(self) -> dict:
        """Get performance statistics"""
        total_trades = self.winning_trades + self.losing_trades
        
        if total_trades == 0:
            return {
                'total_trades': 0,
                'total_pnl': 0,
                'win_rate': 0,
                'avg_win': 0,
                'avg_loss': 0,
                'profit_factor': 0
            }
        
        wins = [t for t in self.trades if t > 0]
        losses = [t for t in self.trades if t < 0]
        
        avg_win = sum(wins) / len(wins) if wins else 0
        avg_loss = sum(losses) / len(losses) if losses else 0
        
        profit_factor = abs(sum(wins) / sum(losses)) if losses and sum(losses) != 0 else 0
        
        return {
            'total_trades': total_trades,
            'total_pnl': self.total_pnl,
            'win_rate': (self.winning_trades / total_trades * 100),
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'winning_trades': self.winning_trades,
            'losing_trades': self.losing_trades,
            'profit_factor': profit_factor
        }
    
    def print_stats(self):
        """Print performance stats"""
        stats = self.get_stats()
        
        print("\n" + "="*50)
        print("PERFORMANCE SUMMARY")
        print("="*50)
        print(f"Total Trades: {stats['total_trades']}")
        print(f"Winning: {stats['winning_trades']} | Losing: {stats['losing_trades']}")
        print(f"Win Rate: {stats['win_rate']:.2f}%")
        print(f"Total PnL: {format_currency(stats['total_pnl'])}")
        print(f"Avg Win: {format_currency(stats['avg_win'])}")
        print(f"Avg Loss: {format_currency(stats['avg_loss'])}")
        print(f"Profit Factor: {stats['profit_factor']:.2f}")
        print("="*50 + "\n")

