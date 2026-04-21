"""
Example: Complete Trading System Usage
Demonstrates all major features
"""

import asyncio
import logging
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from trading_system.main import TradingSystem
from trading_system.config import ConfigLoader
from trading_system.utils import format_currency

logger = logging.getLogger(__name__)


async def example_basic_setup():
    """Example 1: Initialize and connect"""
    print("\n" + "="*60)
    print("EXAMPLE 1: Basic Setup")
    print("="*60)
    
    system = TradingSystem('config/default.json')
    
    if await system.initialize():
        print("✓ Connected to broker")
        await system.get_positions()
        await system.shutdown()
    else:
        print("✗ Failed to connect")


async def example_switch_brokers():
    """Example 2: Switch between brokers"""
    print("\n" + "="*60)
    print("EXAMPLE 2: Multi-Broker Support")
    print("="*60)
    
    system = TradingSystem('config/default.json')
    
    if await system.initialize():
        # Get positions from current broker (Shoonya)
        print("\nUsing Shoonya:")
        await system.get_positions()
        
        # Switch to Angel One
        system.switch_broker('angleone')
        print("\nSwitched to Angel One")
        # Same API works!
        # await system.get_positions()
        
        await system.shutdown()


async def example_get_strategies():
    """Example 3: List available strategies"""
    print("\n" + "="*60)
    print("EXAMPLE 3: Available Strategies")
    print("="*60)
    
    strategies = [
        'MAStrategy (Moving Average Crossover)',
        'RSIStrategy (RSI Overbought/Oversold)',
        'BollingerBandStrategy (Bollinger Band Breakout)'
    ]
    
    print("\nAvailable Strategies:")
    for i, strategy in enumerate(strategies, 1):
        print(f"  {i}. {strategy}")


async def example_risk_config():
    """Example 4: Risk management configuration"""
    print("\n" + "="*60)
    print("EXAMPLE 4: Risk Management")
    print("="*60)
    
    config_loader = ConfigLoader()
    config = config_loader.load('config/default.json')
    
    risk_config = config.get('risk', {})
    
    print("\nRisk Configuration:")
    print(f"  Max Position Size: {format_currency(risk_config.get('max_position_size'))}")
    print(f"  Max Positions: {risk_config.get('max_positions')}")
    print(f"  Max Daily Loss: {format_currency(risk_config.get('max_daily_loss'))}")
    print(f"  Max Drawdown: {risk_config.get('max_drawdown_percent')}%")
    print(f"  Stop Loss: {risk_config.get('stop_loss_percent')}%")
    print(f"  Take Profit: {risk_config.get('take_profit_percent')}%")


async def example_data_fetch():
    """Example 5: Fetch historical data"""
    print("\n" + "="*60)
    print("EXAMPLE 5: Fetch Historical Data")
    print("="*60)
    
    config_loader = ConfigLoader()
    config = config_loader.load('config/default.json')
    
    broker = config_loader.get_broker()
    
    try:
        await broker.connect()
        
        from trading_system.data import DataManager
        data_manager = DataManager(broker)
        
        # Get last 20 1-hour candles
        end_date = datetime.now()
        start_date = end_date - timedelta(days=20)
        
        print(f"\nFetching SBIN-EQ data from {start_date.date()} to {end_date.date()}...")
        
        candles = await data_manager.get_historical_data(
            symbol='SBIN-EQ',
            exchange='NSE',
            interval='1h',
            start_date=start_date,
            end_date=end_date
        )
        
        print(f"✓ Got {len(candles)} candles")
        
        if candles:
            print("\nLast 5 candles:")
            for candle in candles[-5:]:
                print(f"  {candle.get('date')}: O={candle.get('open'):.2f} "
                      f"H={candle.get('high'):.2f} L={candle.get('low'):.2f} "
                      f"C={candle.get('close'):.2f} V={candle.get('volume')}")
        
        await broker.disconnect()
        
    except Exception as e:
        print(f"✗ Error: {e}")


async def example_strategy_signals():
    """Example 6: Generate strategy signals"""
    print("\n" + "="*60)
    print("EXAMPLE 6: Strategy Signals (Simulation)")
    print("="*60)
    
    config_loader = ConfigLoader()
    config = config_loader.load('config/default.json')
    
    broker = config_loader.get_broker()
    
    try:
        await broker.connect()
        
        from trading_system.strategies import MAStrategy
        
        strategy_config = config.get('strategy', {})
        strategy = MAStrategy(broker, strategy_config)
        
        print(f"\nGenerating signals for {strategy_config.get('symbol')}...")
        
        signal = await strategy.generate_signal()
        
        if signal:
            print(f"\n✓ Signal Generated:")
            print(f"  Type: {signal.get('signal')}")
            print(f"  Side: {signal.get('side')}")
            print(f"  Price: {signal.get('price'):.2f}")
            print(f"  Confidence: {signal.get('confidence'):.2f}")
        else:
            print("\n✗ No signal generated (may need more data)")
        
        await broker.disconnect()
        
    except Exception as e:
        print(f"✗ Error: {e}")


async def example_performance_summary():
    """Example 7: View strategy performance"""
    print("\n" + "="*60)
    print("EXAMPLE 7: Performance Summary")
    print("="*60)
    
    config_loader = ConfigLoader()
    config = config_loader.load('config/default.json')
    
    system = TradingSystem('config/default.json')
    system.print_performance()


def example_config_structure():
    """Example 8: Configuration structure"""
    print("\n" + "="*60)
    print("EXAMPLE 8: Configuration Structure")
    print("="*60)
    
    structure = {
        "system": {
            "broker": "shoonya or angleone",
            "log_level": "DEBUG, INFO, WARNING, ERROR",
            "log_file": "path/to/log/file.log"
        },
        "brokers": {
            "shoonya": "Shoonya API credentials",
            "angleone": "Angel One API credentials"
        },
        "strategy": {
            "symbol": "Trading symbol (e.g., SBIN-EQ)",
            "exchange": "NSE or BSE",
            "parameters": "Strategy-specific parameters"
        },
        "risk": {
            "max_position_size": "Max capital per trade",
            "max_positions": "Max open positions",
            "max_daily_loss": "Max acceptable daily loss",
            "max_drawdown_percent": "Max portfolio drawdown"
        }
    }
    
    import json
    print("\nConfig Structure:")
    print(json.dumps(structure, indent=2))


async def example_live_monitoring():
    """Example 9: Live position monitoring"""
    print("\n" + "="*60)
    print("EXAMPLE 9: Live Position Monitoring")
    print("="*60)
    
    system = TradingSystem('config/default.json')
    
    if await system.initialize():
        print("\nMonitoring positions...\n")
        
        # Monitor for 10 seconds
        for i in range(2):
            await system.get_positions()
            if i < 1:
                print("\nWaiting 5 seconds...\n")
                await asyncio.sleep(5)
        
        await system.shutdown()


async def main():
    """Run all examples"""
    
    print("\n" + "="*60)
    print("TRADING SYSTEM - USAGE EXAMPLES")
    print("="*60)
    
    examples = [
        ("Basic Setup", example_basic_setup),
        ("Multi-Broker", example_switch_brokers),
        ("Available Strategies", example_get_strategies),
        ("Risk Management", example_risk_config),
        ("Fetch Data", example_data_fetch),
        ("Strategy Signals", example_strategy_signals),
        ("Performance", example_performance_summary),
        ("Config Structure", example_config_structure),
        ("Live Monitoring", example_live_monitoring),
    ]
    
    print("\nAvailable Examples:")
    for i, (name, _) in enumerate(examples, 1):
        print(f"  {i}. {name}")
    
    print("\nNote: Most examples require valid broker credentials in config/default.json")
    print("Edit config/default.json with your credentials to run examples\n")
    
    # Run examples that don't need credentials
    await example_get_strategies()
    example_config_structure()
    
    # Uncomment to run examples that need credentials:
    # await example_basic_setup()
    # await example_switch_brokers()
    # await example_data_fetch()
    # await example_strategy_signals()
    # await example_live_monitoring()


if __name__ == '__main__':
    asyncio.run(main())

