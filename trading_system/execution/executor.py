"""
Order Executor
Handles order execution with position and trade persistence
"""

import logging
from datetime import datetime
from typing import Optional

from ..brokers import BrokerInterface, OrderParams, OrderResult, OrderStatus

logger = logging.getLogger(__name__)


class OrderExecutor:
    """
    Executes trades with broker abstraction and lightweight local tracking.
    """

    def __init__(self, broker: BrokerInterface, database=None):
        self.broker = broker
        self.database = database
        self.trades = []
        self.positions = {}
        logger.info("OrderExecutor initialized")

    async def execute_trade(
        self,
        symbol: str,
        exchange: str,
        token: str,
        side: str,
        quantity: int,
        price: float = 0.0,
        order_type: str = "MARKET",
    ) -> OrderResult:
        """Execute a trade through the configured broker"""
        try:
            logger.info("Executing trade: %s %s %s @ %s", symbol, side, quantity, price)

            order_params = OrderParams(
                symbol=symbol,
                exchange=exchange,
                token=token,
                side=side,
                order_type=order_type,
                price=price,
                quantity=quantity,
                product_type="MIS",
            )

            result = await self.broker.place_order(order_params)

            if result.is_success():
                trade_record = {
                    'order_id': result.order_id,
                    'symbol': symbol,
                    'exchange': exchange,
                    'side': side,
                    'quantity': quantity,
                    'entry_price': price,
                    'status': result.status,
                    'timestamp': datetime.now().isoformat(),
                }
                self.trades.append(trade_record)
                self._update_position(symbol, side, quantity, price)

                if self.database is not None:
                    self.database.add_trade(trade_record)

                logger.info("Trade executed: %s", result.order_id)
            else:
                logger.error("Trade failed: %s", result.message)

            return result

        except Exception as e:
            logger.exception("Error executing trade: %s", e)
            return OrderResult(
                order_id="",
                symbol=symbol,
                side=side,
                quantity=quantity,
                price=price,
                status=OrderStatus.REJECTED.value,
                message=str(e),
            )

    async def close_position(
        self,
        symbol: str,
        exchange: str,
        token: str,
        price: float = 0.0,
        reason: str = "",
    ) -> OrderResult:
        """Close a position by placing the opposite side"""
        try:
            position = await self.broker.get_position(symbol, exchange)
            if position is None or position.qty == 0:
                logger.warning("No position to close: %s", symbol)
                return OrderResult(
                    order_id="",
                    symbol=symbol,
                    side="",
                    quantity=0,
                    price=0,
                    status=OrderStatus.REJECTED.value,
                    message="No position found",
                )

            close_side = "SELL" if position.qty > 0 else "BUY"
            close_qty = abs(position.qty)

            logger.info(
                "Closing position: %s %s %s (Reason: %s)",
                symbol,
                close_side,
                close_qty,
                reason,
            )

            return await self.execute_trade(
                symbol=symbol,
                exchange=exchange,
                token=token or position.token,
                side=close_side,
                quantity=close_qty,
                price=price,
            )

        except Exception as e:
            logger.exception("Error closing position: %s", e)
            return OrderResult(
                order_id="",
                symbol=symbol,
                side="",
                quantity=0,
                price=0,
                status=OrderStatus.REJECTED.value,
                message=str(e),
            )

    async def cancel_trade(self, order_id: str) -> OrderResult:
        """Cancel an active order"""
        return await self.broker.cancel_order(order_id)

    async def modify_trade(self, order_id: str, **kwargs) -> OrderResult:
        """Modify an active order"""
        return await self.broker.modify_order(order_id, **kwargs)

    def _update_position(self, symbol: str, side: str, qty: int, price: float):
        """Update internal position tracking for quick local summaries"""
        if symbol not in self.positions:
            self.positions[symbol] = {
                'qty': 0,
                'buy_qty': 0,
                'sell_qty': 0,
                'avg_price': 0.0,
                'trades': [],
            }

        pos = self.positions[symbol]
        delta = qty if side.upper() == "BUY" else -qty
        previous_qty = pos['qty']
        new_qty = previous_qty + delta

        if side.upper() == "BUY":
            pos['buy_qty'] += qty
            if new_qty > 0:
                weighted_cost = (pos['avg_price'] * max(previous_qty, 0)) + (price * qty)
                pos['avg_price'] = weighted_cost / max(new_qty, 1)
        else:
            pos['sell_qty'] += qty
            if new_qty <= 0 and previous_qty > 0:
                pos['avg_price'] = 0.0

        pos['qty'] = new_qty
        if pos['qty'] == 0:
            pos['avg_price'] = 0.0

        pos['trades'].append({
            'side': side,
            'qty': qty,
            'price': price,
            'timestamp': datetime.now().isoformat(),
        })

    async def get_positions(self):
        """Get all open positions from broker"""
        return await self.broker.get_positions()

    async def get_orders(self):
        """Get all active orders from broker"""
        return await self.broker.get_orders()

    def get_trades(self):
        """Get executed trades"""
        return self.trades
