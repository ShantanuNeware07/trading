# Trading System

A modular, broker-agnostic institutional trading platform supporting **Shoonya** and **Angel One** APIs.

## Features

- **Multi-Broker Support**: Switch between Shoonya and Angel One with a config change
- **Broker Abstraction**: Write strategies once, works with any broker
- **Built-in Strategies**: Moving Average, RSI, Bollinger Bands
- **Risk Management**: Position limits, daily loss limits, drawdown controls
- **Order Management**: Place, modify, cancel orders with standardized interface
- **Historical Data**: Fetch and cache market data
- **Trade Persistence**: SQLite database for trade history and analytics
- **Async/Await**: Non-blocking I/O throughout

## Architecture

```
trading_system/
├── brokers/              # Broker implementations + factory
│   ├── base.py          # BrokerInterface abstract class
│   ├── factory.py       # Broker factory (config-driven selection)
│   ├── shoonya_broker.py # Shoonya API wrapper
│   └── angleone_broker.py # Angel One API wrapper
├── strategies/          # Trading strategies
│   ├── base.py         # StrategyBase class with indicators
│   └── examples.py     # MAStrategy, RSIStrategy, etc.
├── execution/          # Order execution
│   └── executor.py     # OrderExecutor with position tracking
├── risk/              # Risk management
│   └── risk_manager.py # Position limits, portfolio controls
├── data/              # Market data management
│   └── manager.py     # DataManager with caching
├── persistence/       # Database operations
│   └── database.py    # Trade history, positions, analytics
├── config/            # Configuration
│   ├── loader.py      # ConfigLoader with broker factory
│   └── default.json   # Sample configuration
├── utils/             # Utilities
│   └── helpers.py     # Logging, formatting, validation
└── main.py            # Entry point and orchestration
```

## Key Components

### 1. Brokers (Abstraction Layer)

All brokers implement `BrokerInterface` with these methods:
- Connection: `connect()`, `disconnect()`, `is_connected()`
- Orders: `place_order()`, `cancel_order()`, `modify_order()`, `get_orders()`
- Positions: `get_position()`, `get_positions()`, `get_holdings()`
- Market Data: `get_ltp()`, `get_option_chain()`, `get_historical_data()`
- Utilities: `search_symbol()`, `get_market_sentiment()`

**Switch brokers with a single JSON config change** - NO code modification needed!

### 2. Strategies

Base class `StrategyBase` provides:
- Market data fetching (candlesticks, LTP, options)
- Technical indicators: SMA, EMA, RSI, MACD, Bollinger Bands
- Signal generation and recording

Example strategies included:
- **MAStrategy**: Moving Average Crossover
- **RSIStrategy**: RSI Overbought/Oversold
- **BollingerBandStrategy**: Bollinger Band Breakout

### 3. Execution

`OrderExecutor` handles:
- Trade execution with broker validation
- Position tracking and updates
- Position closing with reverse orders
- Trade history logging

### 4. Risk Management

`RiskManager` enforces:
- Max position count
- Max position size
- Max loss per trade
- Daily loss limits
- Portfolio drawdown monitoring
- Auto stop-loss and take-profit calculation

### 5. Data Management

`DataManager` provides:
- Historical data fetching with broker abstraction
- Local caching (JSON files)
- CSV export
- Real-time market data (LTP, options)

### 6. Persistence

`TradeDatabase` (SQLite):
- Trade history with entry/exit prices
- Position tracking
- Daily performance metrics
- Signal recording
- CSV export for analysis

## Configuration

Edit `config/default.json` to configure:

```json
{
  "system": {
    "broker": "shoonya",  // Switch to "angleone" for Angel One
    "log_level": "INFO",
    "log_file": "logs/trading.log"
  },
  "brokers": {
    "shoonya": { /* Shoonya credentials */ },
    "angleone": { /* Angel One credentials */ }
  },
  "strategy": {
    "symbol": "SBIN-EQ",
    "fast_ma": 9,
    "slow_ma": 21
  },
  "risk": {
    "max_daily_loss": 50000,
    "max_drawdown_percent": 10
  }
}
```

## Usage Examples

### Run Strategy with Current Broker

```python
import asyncio
from trading_system.main import TradingSystem

async def main():
    system = TradingSystem('config/default.json')
    if await system.initialize():
        await system.run_strategy('MAStrategy', duration_minutes=30)
    await system.shutdown()

asyncio.run(main())
```

### Switch Brokers at Runtime

```python
# Config has Shoonya, switch to Angel One
system.switch_broker('angleone')
# All subsequent operations use Angel One - NO code changes!
```

### Get Positions

```python
await system.get_positions()
# Works with any broker - standardized response
```

### View Performance

```python
system.print_performance()
# Shows today's trades, PnL, win rate
```

## Installation

1. Clone repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Configure credentials in `config/default.json`
4. Run:
   ```bash
   python -m trading_system.main
   ```

## Requirements

- Python 3.8+
- NorenRestApiPy (for Shoonya)
- SmartConnect (for Angel One)
- aiohttp (for async HTTP)

See `requirements.txt` for full dependencies.

## Design Principles

1. **Broker Agnostic**: Write once, run on any broker
2. **Configuration Driven**: Broker selection via JSON, no code changes
3. **Modular**: Each component is independent and testable
4. **Async**: Non-blocking I/O throughout for responsiveness
5. **Extensible**: Easy to add new brokers, strategies, risk controls
6. **Persistent**: Full trade history and analytics tracking

## Security Notes

- **Never commit credentials** - Use environment variables or .env files
- **API keys**: Store securely, not in code
- **Password protection**: Two-factor authentication enabled for both brokers

## Multi-Broker Example

```python
# Shoonya mode
config['system']['broker'] = 'shoonya'
broker1 = config_loader.get_broker()  # ShoonyaBroker

# Switch to Angel One
config['system']['broker'] = 'angleone'
broker2 = config_loader.get_broker()  # AngelOneBroker

# Same broker.place_order() API works for both!
await broker1.place_order(order_params)
await broker2.place_order(order_params)
```

## Troubleshooting

### "Broker connection failed"
- Check credentials in `config/default.json`
- Verify internet connectivity
- Check broker API status

### "No positions found"
- Market must be open and you must have open positions
- Broker might not have live data yet

### Strategy not generating signals
- Check historical data is loading (see logs)
- Verify symbol and exchange in config
- Check indicators have enough data (see base.py)

## Contributing

To add a new broker:
1. Create `brokers/new_broker.py`
2. Inherit from `BrokerInterface`
3. Implement all 12 abstract methods
4. Update `brokers/factory.py` to route to new broker
5. Add credentials section to `config/default.json`

## License

Proprietary - Use only for authorized trading activities

## Support

For issues or questions, check:
- Logs in `logs/` directory
- Trade database in `data/trading.db`
- Broker API documentation
