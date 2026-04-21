"""
Example Strategy - Moving Average Crossover
Demonstrates implementing a strategy from base class
"""

import logging
from .base import StrategyBase
from typing import Optional, Dict, List

logger = logging.getLogger(__name__)


class MAStrategy(StrategyBase):
    """
    Moving Average Crossover Strategy
    
    - Buy when fast MA crosses above slow MA
    - Sell when fast MA crosses below slow MA
    """

    def __init__(self, broker, config: Dict):
        super().__init__(broker, config)
        self.fast_period = config.get('fast_ma', 9)
        self.slow_period = config.get('slow_ma', 21)
        self.min_volume = config.get('min_volume', 1000)
        
        logger.info(f"MA Strategy: fast={self.fast_period}, slow={self.slow_period}")

    async def run(self):
        """Use the shared strategy loop from StrategyBase"""
        await super().run()

    async def generate_signal(self) -> Optional[Dict]:
        """Generate MA crossover signal"""
        try:
            # Get candlesticks (last 30 candles of 1h)
            candles = await self.get_candlesticks(interval='1h', count=30)
            
            if len(candles) < self.slow_period:
                return None
            
            # Extract close prices
            closes = [c.get('close', 0) for c in candles]
            
            # Calculate MAs
            fast_ma = self.ema(closes, self.fast_period)
            slow_ma = self.ema(closes, self.slow_period)
            
            # Check for crossover
            if fast_ma[-1] is None or slow_ma[-1] is None:
                return None
            
            last_fast = fast_ma[-1]
            last_slow = slow_ma[-1]
            prev_fast = fast_ma[-2]
            prev_slow = slow_ma[-2]
            
            # Golden cross (buy signal)
            if prev_fast <= prev_slow and last_fast > last_slow:
                return {
                    'side': 'BUY',
                    'signal': 'GOLDEN_CROSS',
                    'price': closes[-1],
                    'confidence': 0.8,
                    'quantity': self.config.get('quantity', 1),
                }
            
            # Death cross (sell signal)
            elif prev_fast >= prev_slow and last_fast < last_slow:
                return {
                    'side': 'SELL',
                    'signal': 'DEATH_CROSS',
                    'price': closes[-1],
                    'confidence': 0.8,
                    'quantity': self.config.get('quantity', 1),
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Error generating signal: {e}")
            return None


class RSIStrategy(StrategyBase):
    """
    RSI Mean Reversion Strategy
    
    - Buy when RSI oversold (<30)
    - Sell when RSI overbought (>70)
    """

    def __init__(self, broker, config: Dict):
        super().__init__(broker, config)
        self.rsi_period = config.get('rsi_period', 14)
        self.oversold = config.get('oversold_level', 30)
        self.overbought = config.get('overbought_level', 70)
        
        logger.info(f"RSI Strategy: period={self.rsi_period}, OS={self.oversold}, OB={self.overbought}")

    async def generate_signal(self) -> Optional[Dict]:
        """Generate RSI signal"""
        try:
            candles = await self.get_candlesticks(interval='15m', count=50)
            
            if len(candles) < self.rsi_period:
                return None
            
            closes = [c.get('close', 0) for c in candles]
            rsi_values = self.rsi(closes, self.rsi_period)
            
            last_rsi = rsi_values[-1]
            
            if last_rsi is None:
                return None
            
            # Oversold - buy signal
            if last_rsi < self.oversold:
                return {
                    'side': 'BUY',
                    'signal': 'RSI_OVERSOLD',
                    'rsi': last_rsi,
                    'confidence': 0.7,
                    'price': closes[-1],
                    'quantity': self.config.get('quantity', 1),
                }
            
            # Overbought - sell signal
            elif last_rsi > self.overbought:
                return {
                    'side': 'SELL',
                    'signal': 'RSI_OVERBOUGHT',
                    'rsi': last_rsi,
                    'confidence': 0.7,
                    'price': closes[-1],
                    'quantity': self.config.get('quantity', 1),
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Error generating RSI signal: {e}")
            return None


class BollingerBandStrategy(StrategyBase):
    """
    Bollinger Bands Breakout Strategy
    
    - Buy when price breaks above upper band
    - Sell when price breaks below lower band
    """

    def __init__(self, broker, config: Dict):
        super().__init__(broker, config)
        self.bb_period = config.get('bb_period', 20)
        self.bb_stddev = config.get('bb_stddev', 2)
        
        logger.info(f"BB Strategy: period={self.bb_period}, stddev={self.bb_stddev}")

    async def generate_signal(self) -> Optional[Dict]:
        """Generate Bollinger Band signal"""
        try:
            candles = await self.get_candlesticks(interval='5m', count=self.bb_period + 10)
            
            if len(candles) < self.bb_period:
                return None
            
            closes = [c.get('close', 0) for c in candles]
            bb = self.bollinger_bands(closes, self.bb_period, self.bb_stddev)
            
            if bb[-1] is None or bb[-2] is None:
                return None
            
            current_bb = bb[-1]
            prev_bb = bb[-2]
            curr_price = closes[-1]
            prev_price = closes[-2]
            
            # Price breaks above upper band
            if prev_price <= prev_bb['upper'] and curr_price > current_bb['upper']:
                return {
                    'side': 'BUY',
                    'signal': 'BB_UPPER_BREAKOUT',
                    'price': curr_price,
                    'resistance': current_bb['upper'],
                    'confidence': 0.75,
                    'quantity': self.config.get('quantity', 1),
                }
            
            # Price breaks below lower band
            elif prev_price >= prev_bb['lower'] and curr_price < current_bb['lower']:
                return {
                    'side': 'SELL',
                    'signal': 'BB_LOWER_BREAKOUT',
                    'price': curr_price,
                    'support': current_bb['lower'],
                    'confidence': 0.75,
                    'quantity': self.config.get('quantity', 1),
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Error generating BB signal: {e}")
            return None

