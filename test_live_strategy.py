"""
Live Strategy Test Runner
Tests the full signal generation → risk check → execution → persistence flow
"""

import asyncio
import json
import logging
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from trading_system.main import TradingSystem

# Setup console logging for real-time feedback
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(name)s | %(levelname)-8s | %(message)s'
)
logger = logging.getLogger(__name__)


async def test_live_strategy(duration_minutes: int = 5):
    """
    Run a live strategy test
    
    Args:
        duration_minutes: How long to run the strategy
    """
    logger.info("=" * 70)
    logger.info("LIVE STRATEGY TEST")
    logger.info("=" * 70)
    
    # Create trading system
    system = TradingSystem('config/default.json')
    
    try:
        # Initialize broker connection
        logger.info("\n[STEP 1] Initializing broker connection...")
        initialized = await system.initialize()
        if not initialized:
            logger.error("Failed to initialize broker")
            return
        
        logger.info("[OK] Broker connected and instrument resolved")
        logger.info(f"    Symbol: {system.active_instrument.get('symbol')}")
        logger.info(f"    Token:  {system.active_instrument.get('token')}")
        logger.info(f"    Exchange: {system.active_instrument.get('exchange')}")
        
        # Get current positions
        logger.info("\n[STEP 2] Checking current positions...")
        await system.get_positions()
        
        # Create strategy
        logger.info("\n[STEP 3] Creating strategy...")
        strategy_name = system.config['strategy'].get('name', 'MAStrategy')
        system.strategy = system.create_strategy(strategy_name)
        if not system.strategy:
            logger.error("Failed to create strategy")
            return
        
        logger.info(f"[OK] Strategy created: {strategy_name}")
        logger.info(f"    Timeframe: {system.config['strategy'].get('timeframe')}")
        logger.info(f"    Poll Interval: {system.config['strategy'].get('poll_interval_seconds')}s")
        
        # Run strategy for specified duration
        logger.info(f"\n[STEP 4] Running strategy for {duration_minutes} minute(s)...")
        logger.info("         (Signals will be generated and executed based on config)")
        logger.info("")
        
        system.is_running = True
        try:
            await asyncio.wait_for(
                system.strategy.start(),
                timeout=duration_minutes * 60
            )
        except asyncio.TimeoutError:
            logger.info(f"\n[TIMEOUT] Strategy ran for {duration_minutes} minute(s)")
        
        # Print strategy results
        logger.info("\n[STEP 5] Strategy Summary...")
        if system.strategy.signals:
            logger.info(f"[SIGNALS] Generated {len(system.strategy.signals)} signals:")
            for signal in system.strategy.signals:
                logger.info(f"    - {signal.get('timestamp')}: {signal}")
        else:
            logger.info("[SIGNALS] No signals generated during this run")
        
        # Print execution results
        logger.info("\n[STEP 6] Execution Summary...")
        if system.executor.trades:
            logger.info(f"[TRADES] Executed {len(system.executor.trades)} trades:")
            for trade in system.executor.trades:
                logger.info(f"    - {trade}")
        else:
            logger.info("[TRADES] No trades executed during this run")
        
        # Check final positions
        logger.info("\n[STEP 7] Final Positions...")
        await system.get_positions()
        
        # Print performance
        logger.info("\n[STEP 8] Daily Performance...")
        system.print_performance()
        
        # Print database state
        logger.info("\n[STEP 9] Database State...")
        stats = system.database.get_today_stats()
        logger.info(f"[DB] Trades in database: {stats['total_trades']}")
        logger.info(f"[DB] Daily PnL: Rs. {stats['total_pnl']:.2f}")
        if stats['total_trades'] > 0:
            logger.info(f"[DB] Win Rate: {stats['win_rate']:.1f}%")
        
        logger.info("\n" + "=" * 70)
        logger.info("LIVE STRATEGY TEST COMPLETED")
        logger.info("=" * 70)
        
    except Exception as e:
        logger.exception(f"Error during live strategy test: {e}")
    finally:
        logger.info("\n[CLEANUP] Shutting down...")
        await system.shutdown()
        logger.info("[OK] Shutdown complete")


def main():
    """Entry point for live strategy test"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Live strategy test runner")
    parser.add_argument(
        '--duration',
        type=int,
        default=5,
        help='Duration in minutes (default: 5)'
    )
    parser.add_argument(
        '--execute',
        action='store_true',
        help='Enable execute_signals (WARNING: will place real orders)'
    )
    
    args = parser.parse_args()
    
    # Warn about execute flag
    if args.execute:
        logger.warning("=" * 70)
        logger.warning("WARNING: execute_signals is ENABLED")
        logger.warning("Real orders will be placed if signals are generated!")
        logger.warning("=" * 70)
        
        # Read config and enable signals
        config_path = Path('config/default.json')
        with open(config_path, 'r') as f:
            config = json.load(f)
        config['system']['execute_signals'] = True
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)
        
        logger.warning("Updated config to enable execute_signals")
    
    # Run the test
    asyncio.run(test_live_strategy(duration_minutes=args.duration))


if __name__ == '__main__':
    main()
