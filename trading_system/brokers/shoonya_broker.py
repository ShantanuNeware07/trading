"""
Shoonya Broker Implementation
Connects to Shoonya API for trading and market data
"""

import logging
import time
from datetime import datetime
from typing import Optional, List, Dict, Any

import pyotp

from LoginHelper.Shoonya.api_helper import ShoonyaApiPy, Order as ShoonyaOrder

from .base import BrokerInterface, OrderParams, OrderResult, Position, Option, OrderStatus

logger = logging.getLogger(__name__)


class ShoonyaBroker(BrokerInterface):
    """
    Shoonya broker implementation.
    Uses the dedicated Shoonya helper so the broker-specific flow stays isolated.
    """

    INTERVAL_MAP = {
        "1m": "1",
        "3m": "3",
        "5m": "5",
        "10m": "10",
        "15m": "15",
        "30m": "30",
        "1h": "60",
        "1d": "1d",
        "daily": "1d",
    }

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.api: Optional[ShoonyaApiPy] = None
        self.user_id = config.get("user_id") or config.get("userid")
        self.password = config.get("password")
        self.factor2 = config.get("factor2") or config.get("twoFA")
        self.app_key = config.get("app_key") or config.get("api_secret")
        self.vendor_code = config.get("vendor_code")
        self.imei = config.get("imei", "abc1234")
        self.connected = False
        logger.info("ShoonyaBroker initialized for user: %s", self.user_id)

    async def connect(self) -> bool:
        """Connect to Shoonya API"""
        try:
            if not all([self.user_id, self.password, self.factor2, self.vendor_code, self.app_key]):
                logger.error("Shoonya credentials are incomplete in config")
                return False

            otp = pyotp.TOTP(self.factor2).now()
            self.api = ShoonyaApiPy()
            login_response = self.api.login(
                userid=self.user_id,
                password=self.password,
                twoFA=otp,
                vendor_code=self.vendor_code,
                api_secret=self.app_key,
                imei=self.imei,
            )

            if login_response and login_response.get("stat") == "Ok":
                user_token = login_response.get("susertoken")
                if user_token:
                    self.api.set_session(
                        userid=self.user_id,
                        password=self.password,
                        usertoken=user_token,
                    )
                self.connected = True
                logger.info("[OK] Shoonya connected: %s", self.user_id)
                return True

            logger.error("Shoonya login failed: %s", login_response)
            self.connected = False
            return False

        except Exception as e:
            logger.exception("Error connecting to Shoonya: %s", e)
            self.connected = False
            return False

    async def disconnect(self) -> bool:
        """Disconnect from Shoonya API"""
        try:
            if self.api:
                self.api.logout()
            self.connected = False
            logger.info("[OK] Shoonya disconnected")
            return True
        except Exception as e:
            logger.exception("Error disconnecting: %s", e)
            self.connected = False
            return False

    async def is_connected(self) -> bool:
        """Check connection status"""
        return self.connected

    async def place_order(self, order_params: OrderParams) -> OrderResult:
        """Place order on Shoonya"""
        try:
            valid, error = self.validate_order_params(order_params)
            if not valid:
                return self._rejected_result(order_params, error)

            instrument = await self._resolve_instrument(
                order_params.symbol,
                order_params.exchange,
                order_params.token,
            )
            if instrument is None or not self.api:
                return self._rejected_result(order_params, "Unable to resolve symbol token")

            order = ShoonyaOrder(
                buy_or_sell="B" if order_params.side.upper() == "BUY" else "S",
                product_type=order_params.product_type,
                exchange=instrument["exchange"],
                tradingsymbol=instrument["symbol"],
                price_type=self._normalize_order_type(order_params.order_type),
                quantity=order_params.quantity,
                price=order_params.price,
                trigger_price=order_params.trigger_price,
                discloseqty=order_params.disclosed_qty,
                retention=order_params.validity,
                remarks=order_params.tag,
            )

            response = self.api.placeOrder(order)
            if response and response.get("stat") == "Ok":
                order_id = response.get("norenordno", "")
                logger.info(
                    "Order placed: %s - %s %s %s",
                    order_id,
                    instrument["symbol"],
                    order_params.side,
                    order_params.quantity,
                )
                return OrderResult(
                    order_id=order_id,
                    symbol=instrument["symbol"],
                    side=order_params.side,
                    quantity=order_params.quantity,
                    price=order_params.price,
                    status=OrderStatus.OPEN.value,
                    message="Order placed successfully",
                )

            error_message = (response or {}).get("emsg", "Shoonya order rejected")
            return self._rejected_result(order_params, error_message)

        except Exception as e:
            logger.exception("Exception placing order: %s", e)
            return self._rejected_result(order_params, str(e))

    async def cancel_order(self, order_id: str) -> OrderResult:
        """Cancel order on Shoonya"""
        try:
            response = self.api.cancel_order(order_id) if self.api else None
            if response and response.get("stat") == "Ok":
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
                message=(response or {}).get("emsg", "Cancel order failed"),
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
        """Modify order on Shoonya"""
        try:
            if not self.api:
                raise RuntimeError("Shoonya session not active")

            response = self.api.modify_order(orderno=order_id, **kwargs)
            if response and response.get("stat") == "Ok":
                logger.info("Order modified: %s", order_id)
                return OrderResult(
                    order_id=order_id,
                    symbol=kwargs.get("tradingsymbol", ""),
                    side=kwargs.get("buy_or_sell", ""),
                    quantity=int(kwargs.get("quantity", 0)),
                    price=float(kwargs.get("price", 0) or 0),
                    status=OrderStatus.OPEN.value,
                    message="Order modified successfully",
                )

            return OrderResult(
                order_id=order_id,
                symbol=kwargs.get("tradingsymbol", ""),
                side=kwargs.get("buy_or_sell", ""),
                quantity=int(kwargs.get("quantity", 0)),
                price=float(kwargs.get("price", 0) or 0),
                status=OrderStatus.REJECTED.value,
                message=(response or {}).get("emsg", "Modify order failed"),
            )
        except Exception as e:
            logger.exception("Exception modifying order: %s", e)
            return OrderResult(
                order_id=order_id,
                symbol=kwargs.get("tradingsymbol", ""),
                side=kwargs.get("buy_or_sell", ""),
                quantity=int(kwargs.get("quantity", 0)),
                price=float(kwargs.get("price", 0) or 0),
                status=OrderStatus.REJECTED.value,
                message=str(e),
            )

    async def get_orders(self) -> List[Dict]:
        """Get all active orders from Shoonya"""
        try:
            response = self.api.orderbook() if self.api else None
            return response if isinstance(response, list) else []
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
            raw_positions = self.api.positions() if self.api else []
            return [self._normalize_position(pos) for pos in raw_positions or []]
        except Exception as e:
            logger.exception("Error getting positions: %s", e)
            return []

    async def get_holdings(self) -> List[Dict]:
        """Get holdings (delivery positions)"""
        try:
            if not self.api:
                return []
            response = None
            if hasattr(self.api, "holdings"):
                response = self.api.holdings()
            elif hasattr(self.api, "get_holdings"):
                response = self.api.get_holdings()
            return response if isinstance(response, list) else []
        except Exception as e:
            logger.exception("Error getting holdings: %s", e)
            return []

    async def get_ltp(self, symbol: str, exchange: str, token: Optional[str] = None) -> float:
        """Get last traded price"""
        try:
            instrument = await self._resolve_instrument(symbol, exchange, token)
            if instrument is None or not self.api:
                return 0.0

            response = self.api.get_quotes(instrument["exchange"], instrument["token"])
            if response:
                return float(response.get("lp") or response.get("ltp") or 0)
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
            "Option chain is not implemented yet for Shoonya broker: %s %s %s",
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

            response = self.api.get_time_price_series(
                exchange=instrument["exchange"],
                token=instrument["token"],
                starttime=self._to_timestamp(start_date),
                endtime=self._to_timestamp(end_date),
                interval=self._normalize_interval(interval),
            )
            return self._normalize_candles(
                response or [],
                instrument["symbol"],
                instrument["exchange"],
                instrument["token"],
            )
        except Exception as e:
            logger.exception("Error getting historical data: %s", e)
            return None

    async def search_symbol(self, symbol: str, exchange: str) -> Optional[Dict]:
        """Search for symbol and resolve token"""
        try:
            if not self.api:
                return None

            response = self.api.searchscrip(exchange=exchange, searchtext=symbol)
            values = (response or {}).get("values", [])
            if not values:
                return None

            exact = next(
                (
                    item
                    for item in values
                    if str(item.get("tsym", "")).upper() == symbol.upper()
                    or str(item.get("cname", "")).upper() == symbol.upper()
                ),
                None,
            )
            selected = exact or values[0]
            token = selected.get("token")
            resolved_symbol = selected.get("tsym") or symbol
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
            nifty_ltp = await self.get_ltp("NIFTY50", "NSE", "26000")
            banknifty_ltp = await self.get_ltp("BANKNIFTY", "NSE", "26009")
            return {
                "nifty": nifty_ltp,
                "banknifty": banknifty_ltp,
                "market_open": True,
            }
        except Exception as e:
            logger.exception("Error getting sentiment: %s", e)
            return {}

    def _normalize_order_type(self, order_type: str) -> str:
        """Map shared order types to Shoonya order types"""
        normalized = (order_type or "MARKET").upper()
        if normalized == "MARKET":
            return "MKT"
        if normalized == "LIMIT":
            return "LMT"
        if normalized in {"STOP_LOSS", "STOPLOSS"}:
            return "SL-MKT"
        if normalized in {"STOP_LOSS_LIMIT", "SL_LIMIT"}:
            return "SL-LMT"
        return normalized

    def _normalize_interval(self, interval: str) -> str:
        """Map shared interval names to Shoonya interval names"""
        normalized = (interval or "1m").lower()
        return self.INTERVAL_MAP.get(normalized, interval)

    def _to_timestamp(self, value) -> int:
        """Convert datetime-like inputs into Unix timestamps"""
        if isinstance(value, datetime):
            return int(value.timestamp())
        if isinstance(value, (int, float)):
            return int(value)
        return int(time.mktime(datetime.fromisoformat(str(value)).timetuple()))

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
        """Normalize Shoonya position payload into the shared Position model"""
        qty = int(float(pos.get("netqty", 0) or 0))
        avg_price = float(pos.get("netavgprc", 0) or 0)
        ltp = float(pos.get("lp", pos.get("ltp", 0)) or 0)
        realized = float(pos.get("rpnl", 0) or 0)
        unrealized = float(pos.get("urmtom", pos.get("unrealizedmtm", 0)) or 0)
        total_pnl = realized + unrealized
        notional = avg_price * abs(qty) if qty else 0
        pnl_percent = (total_pnl / notional * 100) if notional else 0

        return Position(
            symbol=pos.get("tsym", ""),
            exchange=pos.get("exch", ""),
            token=str(pos.get("token", "")),
            qty=qty,
            buy_qty=int(float(pos.get("buyqty", 0) or 0)),
            sell_qty=int(float(pos.get("sellqty", 0) or 0)),
            avg_price=avg_price,
            ltp=ltp,
            mtm=unrealized,
            pnl=total_pnl,
            pnl_percent=pnl_percent,
        )

    def _normalize_candles(
        self,
        candles: List[Dict[str, Any]],
        symbol: str,
        exchange: str,
        token: str,
    ) -> List[Dict[str, Any]]:
        """Normalize Shoonya candle payloads into a shared dict structure"""
        normalized = []

        for row in candles:
            try:
                timestamp = row.get("time")
                normalized.append(
                    {
                        "timestamp": str(timestamp),
                        "open": float(row.get("into", 0) or 0),
                        "high": float(row.get("inth", 0) or 0),
                        "low": float(row.get("intl", 0) or 0),
                        "close": float(row.get("intc", 0) or 0),
                        "volume": int(float(row.get("v", row.get("vol", 0)) or 0)),
                        "symbol": symbol,
                        "exchange": exchange,
                        "token": token,
                    }
                )
            except Exception as exc:
                logger.debug("Skipping malformed Shoonya candle %s: %s", row, exc)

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
