from NorenRestApiPy.NorenApi import NorenApi
import concurrent.futures
import logging
import time

logger = logging.getLogger(__name__)


class Order:
    def __init__(
        self,
        buy_or_sell: str,
        product_type: str,
        exchange: str,
        tradingsymbol: str,
        price_type: str,
        quantity: int,
        price: float = 0.0,
        trigger_price: float = 0.0,
        discloseqty: int = 0,
        retention: str = "DAY",
        remarks: str = "tag",
        order_id: str = None
    ):
        self.buy_or_sell = buy_or_sell
        self.product_type = product_type
        self.exchange = exchange
        self.tradingsymbol = tradingsymbol
        self.quantity = quantity
        self.discloseqty = discloseqty
        self.price_type = price_type
        self.price = price
        self.trigger_price = trigger_price
        self.retention = retention
        self.remarks = remarks
        self.order_id = order_id


class ShoonyaApiPy(NorenApi):

    def __init__(self):
        super().__init__(
            host="https://api.shoonya.com/NorenWClientTP/",
            websocket="wss://api.shoonya.com/NorenWSTP/"
        )

    # ---------------------------------------------------------
    # Safe order placement with retry
    # ---------------------------------------------------------
    def safe_place_order(self, order: Order, retries: int = 3):

        for attempt in range(retries):

            try:
                return self.placeOrder(order)

            except Exception as e:
                logger.warning(f"Order retry {attempt+1}/{retries}: {e}")
                time.sleep(0.5)

        raise Exception("Order failed after retries")

    # ---------------------------------------------------------
    # Place single order
    # ---------------------------------------------------------
    def placeOrder(self, order: Order):

        try:

            ret = super().place_order(
                buy_or_sell=order.buy_or_sell,
                product_type=order.product_type,
                exchange=order.exchange,
                tradingsymbol=order.tradingsymbol,
                quantity=order.quantity,
                discloseqty=order.discloseqty,
                price_type=order.price_type,
                price=order.price,
                trigger_price=order.trigger_price,
                retention=order.retention,
                remarks=order.remarks
            )

            logger.info(f"Order placed: {ret}")

            return ret

        except Exception as e:
            logger.exception("Order placement failed")
            raise e

    # ---------------------------------------------------------
    # Basket order execution
    # ---------------------------------------------------------
    def place_basket(self, orders):

        results = []
        resp_ok = 0
        resp_err = 0

        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:

            futures = [
                executor.submit(self.safe_place_order, order)
                for order in orders
            ]

            for future in concurrent.futures.as_completed(futures):

                try:
                    res = future.result()
                    results.append(res)
                    resp_ok += 1

                except Exception as e:
                    logger.exception(f"Basket order failed: {e}")
                    resp_err += 1

        logger.info(f"Basket complete: success={resp_ok}, failed={resp_err}")

        return results

