"""
Risk Management Module
Portfolio-level risk controls and position monitoring
"""

import logging
from typing import Dict, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class RiskManager:
    """
    Risk Management Engine
    Monitors portfolio health and enforces risk limits
    """

    def __init__(self, config: Dict):
        """
        Initialize risk manager
        
        Args:
            config: Risk configuration dict with limits
        """
        self.config = config
        
        # Risk limits (from config or defaults)
        self.max_position_size = config.get('max_position_size', 100000)  # Max capital per trade
        self.max_positions = config.get('max_positions', 10)  # Max open positions
        self.max_loss_per_trade = config.get('max_loss_per_trade', 5000)  # Max loss per trade
        self.max_daily_loss = config.get('max_daily_loss', 50000)  # Max daily loss
        self.max_drawdown_percent = config.get('max_drawdown_percent', 10)  # Max drawdown %
        self.stop_loss_percent = config.get('stop_loss_percent', 2)  # Auto SL %
        self.take_profit_percent = config.get('take_profit_percent', 5)  # Auto TP %
        
        # Tracking
        self.daily_loss = 0
        self.trades_today = []
        self.trades_closed = []
        
        logger.info(f"RiskManager initialized: max_positions={self.max_positions}, max_daily_loss={self.max_daily_loss}")

    def can_place_trade(self, side: str, quantity: int, price: float, 
                        positions: List[Dict]) -> (bool, str):
        """
        Check if trade can be placed based on risk limits
        
        Args:
            side: BUY or SELL
            quantity: Order quantity
            price: Order price
            positions: Current open positions
            
        Returns:
            (can_trade: bool, reason: str)
        """
        # Check position count
        if len(positions) >= self.max_positions:
            return False, f"Max positions limit ({self.max_positions}) reached"
        
        # Check position size
        trade_value = quantity * price
        if trade_value > self.max_position_size:
            return False, f"Trade size ({trade_value}) exceeds limit ({self.max_position_size})"
        
        # Check daily loss limit
        if self.daily_loss >= self.max_daily_loss:
            return False, f"Daily loss limit ({self.max_daily_loss}) reached"
        
        return True, "OK"

    def _position_value(self, position, key: str, default=0):
        """Read a position field from either a dict or a dataclass-like object"""
        if isinstance(position, dict):
            return position.get(key, default)
        return getattr(position, key, default)

    def get_stop_loss_price(self, side: str, entry_price: float) -> float:
        """
        Calculate stop loss price
        
        Args:
            side: BUY or SELL
            entry_price: Entry price
            
        Returns:
            Stop loss price
        """
        if side == "BUY":
            return entry_price * (1 - self.stop_loss_percent / 100)
        else:  # SELL
            return entry_price * (1 + self.stop_loss_percent / 100)

    def get_take_profit_price(self, side: str, entry_price: float) -> float:
        """
        Calculate take profit price
        
        Args:
            side: BUY or SELL
            entry_price: Entry price
            
        Returns:
            Take profit price
        """
        if side == "BUY":
            return entry_price * (1 + self.take_profit_percent / 100)
        else:  # SELL
            return entry_price * (1 - self.take_profit_percent / 100)

    def check_position_health(self, position: Dict) -> (str, float):
        """
        Check if position needs action
        
        Returns:
            (action: 'HOLD'|'CLOSE'|'REDUCE', heat_percentage: float)
        """
        if not position or self._position_value(position, 'qty', 0) == 0:
            return 'HOLD', 0
        
        # Check unrealized loss
        qty = self._position_value(position, 'qty', 0)
        avg_price = self._position_value(position, 'avg_price', 1)
        mtm = self._position_value(position, 'mtm', 0)

        if qty == 0:
            return 'HOLD', 0

        unrealized_pnl_percent = (mtm / (avg_price * abs(qty))) * 100
        
        # Close if max loss per trade exceeded
        if unrealized_pnl_percent <= -self.max_loss_per_trade / (avg_price * abs(qty) / 100):
            logger.warning("Position %s hit max loss limit", self._position_value(position, 'symbol', 'UNKNOWN'))
            return 'CLOSE', abs(unrealized_pnl_percent)
        
        # Warn if significant loss
        if unrealized_pnl_percent <= -5:
            logger.warning(
                "Position %s is in %0.2f%% loss",
                self._position_value(position, 'symbol', 'UNKNOWN'),
                unrealized_pnl_percent,
            )
            return 'REDUCE', abs(unrealized_pnl_percent)
        
        return 'HOLD', abs(unrealized_pnl_percent)

    def check_portfolio_health(self, positions: List[Dict], account_equity: float) -> Dict:
        """
        Check overall portfolio health
        
        Args:
            positions: List of open positions
            account_equity: Total account equity
            
        Returns:
            Dict with portfolio metrics
        """
        total_exposure = sum(
            abs(self._position_value(p, 'qty', 0) * self._position_value(p, 'avg_price', 0))
            for p in positions
        )
        total_mtm = sum(self._position_value(p, 'mtm', 0) for p in positions)
        
        exposure_percent = (total_exposure / account_equity * 100) if account_equity > 0 else 0
        drawdown_percent = (abs(total_mtm) / account_equity * 100) if account_equity > 0 and total_mtm < 0 else 0
        
        status = 'HEALTHY'
        if drawdown_percent > self.max_drawdown_percent:
            status = 'WARNING'
        if drawdown_percent > self.max_drawdown_percent * 1.5:
            status = 'CRITICAL'
        
        return {
            'status': status,
            'total_exposure': total_exposure,
            'total_mtm': total_mtm,
            'exposure_percent': exposure_percent,
            'drawdown_percent': drawdown_percent,
            'positions_count': len(positions),
            'max_drawdown_percent': self.max_drawdown_percent,
            'timestamp': datetime.now().isoformat()
        }

    def record_trade_close(self, symbol: str, side: str, quantity: int, 
                          entry_price: float, exit_price: float):
        """Record closed trade for daily loss tracking"""
        pnl = (exit_price - entry_price) * quantity if side == "BUY" else (entry_price - exit_price) * quantity
        
        self.trades_closed.append({
            'symbol': symbol,
            'side': side,
            'quantity': quantity,
            'entry_price': entry_price,
            'exit_price': exit_price,
            'pnl': pnl,
            'timestamp': datetime.now().isoformat()
        })
        
        if pnl < 0:
            self.daily_loss += abs(pnl)
        
        logger.info(f"Trade closed: {symbol} PnL={pnl:.2f}, Daily Loss={self.daily_loss:.2f}")

    def reset_daily_limits(self):
        """Reset daily limits (call after market close or new day)"""
        self.daily_loss = 0
        self.trades_today = []
        self.trades_closed = []
        logger.info("Daily limits reset")

    def get_portfolio_summary(self) -> Dict:
        """Get portfolio summary"""
        total_pnl = sum(t.get('pnl', 0) for t in self.trades_closed)
        
        return {
            'daily_loss': self.daily_loss,
            'total_pnl_today': total_pnl,
            'trades_closed_today': len(self.trades_closed),
            'daily_loss_limit': self.max_daily_loss,
            'can_trade': self.daily_loss < self.max_daily_loss,
            'timestamp': datetime.now().isoformat()
        }

