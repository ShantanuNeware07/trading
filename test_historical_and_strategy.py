"""
Historical Data Fetch and Strategy Test
Focuses on:
1. Fetching historical OHLCV data
2. Generating strategy signals from that data
3. Testing the full data -> signal pipeline
"""

import asyncio
import logging
import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from trading_system.main import TradingSystem
from trading_system.strategies import MAStrategy

# Setup console logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(name)s | %(levelname)-8s | %(message)s'
)
logger = logging.getLogger(__name__)


async def test_historical_data_and_strategy():
    """
    Test 1: Fetch historical data
    Test 2: Generate strategy signals from that data
    """
    logger.info("=" * 80)
    logger.info("HISTORICAL DATA FETCH & STRATEGY SIGNAL TEST")
    logger.info("=" * 80)
    
    system = TradingSystem('config/default.json')
    
    try:
        # Step 1: Initialize broker
        logger.info("\n[STEP 1] Initializing broker connection...")
        initialized = await system.initialize()
        if not initialized:
            logger.error("Failed to initialize broker")
            return
        
        logger.info("[OK] Broker connected")
        logger.info(f"     Symbol: {system.active_instrument.get('symbol')}")
        logger.info(f"     Token:  {system.active_instrument.get('token')}")
        logger.info(f"     Exchange: {system.active_instrument.get('exchange')}")
        
        # Step 2: Fetch historical data
        logger.info("\n[STEP 2] Fetching historical data...")
        strategy_config = system.config.get('strategy', {})
        symbol = strategy_config.get('symbol', 'SBIN-EQ')
        exchange = strategy_config.get('exchange', 'NSE')
        token = system.active_instrument.get('token') or strategy_config.get('token')
        timeframe = strategy_config.get('timeframe', '1h')
        
        # Fetch last 30 periods of historical data
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)  # 30 days of data
        
        logger.info(f"     Fetching {symbol} {timeframe} data from {start_date.date()} to {end_date.date()}")
        logger.info(f"     Token: {token}")
        
        candles = await system.data_manager.get_historical_data(
            symbol=symbol,
            exchange=exchange,
            interval=timeframe,
            start_date=start_date,
            end_date=end_date,
            token=token,
        )
        
        if not candles:
            logger.error("No historical data fetched")
            return
        
        logger.info(f"[OK] Fetched {len(candles)} candles")
        logger.info(f"     First candle: {candles[0]}")
        logger.info(f"     Last candle: {candles[-1]}")
        
        # Step 3: Analyze candle data
        logger.info("\n[STEP 3] Analyzing candle data...")
        closes = [float(c.get('close', 0)) for c in candles]
        highs = [float(c.get('high', 0)) for c in candles]
        lows = [float(c.get('low', 0)) for c in candles]
        volumes = [float(c.get('volume', 0)) for c in candles]
        
        logger.info(f"     Price Range: {min(closes):.2f} - {max(closes):.2f}")
        logger.info(f"     Avg Volume: {sum(volumes) / len(volumes):.0f}")
        logger.info(f"     Latest Close: {closes[-1]:.2f}")
        
        # Step 4: Create strategy and generate signals
        logger.info("\n[STEP 4] Creating strategy and generating signals...")
        strategy = MAStrategy(system.broker, strategy_config)
        logger.info(f"[OK] Strategy created: MAStrategy")
        logger.info(f"     Fast MA Period: {strategy.fast_period}")
        logger.info(f"     Slow MA Period: {strategy.slow_period}")
        
        # Calculate MAs from historical data
        fast_ma = strategy.ema(closes, strategy.fast_period)
        slow_ma = strategy.ema(closes, strategy.slow_period)
        
        logger.info(f"\n[STEP 5] Moving Average Calculation...")
        logger.info(f"     Fast EMA ({strategy.fast_period}): {fast_ma[-1]:.2f}")
        logger.info(f"     Slow EMA ({strategy.slow_period}): {slow_ma[-1]:.2f}")
        logger.info(f"     Difference: {fast_ma[-1] - slow_ma[-1]:.2f}")
        
        # Check for crossover signals
        if len(fast_ma) >= 2 and len(slow_ma) >= 2:
            prev_fast = fast_ma[-2]
            prev_slow = slow_ma[-2]
            curr_fast = fast_ma[-1]
            curr_slow = slow_ma[-1]
            
            signal = None
            if prev_fast is not None and prev_slow is not None:
                # Golden cross (buy signal)
                if prev_fast <= prev_slow and curr_fast > curr_slow:
                    signal = {
                        'signal': 'GOLDEN_CROSS',
                        'action': 'BUY',
                        'confidence': 0.8,
                        'price': closes[-1],
                    }
                    logger.info("\n[SIGNAL] GOLDEN CROSS detected - BUY signal generated!")
                
                # Death cross (sell signal)
                elif prev_fast >= prev_slow and curr_fast < curr_slow:
                    signal = {
                        'signal': 'DEATH_CROSS',
                        'action': 'SELL',
                        'confidence': 0.8,
                        'price': closes[-1],
                    }
                    logger.info("\n[SIGNAL] DEATH CROSS detected - SELL signal generated!")
                
                if signal:
                    logger.info(f"     Signal: {signal['signal']}")
                    logger.info(f"     Action: {signal['action']}")
                    logger.info(f"     Price: {signal['price']:.2f}")
                    logger.info(f"     Confidence: {signal['confidence']:.0%}")
                else:
                    logger.info("\n[NO SIGNAL] No crossover detected in current period")
            else:
                logger.info("\n[SKIP] Insufficient data for crossover detection")
        
        # Step 6: Statistics
        logger.info("\n[STEP 6] Strategy Statistics...")
        logger.info(f"     Total Candles: {len(candles)}")
        logger.info(f"     Time Period: {candles[0].get('time')} to {candles[-1].get('time')}")
        logger.info(f"     Data Points: {len(closes)}")
        logger.info(f"     Valid MA Points: {len([x for x in fast_ma if x is not None])}")
        
        logger.info("\n" + "=" * 80)
        logger.info("TEST COMPLETED - Ready for Live Strategy Execution")
        logger.info("=" * 80)
        
    except Exception as e:
        logger.exception(f"Error during test: {e}")
    finally:
        logger.info("\n[CLEANUP] Disconnecting broker...")
        await system.shutdown()


async def run_live_strategy_with_real_signals(duration_seconds: int = 60):
    """
    Run strategy with real signal generation
    """
    logger.info("\n" + "=" * 80)
    logger.info("LIVE STRATEGY EXECUTION")
    logger.info("=" * 80)
    
    system = TradingSystem('config/default.json')
    
    try:
        # Initialize
        logger.info("\n[INIT] Connecting to broker...")
        initialized = await system.initialize()
        if not initialized:
            return
        
        logger.info("[OK] Broker ready")
        
        # Create and run strategy
        logger.info(f"\n[RUN] Starting live strategy for {duration_seconds} seconds...")
        strategy_name = system.config['strategy'].get('name', 'MAStrategy')
        system.strategy = system.create_strategy(strategy_name)
        if not system.strategy:
            return
        
        system.is_running = True
        
        try:
            await asyncio.wait_for(
                system.strategy.start(),
                timeout=duration_seconds
            )
        except asyncio.TimeoutError:
            logger.info(f"[TIMEOUT] Strategy ran for {duration_seconds} seconds")
        
        # Results
        logger.info(f"\n[RESULTS] Generated {len(system.strategy.signals)} signals")
        for sig in system.strategy.signals:
            logger.info(f"  - {sig.get('timestamp')}: {sig.get('signal')}")
        
    except Exception as e:
        logger.exception(f"Error: {e}")
    finally:
        await system.shutdown()


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Historical data fetch and strategy test"
    )
    parser.add_argument(
        '--mode',
        choices=['historical', 'live'],
        default='historical',
        help='Test mode: historical data analysis or live strategy'
    )
    parser.add_argument(
        '--duration',
        type=int,
        default=60,
        help='Duration in seconds for live mode (default: 60)'
    )
    
    args = parser.parse_args()
    
    if args.mode == 'historical':
        asyncio.run(test_historical_data_and_strategy())
    else:
        asyncio.run(run_live_strategy_with_real_signals(duration_seconds=args.duration))


if __name__ == '__main__':
    main()
