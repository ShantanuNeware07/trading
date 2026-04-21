"""
Angel One Broker Implementation
Connects to Angel One API for trading and market data
"""

import logging
from datetime import datetime
from typing import Optional, List, Dict, Any, Iterable

import pyotp

from LoginHelper.angelone.api_helper import AngelOneApiHelper, Order as AngelOneOrder

from .base import BrokerInterface, OrderParams, OrderResult, Position, Option, OrderStatus

logger = logging.getLogger(__name__)


class AngelOneBroker(BrokerInterface):
    """
    Angel One broker implementation.
    Uses the dedicated Angel One helper so the broker-specific system remains isolated.
    """

    INTERVAL_MAP = {
        "1m": "ONE_MINUTE",
        "5m": "FIVE_MINUTE",
        "15m": "FIFTEEN_MINUTE",
        "30m": "THIRTY_MINUTE",
        "1h": "HOURLY",
        "1d": "DAILY",
        "daily": "DAILY",
    }

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.api: Optional[AngelOneApiHelper] = None
        self.username = config.get("username")
        self.password = config.get("password")
        self.factor2 = config.get("factor2")
        self.api_key = config.get("api_key") or config.get("app_key")
        self.connected = False
        logger.info("AngelOneBroker initialized for user: %s", self.username)

    async def connect(self) -> bool:
        """Connect to Angel One API"""
        try:
            if not all([self.username, self.password, self.factor2, self.api_key]):
                logger.error("Angel One credentials are incomplete in config")
                return False

            otp = pyotp.TOTP(self.factor2).now()
            self.api = AngelOneApiHelper(api_key=self.api_key, debug=False)
            self.connected = self.api.login(self.username, self.password, otp)

            if self.connected:
                logger.info("[OK] Angel One connected: %s", self.username)
            else:
                logger.error("[ERROR] Angel One login failed for %s", self.username)
            return self.connected

        except Exception as e:
            logger.exception("Error connecting to Angel One: %s", e)
            self.connected = False
            return False

    async def disconnect(self) -> bool:
        """Disconnect from Angel One API"""
        try:
            if not self.api:
                return True

            logged_out = self.api.logout()
            self.connected = False
            if logged_out:
                logger.info("[OK] Angel One disconnected")
            return logged_out
        except Exception as e:
            logger.exception("Error disconnecting: %s", e)
            self.connected = False
            return False

    async def is_connected(self) -> bool:
        """Check connection status"""
        return bool(self.connected and self.api and self.api.is_session_active)

    async def place_order(self, order_params: OrderParams) -> OrderResult:
        """Place order on Angel One"""
        try:
            valid, error = self.validate_order_params(order_params)
            if not valid:
                return self._rejected_result(order_params, error)

            instrument = await self._resolve_instrument(
                order_params.symbol,
                order_params.exchange,
                order_params.token,
            )
            if instrument is None:
                return self._rejected_result(order_params, "Unable to resolve symbol token")

            order = AngelOneOrder(
                buy_or_sell=order_params.side,
                product_type=order_params.product_type,
                exchange=instrument["exchange"],
                tradingsymbol=instrument["symbol"],
                symboltoken=instrument["token"],
                price_type=self._normalize_order_type(order_params.order_type),
                quantity=order_params.quantity,
                variety="NORMAL",
                duration=order_params.validity,
                price=order_params.price,
                trigger_price=order_params.trigger_price,
                tag=order_params.tag,
            )

            order_id = self.api.place_order(order) if self.api else None
            if order_id:
                logger.info(
                    "Order placed: %s - %s %s %s",
                    order_id,
                    instrument["symbol"],
                    order_params.side,
                    order_params.quantity,
                )
                return OrderResult(
                    order_id=str(order_id),
                    symbol=instrument["symbol"],
                    side=order_params.side,
                    quantity=order_params.quantity,
                    price=order_params.price,
                    status=OrderStatus.OPEN.value,
                    message="Order placed successfully",
                )

            return self._rejected_result(order_params, "Angel One order rejected")

        except Exception as e:
            logger.exception("Exception placing order: %s", e)
            return self._rejected_result(order_params, str(e))

    async def cancel_order(self, order_id: str) -> OrderResult:
        """Cancel order on Angel One"""
        try:
            response = self.api.cancel_order(order_id) if self.api else None
            if response:
                logger.info("Order cancelled: %s", order_id)
                return OrderResult(
                    order_id=order_id,
                    symbol="",
                    side="",
                    quantity=0,
                    price=0,
                    status=OrderStatus.CANCELLED.value,
                    message="Order cancelled successfully",
                )
            return OrderResult(
                order_id=order_id,
                symbol="",
                side="",
                quantity=0,
                price=0,
                status=OrderStatus.REJECTED.value,
                message="Cancel order failed",
            )
        except Exception as e:
            logger.exception("Exception cancelling order: %s", e)
            return OrderResult(
                order_id=order_id,
                symbol="",
                side="",
                quantity=0,
                price=0,
                status=OrderStatus.REJECTED.value,
                message=str(e),
            )

    async def modify_order(self, order_id: str, **kwargs) -> OrderResult:
        """Modify order on Angel One"""
        try:
            if not self.api or not self.api.smart_connect:
                raise RuntimeError("Angel One session not active")

            payload = {"orderid": order_id, **kwargs}
            response = self.api.smart_connect.modifyOrder(payload)

            if response and response.get("status") is True:
                logger.info("Order modified: %s", order_id)
                return OrderResult(
                    order_id=order_id,
                    symbol=kwargs.get("tradingsymbol", ""),
                    side=kwargs.get("transactiontype", ""),
                    quantity=int(kwargs.get("quantity", 0)),
                    price=float(kwargs.get("price", 0) or 0),
                    status=OrderStatus.OPEN.value,
                    message="Order modified successfully",
                )

            return OrderResult(
                order_id=order_id,
                symbol=kwargs.get("tradingsymbol", ""),
                side=kwargs.get("transactiontype", ""),
                quantity=int(kwargs.get("quantity", 0)),
                price=float(kwargs.get("price", 0) or 0),
                status=OrderStatus.REJECTED.value,
                message=(response or {}).get("message", "Modify order failed"),
            )
        except Exception as e:
            logger.exception("Exception modifying order: %s", e)
            return OrderResult(
                order_id=order_id,
                symbol=kwargs.get("tradingsymbol", ""),
                side=kwargs.get("transactiontype", ""),
                quantity=int(kwargs.get("quantity", 0)),
                price=float(kwargs.get("price", 0) or 0),
                status=OrderStatus.REJECTED.value,
                message=str(e),
            )

    async def get_orders(self) -> List[Dict]:
        """Get all active orders from Angel One"""
        try:
            return self.api.get_order_book() if self.api else []
        except Exception as e:
            logger.exception("Error getting orders: %s", e)
            return []

    async def get_position(self, symbol: str, exchange: str) -> Optional[Position]:
        """Get position for a symbol"""
        try:
            positions = await self.get_positions()
            for pos in positions:
                if pos.symbol == symbol and pos.exchange == exchange:
                    return pos
            return None
        except Exception as e:
            logger.exception("Error getting position: %s", e)
            return None

    async def get_positions(self) -> List[Position]:
        """Get all positions"""
        try:
            raw_positions = self.api.get_positions() if self.api else []
            return [self._normalize_position(pos) for pos in raw_positions or []]
        except Exception as e:
            logger.exception("Error getting positions: %s", e)
            return []

    async def get_holdings(self) -> List[Dict]:
        """Get holdings (delivery positions)"""
        try:
            return self.api.get_holdings() if self.api else []
        except Exception as e:
            logger.exception("Error getting holdings: %s", e)
            return []

    async def get_ltp(self, symbol: str, exchange: str, token: Optional[str] = None) -> float:
        """Get last traded price"""
        try:
            instrument = await self._resolve_instrument(symbol, exchange, token)
            if instrument is None or not self.api:
                return 0.0

            response = self.api.get_ltp_data(
                instrument["exchange"],
                instrument["symbol"],
                instrument["token"],
            )
            if response:
                return float(response.get("ltp", 0) or 0)
            return 0.0
        except Exception as e:
            logger.exception("Error getting LTP: %s", e)
            return 0.0

    async def get_option_chain(
        self,
        symbol: str,
        exchange: Optional[str] = None,
        expiry: Optional[str] = None,
    ) -> List[Option]:
        """Get option chain for symbol"""
        logger.info(
            "Option chain is not implemented yet for Angel One broker: %s %s %s",
            symbol,
            exchange,
            expiry,
        )
        return []

    async def get_historical_data(
        self,
        symbol: str,
        exchange: str,
        interval: str,
        start_date,
        end_date,
        token: Optional[str] = None,
    ) -> Optional[List[Dict]]:
        """Get historical OHLCV data"""
        try:
            instrument = await self._resolve_instrument(symbol, exchange, token)
            if instrument is None or not self.api:
                return []

            candle_data = self.api.get_candle_data(
                exchange=instrument["exchange"],
                tradingsymbol=instrument["symbol"],
                symboltoken=instrument["token"],
                interval=self._normalize_interval(interval),
                from_date=self._format_datetime(start_date),
                to_date=self._format_datetime(end_date),
            )
            return self._normalize_candles(
                candle_data or [],
                instrument["symbol"],
                instrument["exchange"],
                instrument["token"],
            )
        except Exception as e:
            logger.exception("Error getting historical data: %s", e)
            return None

    async def search_symbol(self, symbol: str, exchange: str) -> Optional[Dict]:
        """Search for symbol"""
        try:
            results = self.api.search_script(exchange, symbol) if self.api else None
            if not results:
                return None

            exact = next(
                (
                    item
                    for item in results
                    if str(item.get("tradingsymbol", "")).upper() == symbol.upper()
                    or str(item.get("symbol", "")).upper() == symbol.upper()
                ),
                None,
            )
            selected = exact or results[0]
            token = selected.get("symboltoken") or selected.get("token")
            resolved_symbol = (
                selected.get("tradingsymbol")
                or selected.get("symbol")
                or symbol
            )
            if not token:
                return None
            return {
                "symbol": resolved_symbol,
                "exchange": exchange,
                "token": str(token),
            }
        except Exception as e:
            logger.exception("Error searching symbol: %s", e)
            return None

    async def get_market_sentiment(self) -> Dict:
        """Get market sentiment/indices"""
        try:
            nifty_ltp = await self.get_ltp("NIFTY50", "NSE", "99926000")
            return {
                "nifty": nifty_ltp,
                "market_open": True,
            }
        except Exception as e:
            logger.exception("Error getting sentiment: %s", e)
            return {}

    def _normalize_order_type(self, order_type: str) -> str:
        """Map shared order types to Angel One order type names"""
        normalized = (order_type or "MARKET").upper()
        if normalized in {"MARKET", "LIMIT"}:
            return normalized
        if normalized in {"STOP_LOSS", "STOPLOSS"}:
            return "STOPLOSS"
        if normalized in {"STOP_LOSS_LIMIT", "SL_LIMIT"}:
            return "STOPLOSS_LIMIT"
        return normalized

    def _normalize_interval(self, interval: str) -> str:
        """Map shared interval names to Angel One interval names"""
        normalized = (interval or "1m").lower()
        return self.INTERVAL_MAP.get(normalized, interval)

    def _format_datetime(self, value) -> str:
        """Format datetime-like inputs for Angel One"""
        if isinstance(value, datetime):
            return value.strftime("%Y-%m-%d %H:%M:%S")
        return str(value)

    async def _resolve_instrument(
        self,
        symbol: str,
        exchange: str,
        token: Optional[str] = None,
    ) -> Optional[Dict[str, str]]:
        """Resolve symbol/token pair if the token is not already known"""
        if token:
            return {
                "symbol": symbol,
                "exchange": exchange,
                "token": str(token),
            }
        return await self.search_symbol(symbol, exchange)

    def _normalize_position(self, pos: Dict[str, Any]) -> Position:
        """Normalize Angel One position payload into the shared Position model"""
        return Position(
            symbol=pos.get("tradingsymbol", ""),
            exchange=pos.get("exchange", ""),
            token=str(pos.get("symboltoken", "")),
            qty=int(float(pos.get("netqty", 0) or 0)),
            buy_qty=int(float(pos.get("buyqty", 0) or 0)),
            sell_qty=int(float(pos.get("sellqty", 0) or 0)),
            avg_price=float(pos.get("netavgprc", 0) or 0),
            ltp=float(pos.get("ltp", 0) or 0),
            mtm=float(pos.get("mtm", 0) or 0),
            pnl=float(pos.get("pnl", pos.get("realised", 0)) or 0),
            pnl_percent=float(pos.get("pnlperc", 0) or 0),
        )

    def _normalize_candles(
        self,
        candles: Iterable[Any],
        symbol: str,
        exchange: str,
        token: str,
    ) -> List[Dict[str, Any]]:
        """Normalize Angel One candle payloads into a shared dict structure"""
        normalized = []

        for row in candles:
            try:
                if isinstance(row, dict):
                    timestamp = row.get("date") or row.get("datetime") or row.get("time")
                    open_price = row.get("open")
                    high_price = row.get("high")
                    low_price = row.get("low")
                    close_price = row.get("close")
                    volume = row.get("volume", 0)
                else:
                    timestamp, open_price, high_price, low_price, close_price, volume = row[:6]

                normalized.append(
                    {
                        "timestamp": str(timestamp),
                        "open": float(open_price),
                        "high": float(high_price),
                        "low": float(low_price),
                        "close": float(close_price),
                        "volume": int(float(volume or 0)),
                        "symbol": symbol,
                        "exchange": exchange,
                        "token": token,
                    }
                )
            except Exception as exc:
                logger.debug("Skipping malformed Angel One candle %s: %s", row, exc)

        return normalized

    def _rejected_result(self, params: OrderParams, message: str) -> OrderResult:
        """Build a rejected order result"""
        return OrderResult(
            order_id="",
            symbol=params.symbol,
            side=params.side,
            quantity=params.quantity,
            price=params.price,
            status=OrderStatus.REJECTED.value,
            message=message,
        )
