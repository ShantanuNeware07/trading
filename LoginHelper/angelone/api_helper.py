"""
Angel One API Helper - Wrapper around SmartConnect API
Provides simplified interface for order management, portfolio tracking, and market data
"""

import sys
import os
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum
import concurrent.futures
import time
import json

logger = logging.getLogger(__name__)

# Add workspace root to path for config module
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../..'))

# Import SmartConnect from installed smartapi-python package
try:
    from SmartApi import SmartConnect
except ImportError:
    raise ImportError(
        "smartapi-python package not found. "
        "Install it using: pip install smartapi-python"
    )


class OrderType(Enum):
    """Order Type Enumerations"""
    MARKET = "MARKET"
    LIMIT = "LIMIT"


class TransactionType(Enum):
    """Transaction Type Enumerations"""
    BUY = "BUY"
    SELL = "SELL"


class ProductType(Enum):
    """Product Type Enumerations"""
    MIS = "MIS"
    CNC = "CNC"
    NRML = "NRML"


class Variety(Enum):
    """Variety Enumerations"""
    NORMAL = "NORMAL"
    STOPLOSS = "STOPLOSS"
    BRACKET = "BRACKET"
    COVER = "COVER"
    OCO = "OCO"


class Exchange(Enum):
    """Exchange Enumerations"""
    NSE = "NSE"
    BSE = "BSE"
    NSEFO = "NSEFO"
    BSEFO = "BSEFO"
    NSECD = "NSECD"
    BSECD = "BSECD"


class Duration(Enum):
    """Duration Enumerations"""
    DAY = "DAY"
    IOC = "IOC"
    GTD = "GTD"


@dataclass
class Order:
    """Order Data Class"""
    buy_or_sell: str
    product_type: str
    exchange: str
    tradingsymbol: str
    symboltoken: str
    price_type: str
    quantity: int
    variety: str = "NORMAL"
    duration: str = "DAY"
    price: float = 0.0
    trigger_price: float = 0.0
    squareoff: float = 0.0
    stoploss: float = 0.0
    trailing_stop: float = 0.0
    disclosed_qty: int = 0
    tag: str = "ANGEL_ONE_API"
    order_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert order to dictionary for API call"""
        return {
            "variety": self.variety,
            "tradingsymbol": self.tradingsymbol,
            "symboltoken": self.symboltoken,
            "transactiontype": self.buy_or_sell,
            "exchange": self.exchange,
            "ordertype": self.price_type,
            "producttype": self.product_type,
            "duration": self.duration,
            "price": str(self.price),
            "squareoff": str(self.squareoff),
            "stoploss": str(self.stoploss),
            "quantity": str(self.quantity),
            "disclosedqty": str(self.disclosed_qty),
            "tag": self.tag
        }


class AngelOneApiHelper:
    """
    Angel One API Helper Class
    Wraps SmartConnect API and provides convenient methods for trading operations
    """

    def __init__(self, api_key: str = None, debug: bool = False):
        """
        Initialize Angel One API Helper
        
        Args:
            api_key: Angel One API Key
            debug: Enable debug logging
        """
        self.api_key = api_key
        self.debug = debug
        self.smart_connect = None
        self.session_token = None
        self.refresh_token = None
        self.feed_token = None
        self.client_code = None
        self.user_profile = None
        self.is_session_active = False

        logger.info(f"Initialized Angel One API Helper with API Key: {api_key}")

    def login(self, client_code: str, password: str, totp: str) -> bool:
        """
        Login to Angel One and establish session
        
        Args:
            client_code: Client Code/User ID
            password: Password
            totp: Time-based OTP from 2FA
            
        Returns:
            bool: True if login successful, False otherwise
        """
        try:
            logger.info(f"Attempting Angel One login for client: {client_code}")
            
            # Validate API key is configured
            if not self.api_key:
                error_msg = (
                    "Angel One API key is not configured. "
                    "Please add 'api_key' to angelone section in config/default.json"
                )
                logger.error(error_msg)
                return False
            
            # Initialize SmartConnect
            self.smart_connect = SmartConnect(api_key=self.api_key, debug=self.debug)
            
            # Generate session
            login_response = self.smart_connect.generateSession(client_code, password, totp)
            
            if login_response and login_response.get('status') == True:
                logger.info(f"Angel One login successful")
                
                # Store session tokens
                self.client_code = client_code
                self.session_token = login_response['data'].get('jwtToken')
                self.refresh_token = login_response['data'].get('refreshToken')
                self.feed_token = login_response['data'].get('feedToken')
                self.user_profile = login_response['data']
                self.is_session_active = True
                
                logger.info(f"Session tokens stored. User: {client_code}")
                return True
            else:
                logger.error(f"Angel One login failed: {login_response}")
                return False
                
        except Exception as e:
            logger.exception(f"Angel One login exception: {e}")
            return False

    def logout(self) -> bool:
        """
        Logout from Angel One session
        
        Returns:
            bool: True if logout successful, False otherwise
        """
        try:
            if not self.smart_connect or not self.client_code:
                logger.warning("SmartConnect not initialized or client_code not set")
                return False
            
            response = self.smart_connect.terminateSession(self.client_code)
            
            if response.get('status') == True:
                self.is_session_active = False
                logger.info(f"Angel One logout successful for user: {self.client_code}")
                return True
            else:
                logger.error(f"Angel One logout failed: {response}")
                return False
                
        except Exception as e:
            logger.exception(f"Angel One logout exception: {e}")
            return False

    def place_order(self, order: Order) -> Optional[str]:
        """
        Place an order on Angel One
        
        Args:
            order: Order object with order details
            
        Returns:
            str: Order ID if successful, None otherwise
        """
        try:
            if not self.is_session_active or not self.smart_connect:
                logger.error("Session not active. Please login first")
                return None
            
            order_params = order.to_dict()
            logger.info(f"Placing order: {order_params}")
            
            order_id = self.smart_connect.placeOrder(order_params)
            
            if order_id:
                logger.info(f"Order placed successfully. Order ID: {order_id}")
                return order_id
            else:
                logger.error(f"Failed to place order")
                return None
                
        except Exception as e:
            logger.exception(f"Order placement exception: {e}")
            return None

    def place_order_with_response(self, order: Order) -> Optional[Dict]:
        """
        Place an order and get full response
        
        Args:
            order: Order object with order details
            
        Returns:
            Dict: Full API response if successful, None otherwise
        """
        try:
            if not self.is_session_active or not self.smart_connect:
                logger.error("Session not active. Please login first")
                return None
            
            order_params = order.to_dict()
            logger.info(f"Placing order with full response: {order_params}")
            
            response = self.smart_connect.placeOrderFullResponse(order_params)
            
            if response and response.get('status') == True:
                logger.info(f"Order placed successfully: {response}")
                return response
            else:
                logger.error(f"Failed to place order: {response}")
                return None
                
        except Exception as e:
            logger.exception(f"Order placement exception: {e}")
            return None

    def modify_order(self, order: Order) -> Optional[Dict]:
        """
        Modify an existing order
        
        Args:
            order: Order object with updated details
            
        Returns:
            Dict: API response if successful, None otherwise
        """
        try:
            if not self.is_session_active or not self.smart_connect:
                logger.error("Session not active. Please login first")
                return None
            
            if not order.order_id:
                logger.error("Order ID not provided for modification")
                return None
            
            order_params = order.to_dict()
            order_params['orderid'] = order.order_id
            
            logger.info(f"Modifying order: {order.order_id}")
            
            response = self.smart_connect.modifyOrder(order_params)
            
            if response and response.get('status') == True:
                logger.info(f"Order modified successfully: {order.order_id}")
                return response
            else:
                logger.error(f"Failed to modify order: {response}")
                return None
                
        except Exception as e:
            logger.exception(f"Order modification exception: {e}")
            return None

    def cancel_order(self, order_id: str, variety: str = "NORMAL") -> Optional[Dict]:
        """
        Cancel an existing order
        
        Args:
            order_id: Order ID to cancel
            variety: Order variety
            
        Returns:
            Dict: API response if successful, None otherwise
        """
        try:
            if not self.is_session_active or not self.smart_connect:
                logger.error("Session not active. Please login first")
                return None
            
            logger.info(f"Cancelling order: {order_id}")
            
            response = self.smart_connect.cancelOrder(order_id, variety)
            
            if response and response.get('status') == True:
                logger.info(f"Order cancelled successfully: {order_id}")
                return response
            else:
                logger.error(f"Failed to cancel order: {response}")
                return None
                
        except Exception as e:
            logger.exception(f"Order cancellation exception: {e}")
            return None

    def get_order_book(self) -> Optional[List[Dict]]:
        """
        Get all orders for the current session
        
        Returns:
            List[Dict]: List of orders if successful, None otherwise
        """
        try:
            if not self.is_session_active or not self.smart_connect:
                logger.error("Session not active. Please login first")
                return None
            
            logger.info("Fetching order book")
            
            response = self.smart_connect.orderBook()
            
            if response and response.get('status') == True:
                orders = response.get('data', [])
                logger.info(f"Order book fetched. Total orders: {len(orders)}")
                return orders
            else:
                logger.error(f"Failed to fetch order book: {response}")
                return None
                
        except Exception as e:
            logger.exception(f"Order book fetch exception: {e}")
            return None

    def get_trade_book(self) -> Optional[List[Dict]]:
        """
        Get all executed trades for the current session
        
        Returns:
            List[Dict]: List of trades if successful, None otherwise
        """
        try:
            if not self.is_session_active or not self.smart_connect:
                logger.error("Session not active. Please login first")
                return None
            
            logger.info("Fetching trade book")
            
            response = self.smart_connect.tradeBook()
            
            if response and response.get('status') == True:
                trades = response.get('data', [])
                logger.info(f"Trade book fetched. Total trades: {len(trades)}")
                return trades
            else:
                logger.error(f"Failed to fetch trade book: {response}")
                return None
                
        except Exception as e:
            logger.exception(f"Trade book fetch exception: {e}")
            return None

    def get_holdings(self) -> Optional[List[Dict]]:
        """
        Get portfolio holdings
        
        Returns:
            List[Dict]: List of holdings if successful, None otherwise
        """
        try:
            if not self.is_session_active or not self.smart_connect:
                logger.error("Session not active. Please login first")
                return None
            
            logger.info("Fetching holdings")
            
            response = self.smart_connect.holding()
            
            if response and response.get('status') == True:
                holdings = response.get('data', [])
                logger.info(f"Holdings fetched. Total holdings: {len(holdings)}")
                return holdings
            else:
                logger.error(f"Failed to fetch holdings: {response}")
                return None
                
        except Exception as e:
            logger.exception(f"Holdings fetch exception: {e}")
            return None

    def get_positions(self) -> Optional[List[Dict]]:
        """
        Get open positions
        
        Returns:
            List[Dict]: List of positions if successful, None otherwise
        """
        try:
            if not self.is_session_active or not self.smart_connect:
                logger.error("Session not active. Please login first")
                return None
            
            logger.info("Fetching positions")
            
            response = self.smart_connect.position()
            
            if response and response.get('status') == True:
                positions = response.get('data', [])
                logger.info(f"Positions fetched. Total positions: {len(positions) if positions else 0}")
                return positions if positions else []
            else:
                logger.error(f"Failed to fetch positions: {response}")
                return []
                
        except Exception as e:
            logger.exception(f"Positions fetch exception: {e}")
            return []

    def get_rms_limit(self) -> Optional[Dict]:
        """
        Get RMS (Risk Management System) limit and available margin
        
        Returns:
            Dict: RMS limit details if successful, None otherwise
        """
        try:
            if not self.is_session_active or not self.smart_connect:
                logger.error("Session not active. Please login first")
                return None
            
            logger.info("Fetching RMS limit")
            
            response = self.smart_connect.rmsLimit()
            
            if response and response.get('status') == True:
                rms_data = response.get('data', {})
                logger.info(f"RMS limit fetched: {rms_data}")
                return rms_data
            else:
                logger.error(f"Failed to fetch RMS limit: {response}")
                return None
                
        except Exception as e:
            logger.exception(f"RMS limit fetch exception: {e}")
            return None

    def get_market_data(self, exchange_tokens: List[str], mode: str = "LTP") -> Optional[Dict]:
        """
        Get market data for symbols
        
        Args:
            exchange_tokens: List of exchange tokens
            mode: Market data mode (LTP/QUOTE/SNAP)
            
        Returns:
            Dict: Market data if successful, None otherwise
        """
        try:
            if not self.is_session_active or not self.smart_connect:
                logger.error("Session not active. Please login first")
                return None
            
            logger.info(f"Fetching market data for {len(exchange_tokens)} symbols")
            
            response = self.smart_connect.getMarketData(mode, exchange_tokens)
            
            if response and response.get('status') == True:
                logger.info(f"Market data fetched successfully")
                return response.get('data', {})
            else:
                logger.error(f"Failed to fetch market data: {response}")
                return None
                
        except Exception as e:
            logger.exception(f"Market data fetch exception: {e}")
            return None

    def get_candle_data(self, exchange: str, tradingsymbol: str, symboltoken: str,
                       interval: str = "ONE_MINUTE", from_date: str = None,
                       to_date: str = None) -> Optional[List[Dict]]:
        """
        Get historical candle data
        
        Args:
            exchange: Exchange (NSE/BSE)
            tradingsymbol: Trading symbol
            symboltoken: Symbol token
            interval: Candle interval (ONE_MINUTE/FIVE_MINUTE/FIFTEEN_MINUTE/HOURLY/DAILY)
            from_date: Start date (YYYY-MM-DD HH:MM:SS)
            to_date: End date (YYYY-MM-DD HH:MM:SS)
            
        Returns:
            List[Dict]: Candle data if successful, None otherwise
        """
        try:
            if not self.is_session_active or not self.smart_connect:
                logger.error("Session not active. Please login first")
                return None
            
            params = {
                "exchange": exchange,
                "tradingsymbol": tradingsymbol,
                "symboltoken": symboltoken,
                "interval": interval,
                "fromdate": from_date,
                "todate": to_date
            }
            
            # Remove None values
            params = {k: v for k, v in params.items() if v is not None}
            
            logger.info(f"Fetching candle data for {tradingsymbol}")
            
            response = self.smart_connect.getCandleData(params)
            
            if response and response.get('status') == True:
                candles = response.get('data', [])
                logger.info(f"Candle data fetched. Total candles: {len(candles) if candles else 0}")
                return candles if candles else []
            else:
                logger.error(f"Failed to fetch candle data: {response}")
                return []
                
        except Exception as e:
            logger.exception(f"Candle data fetch exception: {e}")
            return []

    def search_script(self, exchange: str, searchscrip: str) -> Optional[List[Dict]]:
        """
        Search for trading symbols
        
        Args:
            exchange: Exchange (NSE/BSE)
            searchscrip: Search string (symbol name or code)
            
        Returns:
            List[Dict]: Matching symbols if successful, None otherwise
        """
        try:
            if not self.is_session_active or not self.smart_connect:
                logger.error("Session not active. Please login first")
                return None
            
            logger.info(f"Searching for scripts: {searchscrip}")
            
            response = self.smart_connect.searchScrip(exchange, searchscrip)
            
            if response and response.get('status') == True:
                scripts = response.get('data', [])
                logger.info(f"Scripts found: {len(scripts)}")
                return scripts
            else:
                logger.error(f"Failed to search scripts: {response}")
                return None
                
        except Exception as e:
            logger.exception(f"Script search exception: {e}")
            return None

    def get_ltp_data(self, exchange: str, tradingsymbol: str, symboltoken: str) -> Optional[Dict]:
        """
        Get Last Traded Price (LTP) for a symbol
        
        Args:
            exchange: Exchange (NSE/BSE)
            tradingsymbol: Trading symbol
            symboltoken: Symbol token
            
        Returns:
            Dict: LTP data if successful, None otherwise
        """
        try:
            if not self.is_session_active or not self.smart_connect:
                logger.error("Session not active. Please login first")
                return None
            
            logger.info(f"Fetching LTP for {tradingsymbol}")
            
            response = self.smart_connect.ltpData(exchange, tradingsymbol, symboltoken)
            
            if response and response.get('status') == True:
                ltp = response.get('data', {})
                logger.info(f"LTP fetched: {ltp}")
                return ltp
            else:
                logger.error(f"Failed to fetch LTP: {response}")
                return None
                
        except Exception as e:
            logger.exception(f"LTP fetch exception: {e}")
            return None

    def get_user_profile(self) -> Optional[Dict]:
        """
        Get user profile information
        
        Returns:
            Dict: User profile if successful, None otherwise
        """
        try:
            if not self.is_session_active or not self.smart_connect:
                logger.error("Session not active. Please login first")
                return None
            
            logger.info("Fetching user profile")
            
            response = self.smart_connect.getProfile(self.refresh_token)
            
            if response and response.get('status') == True:
                profile = response.get('data', {})
                logger.info(f"User profile fetched")
                return profile
            else:
                logger.error(f"Failed to fetch user profile: {response}")
                return None
                
        except Exception as e:
            logger.exception(f"User profile fetch exception: {e}")
            return None

    def safe_place_order(self, order: Order, retries: int = 3) -> Optional[str]:
        """
        Place order with automatic retries on failure
        
        Args:
            order: Order object
            retries: Number of retries
            
        Returns:
            str: Order ID if successful, None otherwise
        """
        for attempt in range(retries):
            try:
                logger.info(f"Placing order (Attempt {attempt + 1}/{retries})")
                order_id = self.place_order(order)
                
                if order_id:
                    return order_id
                
                if attempt < retries - 1:
                    wait_time = 2 ** attempt  # Exponential backoff
                    logger.info(f"Retrying after {wait_time} seconds")
                    time.sleep(wait_time)
                    
            except Exception as e:
                logger.exception(f"Attempt {attempt + 1} failed: {e}")
                if attempt < retries - 1:
                    time.sleep(2 ** attempt)
        
        logger.error(f"Failed to place order after {retries} attempts")
        return None

    def batch_place_orders(self, orders: List[Order], max_workers: int = 5) -> Dict[str, Optional[str]]:
        """
        Place multiple orders concurrently
        
        Args:
            orders: List of Order objects
            max_workers: Maximum concurrent workers
            
        Returns:
            Dict: Mapping of order tags to order IDs
        """
        results = {}
        
        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
                futures = {
                    executor.submit(self.place_order, order): order.tag
                    for order in orders
                }
                
                for future in concurrent.futures.as_completed(futures):
                    tag = futures[future]
                    try:
                        order_id = future.result()
                        results[tag] = order_id
                        logger.info(f"Order {tag} placed with ID: {order_id}")
                    except Exception as e:
                        results[tag] = None
                        logger.exception(f"Failed to place order {tag}: {e}")
            
        except Exception as e:
            logger.exception(f"Batch order placement exception: {e}")
        
        return results

    def get_session_status(self) -> Dict[str, Any]:
        """
        Get current session status
        
        Returns:
            Dict: Session status details
        """
        return {
            "is_active": self.is_session_active,
            "client_code": self.client_code,
            "has_session_token": bool(self.session_token),
            "has_refresh_token": bool(self.refresh_token),
            "has_feed_token": bool(self.feed_token)
        }

