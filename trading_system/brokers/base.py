"""
Broker Abstraction Base Class
All brokers (Shoonya, AngelOne, etc.) implement this interface
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple, Union
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class OrderSide(Enum):
    """Order side enumeration"""
    BUY = "BUY"
    SELL = "SELL"


class OrderType(Enum):
    """Order type enumeration"""
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP_LOSS = "STOP_LOSS"
    STOP_LOSS_LIMIT = "STOP_LOSS_LIMIT"


class OrderStatus(Enum):
    """Order status enumeration"""
    PENDING = "PENDING"
    OPEN = "OPEN"
    PARTIAL = "PARTIAL"
    COMPLETED = "COMPLETED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"


@dataclass
class OrderParams:
    """Standardized order parameters"""
    symbol: str
    exchange: str
    token: str
    side: str  # BUY/SELL
    order_type: str  # MARKET/LIMIT/STOP_LOSS
    price: float = 0.0
    trigger_price: float = 0.0
    quantity: int = 1
    product_type: str = "MIS"  # MIS/CNC
    validity: str = "DAY"  # DAY/IOC/GTD
    disclosed_qty: int = 0
    tag: str = "TRADING_SYSTEM"

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'symbol': self.symbol,
            'exchange': self.exchange,
            'token': self.token,
            'side': self.side,
            'order_type': self.order_type,
            'price': self.price,
            'trigger_price': self.trigger_price,
            'quantity': self.quantity,
            'product_type': self.product_type,
            'validity': self.validity,
            'disclosed_qty': self.disclosed_qty,
            'tag': self.tag,
        }


@dataclass
class OrderResult:
    """Order execution result"""
    order_id: str
    symbol: str
    side: str
    quantity: int
    price: float
    status: str
    message: str = ""
    timestamp: Optional[str] = None
    commission: float = 0.0

    def is_success(self) -> bool:
        """Check if order was successful"""
        return self.status in ["OPEN", "COMPLETED", "PARTIAL"]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'order_id': self.order_id,
            'symbol': self.symbol,
            'side': self.side,
            'quantity': self.quantity,
            'price': self.price,
            'status': self.status,
            'message': self.message,
            'timestamp': self.timestamp,
            'commission': self.commission,
        }


@dataclass
class Position:
    """Position data"""
    symbol: str
    exchange: str
    token: str
    qty: int
    buy_qty: int
    sell_qty: int
    avg_price: float
    ltp: float
    mtm: float  # Mark-to-market
    pnl: float
    pnl_percent: float

    def is_long(self) -> bool:
        """Check if position is long"""
        return self.qty > 0

    def is_short(self) -> bool:
        """Check if position is short"""
        return self.qty < 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'symbol': self.symbol,
            'exchange': self.exchange,
            'token': self.token,
            'qty': self.qty,
            'buy_qty': self.buy_qty,
            'sell_qty': self.sell_qty,
            'avg_price': self.avg_price,
            'ltp': self.ltp,
            'mtm': self.mtm,
            'pnl': self.pnl,
            'pnl_percent': self.pnl_percent,
        }


@dataclass
class Instrument:
    """Resolved instrument metadata used across broker systems"""
    symbol: str
    exchange: str
    token: str
    broker_symbol: Optional[str] = None
    lot_size: int = 1
    tick_size: float = 0.05

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'symbol': self.symbol,
            'exchange': self.exchange,
            'token': self.token,
            'broker_symbol': self.broker_symbol or self.symbol,
            'lot_size': self.lot_size,
            'tick_size': self.tick_size,
        }


@dataclass
class Option:
    """Option chain data"""
    symbol: str
    exchange: str
    strike: float
    expiry: str
    call_token: str
    call_bid: float
    call_ask: float
    call_last: float
    put_token: str
    put_bid: float
    put_ask: float
    put_last: float
    call_iv: float = 0.0
    put_iv: float = 0.0
    call_oi: int = 0
    put_oi: int = 0


class BrokerInterface(ABC):
    """
    Abstract base class for all broker implementations
    Each broker must implement all these methods
    """

    @abstractmethod
    async def connect(self) -> bool:
        """Connect to broker API"""
        pass

    @abstractmethod
    async def disconnect(self) -> bool:
        """Disconnect from broker API"""
        pass

    @abstractmethod
    async def is_connected(self) -> bool:
        """Check if connected"""
        pass

    @abstractmethod
    async def place_order(self, order_params: OrderParams) -> OrderResult:
        """Place an order"""
        pass

    @abstractmethod
    async def cancel_order(self, order_id: str) -> OrderResult:
        """Cancel an order"""
        pass

    @abstractmethod
    async def modify_order(self, order_id: str, **kwargs) -> OrderResult:
        """Modify an order"""
        pass

    @abstractmethod
    async def get_orders(self) -> List[Dict]:
        """Get all active orders"""
        pass

    @abstractmethod
    async def get_position(self, symbol: str, exchange: str) -> Optional[Position]:
        """Get position for a symbol"""
        pass

    @abstractmethod
    async def get_positions(self) -> List[Position]:
        """Get all positions"""
        pass

    @abstractmethod
    async def get_holdings(self) -> List[Dict]:
        """Get holdings (stock position in delivery)"""
        pass

    @abstractmethod
    async def get_ltp(self, symbol: str, exchange: str, token: Optional[str] = None) -> float:
        """Get last traded price"""
        pass

    @abstractmethod
    async def get_option_chain(self,
                               symbol: str,
                               exchange: Optional[str] = None,
                               expiry: Optional[str] = None) -> List[Option]:
        """Get option chain for a symbol"""
        pass

    @abstractmethod
    async def get_historical_data(self,
                                  symbol: str,
                                  exchange: str,
                                  interval: str,
                                  start_date: Union[str, datetime],
                                  end_date: Union[str, datetime],
                                  token: Optional[str] = None) -> Optional[List[Dict]]:
        """Get historical OHLCV data"""
        pass

    @abstractmethod
    async def search_symbol(self, symbol: str, exchange: str) -> Optional[Dict]:
        """Search for symbol and return token"""
        pass

    @abstractmethod
    async def get_market_sentiment(self) -> Dict:
        """Get market sentiment (indices, market status, etc)"""
        pass

    def validate_order_params(self, params: OrderParams) -> Tuple[bool, str]:
        """
        Validate order parameters
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not params.symbol:
            return False, "Symbol is required"
        if not params.exchange:
            return False, "Exchange is required"
        if params.quantity <= 0:
            return False, "Quantity must be positive"
        if params.price < 0:
            return False, "Price cannot be negative"
        return True, ""

