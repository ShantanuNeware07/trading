"""
Base Strategy Class
All strategies must inherit from this and implement signal generation.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from inspect import isawaitable
from typing import Awaitable, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)


class StrategyBase:
    """
    Base class for all trading strategies.
    Broker-agnostic and capable of routing signals back to the orchestrator.
    """

    POLL_INTERVALS = {
        '1m': 60,
        '3m': 180,
        '5m': 300,
        '10m': 600,
        '15m': 900,
        '30m': 1800,
        '1h': 3600,
        '1d': 86400,
        'daily': 86400,
    }

    def __init__(self, broker, config: Dict):
        self.broker = broker
        self.config = config
        self.name = config.get('name', 'UnnamedStrategy')
        self.symbol = config.get('symbol', '')
        self.exchange = config.get('exchange', 'NSE')
        self.token = config.get('token', '')
        self.timeframe = config.get('timeframe', '5m')
        self.is_running = False
        self.signals: List[Dict] = []
        self.signal_handler: Optional[Callable[[Dict], Awaitable[None]]] = None

        logger.info("Strategy '%s' initialized for %s", self.name, self.symbol)

    def set_signal_handler(self, handler: Optional[Callable[[Dict], Awaitable[None]]]):
        """Register an orchestrator callback for generated signals"""
        self.signal_handler = handler

    async def start(self):
        """Start strategy execution"""
        self.is_running = True
        logger.info("Starting strategy: %s", self.name)
        await self.run()

    async def stop(self):
        """Stop strategy execution"""
        self.is_running = False
        logger.info("Stopping strategy: %s", self.name)

    async def run(self):
        """Default strategy loop shared by all concrete strategies"""
        while self.is_running:
            try:
                signal = await self.generate_signal()
                if signal:
                    await self.emit_signal(signal)

                await asyncio.sleep(self.get_poll_interval_seconds())
            except Exception as e:
                logger.exception("Error in strategy loop for %s: %s", self.name, e)
                await asyncio.sleep(min(self.get_poll_interval_seconds(), 60))

    async def generate_signal(self) -> Optional[Dict]:
        """Generate trading signal in subclasses"""
        raise NotImplementedError("Subclass must implement generate_signal()")

    async def emit_signal(self, signal: Dict):
        """Record and optionally route a signal to the system orchestrator"""
        enriched_signal = {
            **signal,
            'strategy': self.name,
            'symbol': signal.get('symbol', self.symbol),
            'exchange': signal.get('exchange', self.exchange),
            'token': signal.get('token', self.token),
        }
        self.record_signal(enriched_signal)
        logger.info("Signal emitted: %s", enriched_signal)

        if self.signal_handler:
            result = self.signal_handler(enriched_signal)
            if isawaitable(result):
                await result

    def record_signal(self, signal: Dict):
        """Record generated signal"""
        self.signals.append({
            **signal,
            'timestamp': datetime.now().isoformat(),
        })

    async def get_candlesticks(self, interval: Optional[str] = None, count: int = 20):
        """Get candlestick data from the broker"""
        try:
            interval = interval or self.timeframe
            end_date = datetime.now()
            start_date = self._estimate_start_date(interval, count)
            return await self.broker.get_historical_data(
                symbol=self.symbol,
                exchange=self.exchange,
                interval=interval,
                start_date=start_date,
                end_date=end_date,
                token=self.token or None,
            )
        except Exception as e:
            logger.error("Error fetching candlesticks: %s", e)
            return []

    async def get_ltp(self) -> float:
        """Get last traded price"""
        try:
            return await self.broker.get_ltp(self.symbol, self.exchange, self.token or None)
        except Exception as e:
            logger.error("Error getting LTP: %s", e)
            return 0.0

    def get_poll_interval_seconds(self) -> int:
        """Determine polling interval from config or timeframe"""
        if self.config.get('poll_interval_seconds'):
            return int(self.config['poll_interval_seconds'])
        return self.POLL_INTERVALS.get(self.timeframe, 300)

    def sma(self, data: List[float], period: int) -> List[float]:
        """Calculate Simple Moving Average"""
        sma_values = []
        for i in range(len(data)):
            if i < period - 1:
                sma_values.append(None)
            else:
                avg = sum(data[i - period + 1:i + 1]) / period
                sma_values.append(avg)
        return sma_values

    def ema(self, data: List[float], period: int) -> List[float]:
        """Calculate Exponential Moving Average"""
        if not data:
            return []

        ema_values = [None] * (period - 1)
        multiplier = 2 / (period + 1)
        ema = sum(data[:period]) / period
        ema_values.append(ema)

        for price in data[period:]:
            ema = price * multiplier + ema * (1 - multiplier)
            ema_values.append(ema)

        return ema_values

    def rsi(self, data: List[float], period: int = 14) -> List[float]:
        """Calculate Relative Strength Index"""
        if len(data) < period:
            return [None] * len(data)

        rsi_values = [None] * period
        gains = []
        losses = []
        for i in range(1, len(data)):
            change = data[i] - data[i - 1]
            gains.append(max(0, change))
            losses.append(max(0, -change))

        avg_gain = sum(gains[:period]) / period
        avg_loss = sum(losses[:period]) / period

        rs = avg_gain / avg_loss if avg_loss != 0 else 0
        rsi = 100 - (100 / (1 + rs))
        rsi_values.append(rsi)

        for i in range(period + 1, len(data)):
            avg_gain = (avg_gain * (period - 1) + gains[i - 1]) / period
            avg_loss = (avg_loss * (period - 1) + losses[i - 1]) / period
            rs = avg_gain / avg_loss if avg_loss != 0 else 0
            rsi = 100 - (100 / (1 + rs))
            rsi_values.append(rsi)

        return rsi_values

    def macd(self, data: List[float], fast: int = 12, slow: int = 26, signal: int = 9):
        """Calculate MACD"""
        ema_fast = self.ema(data, fast)
        ema_slow = self.ema(data, slow)

        macd_line = []
        for f_val, s_val in zip(ema_fast, ema_slow):
            if f_val is not None and s_val is not None:
                macd_line.append(f_val - s_val)
            else:
                macd_line.append(None)

        signal_line = self.ema([x for x in macd_line if x is not None], signal)

        return {
            'macd': macd_line,
            'signal': signal_line,
            'histogram': [
                m - s if m is not None and s is not None else None
                for m, s in zip(macd_line, signal_line)
            ],
        }

    def bollinger_bands(self, data: List[float], period: int = 20, std_dev: int = 2):
        """Calculate Bollinger Bands"""
        bb_values = []

        for i in range(len(data)):
            if i < period - 1:
                bb_values.append(None)
            else:
                subset = data[i - period + 1:i + 1]
                mean = sum(subset) / period
                variance = sum((x - mean) ** 2 for x in subset) / period
                stddev = variance ** 0.5

                bb_values.append({
                    'upper': mean + (std_dev * stddev),
                    'middle': mean,
                    'lower': mean - (std_dev * stddev),
                })

        return bb_values

    def crossover(self, line1: List[float], line2: List[float]) -> List[bool]:
        """Detect crossover points (line1 crosses above line2)"""
        crossovers = [False] * len(line1)

        for i in range(1, len(line1)):
            if (
                line1[i - 1] is not None and line2[i - 1] is not None
                and line1[i] is not None and line2[i] is not None
                and line1[i - 1] <= line2[i - 1] and line1[i] > line2[i]
            ):
                crossovers[i] = True

        return crossovers

    def get_signals(self) -> List[Dict]:
        """Get all recorded signals"""
        return self.signals

    def _estimate_start_date(self, interval: str, count: int) -> datetime:
        """Estimate a historical window large enough to fetch the requested candle count"""
        now = datetime.now()
        multipliers = {
            '1m': timedelta(minutes=count + 5),
            '3m': timedelta(minutes=(count + 5) * 3),
            '5m': timedelta(minutes=(count + 5) * 5),
            '10m': timedelta(minutes=(count + 5) * 10),
            '15m': timedelta(minutes=(count + 5) * 15),
            '30m': timedelta(minutes=(count + 5) * 30),
            '1h': timedelta(hours=count + 5),
            '1d': timedelta(days=count + 5),
            'daily': timedelta(days=count + 5),
        }
        return now - multipliers.get(interval, timedelta(days=count))
