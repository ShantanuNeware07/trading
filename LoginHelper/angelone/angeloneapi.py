"""
Angel One API - High-level trading interface
Provides convenient methods for common trading operations
"""

import sys
import os
import logging
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum

# Add workspace root to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../'))

from .LoginHelper import get_api_instance, login as login_user, logout as logout_user, is_logged_in
from .api_helper import Order

logger = logging.getLogger(__name__)


class OrderStatus(Enum):
    """Order Status Types"""
    PENDING = "PENDING"
    COMPLETE = "COMPLETE"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"
    TRANSIT = "TRANSIT"


class TradeStatus(Enum):
    """Trade Status Types"""
    EXECUTED = "EXECUTED"
    PENDING = "PENDING"
    REJECTED = "REJECTED"


class AngelOneAPI:
    """
    High-level Angel One Trading API
    Provides simplified interface for trading operations
    """

    def __init__(self, auto_login: bool = False):
        """
        Initialize Angel One API
        
        Args:
            auto_login: Automatically login on initialization
        """
        self.api_helper = get_api_helper()
        
        if auto_login:
            if not self.is_logged_in():
                self.login()

    def login(self, user_id: Optional[str] = None, password: Optional[str] = None,
              factor2: Optional[str] = None) -> bool:
        """
        Login to Angel One
        
        Args:
            user_id: User ID (optional, uses config if not provided)
            password: Password (optional, uses config if not provided)
            factor2: TOTP Secret (optional, uses config if not provided)
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            return login_user(user_id, password, factor2)
        except Exception as e:
            logger.exception(f"Login exception: {e}")
            return False

    def logout(self) -> bool:
        """
        Logout from Angel One
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            return logout_user()
        except Exception as e:
            logger.exception(f"Logout exception: {e}")
            return False

    def is_logged_in(self) -> bool:
        """
        Check if currently logged in
        
        Returns:
            bool: True if logged in, False otherwise
        """
        return is_logged_in()

    def place_buy_order(self, tradingsymbol: str, symboltoken: str, exchange: str,
                       quantity: int, price: float = 0.0, product_type: str = "MIS",
                       order_type: str = "LIMIT", variety: str = "NORMAL",
                       tag: str = "BUY") -> Optional[str]:
        """
        Place a BUY order
        
        Args:
            tradingsymbol: Trading symbol (e.g., "SBIN-EQ")
            symboltoken: Symbol token
            exchange: Exchange (NSE/BSE)
            quantity: Order quantity
            price: Order price (0 for market order)
            product_type: Product type (MIS/CNC/NRML)
            order_type: Order type (LIMIT/MARKET)
            variety: Order variety (NORMAL/STOPLOSS/etc)
            tag: Order tag for reference
            
        Returns:
            str: Order ID if successful, None otherwise
        """
        try:
            if not self.is_logged_in():
                logger.error("Not logged in")
                return None
            
            order = Order(
                buy_or_sell="BUY",
                product_type=product_type,
                exchange=exchange,
                tradingsymbol=tradingsymbol,
                symboltoken=symboltoken,
                price_type=order_type,
                quantity=quantity,
                price=price,
                variety=variety,
                tag=tag
            )
            
            logger.info(f"Placing BUY order for {tradingsymbol}, Qty: {quantity}, Price: {price}")
            order_id = self.api_helper.place_order(order)
            
            if order_id:
                logger.info(f"BUY order placed successfully. Order ID: {order_id}")
                return order_id
            else:
                logger.error(f"Failed to place BUY order")
                return None
                
        except Exception as e:
            logger.exception(f"Place BUY order exception: {e}")
            return None

    def place_sell_order(self, tradingsymbol: str, symboltoken: str, exchange: str,
                        quantity: int, price: float = 0.0, product_type: str = "MIS",
                        order_type: str = "LIMIT", variety: str = "NORMAL",
                        tag: str = "SELL") -> Optional[str]:
        """
        Place a SELL order
        
        Args:
            tradingsymbol: Trading symbol
            symboltoken: Symbol token
            exchange: Exchange (NSE/BSE)
            quantity: Order quantity
            price: Order price (0 for market order)
            product_type: Product type (MIS/CNC/NRML)
            order_type: Order type (LIMIT/MARKET)
            variety: Order variety
            tag: Order tag for reference
            
        Returns:
            str: Order ID if successful, None otherwise
        """
        try:
            if not self.is_logged_in():
                logger.error("Not logged in")
                return None
            
            order = Order(
                buy_or_sell="SELL",
                product_type=product_type,
                exchange=exchange,
                tradingsymbol=tradingsymbol,
                symboltoken=symboltoken,
                price_type=order_type,
                quantity=quantity,
                price=price,
                variety=variety,
                tag=tag
            )
            
            logger.info(f"Placing SELL order for {tradingsymbol}, Qty: {quantity}, Price: {price}")
            order_id = self.api_helper.place_order(order)
            
            if order_id:
                logger.info(f"SELL order placed successfully. Order ID: {order_id}")
                return order_id
            else:
                logger.error(f"Failed to place SELL order")
                return None
                
        except Exception as e:
            logger.exception(f"Place SELL order exception: {e}")
            return None

    def place_limit_order(self, side: str, tradingsymbol: str, symboltoken: str,
                         exchange: str, quantity: int, price: float,
                         product_type: str = "MIS", tag: str = "LIMIT") -> Optional[str]:
        """
        Place a LIMIT order
        
        Args:
            side: BUY or SELL
            tradingsymbol: Trading symbol
            symboltoken: Symbol token
            exchange: Exchange
            quantity: Quantity
            price: Limit price
            product_type: Product type
            tag: Order tag
            
        Returns:
            str: Order ID if successful, None otherwise
        """
        return self.place_buy_order(tradingsymbol, symboltoken, exchange, quantity, price,
                                    product_type, "LIMIT", tag=tag) if side == "BUY" \
               else self.place_sell_order(tradingsymbol, symboltoken, exchange, quantity, price,
                                          product_type, "LIMIT", tag=tag)

    def place_market_order(self, side: str, tradingsymbol: str, symboltoken: str,
                          exchange: str, quantity: int, product_type: str = "MIS",
                          tag: str = "MARKET") -> Optional[str]:
        """
        Place a MARKET order
        
        Args:
            side: BUY or SELL
            tradingsymbol: Trading symbol
            symboltoken: Symbol token
            exchange: Exchange
            quantity: Quantity
            product_type: Product type
            tag: Order tag
            
        Returns:
            str: Order ID if successful, None otherwise
        """
        return self.place_buy_order(tradingsymbol, symboltoken, exchange, quantity, 0,
                                    product_type, "MARKET", tag=tag) if side == "BUY" \
               else self.place_sell_order(tradingsymbol, symboltoken, exchange, quantity, 0,
                                          product_type, "MARKET", tag=tag)

    def modify_order(self, order_id: str, tradingsymbol: str, symboltoken: str,
                    exchange: str, quantity: int, price: float,
                    product_type: str = "MIS", order_type: str = "LIMIT") -> Optional[Dict]:
        """
        Modify an existing order
        
        Args:
            order_id: Order ID to modify
            tradingsymbol: Trading symbol
            symboltoken: Symbol token
            exchange: Exchange
            quantity: New quantity
            price: New price
            product_type: Product type
            order_type: Order type
            
        Returns:
            Dict: Response if successful, None otherwise
        """
        try:
            if not self.is_logged_in():
                logger.error("Not logged in")
                return None
            
            order = Order(
                buy_or_sell="BUY",  # Dummy value
                product_type=product_type,
                exchange=exchange,
                tradingsymbol=tradingsymbol,
                symboltoken=symboltoken,
                price_type=order_type,
                quantity=quantity,
                price=price,
                order_id=order_id
            )
            
            logger.info(f"Modifying order {order_id}")
            response = self.api_helper.modify_order(order)
            
            if response:
                logger.info(f"Order modified successfully")
                return response
            else:
                logger.error(f"Failed to modify order")
                return None
                
        except Exception as e:
            logger.exception(f"Modify order exception: {e}")
            return None

    def cancel_order(self, order_id: str, variety: str = "NORMAL") -> Optional[Dict]:
        """
        Cancel an existing order
        
        Args:
            order_id: Order ID to cancel
            variety: Order variety
            
        Returns:
            Dict: Response if successful, None otherwise
        """
        try:
            if not self.is_logged_in():
                logger.error("Not logged in")
                return None
            
            logger.info(f"Cancelling order {order_id}")
            response = self.api_helper.cancel_order(order_id, variety)
            
            if response:
                logger.info(f"Order cancelled successfully")
                return response
            else:
                logger.error(f"Failed to cancel order")
                return None
                
        except Exception as e:
            logger.exception(f"Cancel order exception: {e}")
            return None

    def get_order_book(self) -> Optional[List[Dict]]:
        """
        Get all orders
        
        Returns:
            List[Dict]: List of orders, None if error
        """
        try:
            if not self.is_logged_in():
                logger.error("Not logged in")
                return None
            
            logger.info("Fetching order book")
            orders = self.api_helper.get_order_book()
            
            if orders is not None:
                logger.info(f"Order book fetched: {len(orders)} orders")
                return orders
            else:
                logger.error("Failed to fetch order book")
                return None
                
        except Exception as e:
            logger.exception(f"Get order book exception: {e}")
            return None

    def get_trade_book(self) -> Optional[List[Dict]]:
        """
        Get all executed trades
        
        Returns:
            List[Dict]: List of trades, None if error
        """
        try:
            if not self.is_logged_in():
                logger.error("Not logged in")
                return None
            
            logger.info("Fetching trade book")
            trades = self.api_helper.get_trade_book()
            
            if trades is not None:
                logger.info(f"Trade book fetched: {len(trades)} trades")
                return trades
            else:
                logger.error("Failed to fetch trade book")
                return None
                
        except Exception as e:
            logger.exception(f"Get trade book exception: {e}")
            return None

    def get_holdings(self) -> Optional[List[Dict]]:
        """
        Get portfolio holdings
        
        Returns:
            List[Dict]: List of holdings, None if error
        """
        try:
            if not self.is_logged_in():
                logger.error("Not logged in")
                return None
            
            logger.info("Fetching holdings")
            holdings = self.api_helper.get_holdings()
            
            if holdings is not None:
                logger.info(f"Holdings fetched: {len(holdings)} holdings")
                return holdings
            else:
                logger.error("Failed to fetch holdings")
                return None
                
        except Exception as e:
            logger.exception(f"Get holdings exception: {e}")
            return None

    def get_positions(self) -> Optional[List[Dict]]:
        """
        Get open positions
        
        Returns:
            List[Dict]: List of positions, None if error
        """
        try:
            if not self.is_logged_in():
                logger.error("Not logged in")
                return None
            
            logger.info("Fetching positions")
            positions = self.api_helper.get_positions()
            
            if positions is not None:
                logger.info(f"Positions fetched: {len(positions)} positions")
                return positions
            else:
                logger.error("Failed to fetch positions")
                return None
                
        except Exception as e:
            logger.exception(f"Get positions exception: {e}")
            return None

    def get_holdings_value(self) -> Tuple[Optional[float], Optional[float]]:
        """
        Calculate total holdings value and current market value
        
        Returns:
            Tuple: (total_qty, total_value) or (None, None) if error
        """
        try:
            if not self.is_logged_in():
                logger.error("Not logged in")
                return None, None
            
            holdings = self.get_holdings()
            if not holdings:
                return None, None
            
            total_qty = 0
            total_value = 0.0
            
            for holding in holdings:
                qty = float(holding.get('quantity', 0))
                value = float(holding.get('currentvalue', 0))
                total_qty += qty
                total_value += value
            
            logger.info(f"Holdings Value: Qty={total_qty}, Value={total_value}")
            return total_qty, total_value
            
        except Exception as e:
            logger.exception(f"Calculate holdings value exception: {e}")
            return None, None

    def get_available_margin(self) -> Optional[float]:
        """
        Get available trading margin
        
        Returns:
            float: Available margin amount, None if error
        """
        try:
            if not self.is_logged_in():
                logger.error("Not logged in")
                return None
            
            rms_limit = self.api_helper.get_rms_limit()
            if rms_limit:
                margin = float(rms_limit.get('availablemargin', 0))
                logger.info(f"Available Margin: {margin}")
                return margin
            else:
                logger.error("Failed to get RMS limit")
                return None
                
        except Exception as e:
            logger.exception(f"Get available margin exception: {e}")
            return None

    def get_market_data(self, exchange_tokens: List[str]) -> Optional[Dict]:
        """
        Get market data for symbols
        
        Args:
            exchange_tokens: List of exchange tokens
            
        Returns:
            Dict: Market data, None if error
        """
        try:
            if not self.is_logged_in():
                logger.error("Not logged in")
                return None
            
            logger.info(f"Fetching market data for {len(exchange_tokens)} symbols")
            market_data = self.api_helper.get_market_data(exchange_tokens)
            
            if market_data:
                logger.info(f"Market data fetched successfully")
                return market_data
            else:
                logger.error("Failed to fetch market data")
                return None
                
        except Exception as e:
            logger.exception(f"Get market data exception: {e}")
            return None

    def get_ltp(self, exchange: str, tradingsymbol: str, symboltoken: str) -> Optional[float]:
        """
        Get Last Traded Price for a symbol
        
        Args:
            exchange: Exchange
            tradingsymbol: Trading symbol
            symboltoken: Symbol token
            
        Returns:
            float: LTP value, None if error
        """
        try:
            if not self.is_logged_in():
                logger.error("Not logged in")
                return None
            
            ltp_data = self.api_helper.get_ltp_data(exchange, tradingsymbol, symboltoken)
            
            if ltp_data:
                ltp = float(ltp_data.get('ltp', 0))
                logger.info(f"LTP for {tradingsymbol}: {ltp}")
                return ltp
            else:
                logger.error(f"Failed to get LTP for {tradingsymbol}")
                return None
                
        except Exception as e:
            logger.exception(f"Get LTP exception: {e}")
            return None

    def search_symbol(self, exchange: str, search_string: str) -> Optional[List[Dict]]:
        """
        Search for trading symbols
        
        Args:
            exchange: Exchange (NSE/BSE)
            search_string: Search string
            
        Returns:
            List[Dict]: Matching symbols, None if error
        """
        try:
            if not self.is_logged_in():
                logger.error("Not logged in")
                return None
            
            logger.info(f"Searching for '{search_string}' in {exchange}")
            scripts = self.api_helper.search_script(exchange, search_string)
            
            if scripts:
                logger.info(f"Found {len(scripts)} matching symbols")
                return scripts
            else:
                logger.error(f"No symbols found for '{search_string}'")
                return None
                
        except Exception as e:
            logger.exception(f"Search symbol exception: {e}")
            return None

    def get_candle_data(self, exchange: str, tradingsymbol: str, symboltoken: str,
                       interval: str = "ONE_MINUTE", from_date: str = None,
                       to_date: str = None) -> Optional[List[Dict]]:
        """
        Get historical candle data
        
        Args:
            exchange: Exchange
            tradingsymbol: Trading symbol
            symboltoken: Symbol token
            interval: Candle interval
            from_date: Start date (YYYY-MM-DD HH:MM:SS)
            to_date: End date (YYYY-MM-DD HH:MM:SS)
            
        Returns:
            List[Dict]: Candle data, None if error
        """
        try:
            if not self.is_logged_in():
                logger.error("Not logged in")
                return None
            
            logger.info(f"Fetching {interval} candles for {tradingsymbol}")
            candles = self.api_helper.get_candle_data(exchange, tradingsymbol, symboltoken,
                                                      interval, from_date, to_date)
            
            if candles:
                logger.info(f"Fetched {len(candles)} candles")
                return candles
            else:
                logger.error(f"Failed to fetch candle data")
                return None
                
        except Exception as e:
            logger.exception(f"Get candle data exception: {e}")
            return None

    def get_session_status(self) -> Dict[str, Any]:
        """
        Get session status
        
        Returns:
            Dict: Session status information
        """
        return self.api_helper.get_session_status()


# Convenience functions
def quick_login(user_id: Optional[str] = None, password: Optional[str] = None,
                factor2: Optional[str] = None) -> Optional['AngelOneAPI']:
    """
    Quick login and get API instance
    
    Args:
        user_id: User ID (optional)
        password: Password (optional)
        factor2: TOTP Secret (optional)
        
    Returns:
        AngelOneAPI: API instance if successful, None otherwise
    """
    try:
        api = AngelOneAPI()
        if api.login(user_id, password, factor2):
            return api
        else:
            return None
    except Exception as e:
        logger.exception(f"Quick login exception: {e}")
        return None


if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Test API
    print("\n" + "="*60)
    print("Angel One API Test")
    print("="*60 + "\n")
    
    # Test quick login
    api = quick_login()
    
    if api:
        print("✓ Login successful\n")
        
        # Get session status
        status = api.get_session_status()
        print(f"Session Status: {status}\n")
        
        # Get available margin
        print("Fetching available margin...")
        margin = api.get_available_margin()
        if margin:
            print(f"Available Margin: ₹{margin:,.2f}\n")
        
        # Search a symbol
        print("Searching for 'SBIN' in NSE...")
        scripts = api.search_symbol("NSE", "SBIN")
        if scripts:
            print(f"Found {len(scripts)} symbols")
            if len(scripts) > 0:
                print(f"First result: {scripts[0]}\n")
        
        # Logout
        print("Attempting logout...")
        if api.logout():
            print("✓ Logout successful")
        else:
            print("✗ Logout failed")
    else:
        print("✗ Login failed")

