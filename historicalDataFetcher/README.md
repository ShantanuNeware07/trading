# Historical Data Fetcher

A unified Python package for fetching and processing historical trading data from multiple brokers:
- **Angel One** (via SmartConnect API)
- **Shoonya** (via NorenRestApiPy)

## Features

- 🚀 **Unified Interface**: Single API for multiple data sources
- 📊 **Standard Format**: Normalized data structure across all sources
- ⏰ **Multiple Intervals**: Support for 1min, 5min, 15min, 30min, hourly, daily, weekly, monthly
- 💾 **Export**: Convert to pandas DataFrame or save to CSV
- 🔄 **Bulk Operations**: Fetch data for multiple symbols simultaneously
- 🛡️ **Error Handling**: Comprehensive error handling and logging
- 📈 **Analysis Ready**: Output format suitable for technical analysis

## Installation

### Prerequisites

```bash
# Install Angel One API (if not already installed)
pip install smartapi-python

# Install Shoonya API (if not already installed)
pip install NorenRestApiPy

# Install pandas for DataFrame/CSV export (optional)
pip install pandas
```

### Setup

1. Ensure your Angel One credentials are in `config/default.json`:
```json
{
  "angelone": {
    "username": "your_username",
    "password": "your_password",
    "api_key": "your_api_key_from_angel_one",
    "factor2": "your_totp_secret"
  }
}
```

2. Login to Angel One first:
```bash
python LoginHelper/angelone/LoginHelper.py
```

## Quick Start

### Angel One - Fetch Daily Data

```python
from historicalDataFetcher import AngelOneHistoricalFetcher, Interval
from LoginHelper.angelone import get_api_instance
from datetime import datetime, timedelta

# Get logged-in API instance
api_helper = get_api_instance()

# Create fetcher
fetcher = AngelOneHistoricalFetcher(api_helper, debug=True)

# Fetch last 30 days of daily candles for SBIN
data = fetcher.fetch(
    symbol="SBIN-EQ",
    exchange="NSE",
    symboltoken="3045",
    interval=Interval.DAILY,
    from_date=datetime.now() - timedelta(days=30),
    to_date=datetime.now()
)

# Display results
for point in data[-5:]:
    print(f"{point.date} {point.time}: O={point.open}, H={point.high}, L={point.low}, C={point.close}")
```

### Convert to DataFrame and Save to CSV

```python
from historicalDataFetcher import HistoricalDataFetcher

unified = HistoricalDataFetcher(angleone_api_helper=api_helper)

# Convert to pandas DataFrame
df = unified.get_as_dataframe(data)
print(df.head())

# Save to CSV
unified.save_to_csv(data, "sbin_daily.csv")
```

### Fetch Multiple Symbols

```python
symbols = [
    {"symbol": "SBIN-EQ", "exchange": "NSE", "symboltoken": "3045"},
    {"symbol": "INFY-EQ", "exchange": "NSE", "symboltoken": "1594"},
    {"symbol": "RELIANCE-EQ", "exchange": "NSE", "symboltoken": "2885"},
]

results = fetcher.fetch_multiple_symbols(
    symbols=symbols,
    interval=Interval.DAILY,
    from_date=datetime.now() - timedelta(days=30),
    to_date=datetime.now()
)

for symbol, data_points in results.items():
    print(f"{symbol}: {len(data_points)} candles")
```

### Get Latest N Bars

```python
# Get latest 100 hourly candles
data = fetcher.get_latest_data(
    symbol="SBIN-EQ",
    exchange="NSE",
    symboltoken="3045",
    interval=Interval.HOURLY,
    bars=100
)
```

### Shoonya - Fetch Data

```python
from historicalDataFetcher import ShoonyaHistoricalFetcher
# Initialize Shoonya API (requires credentials)
# api = ShonyaAPI(...)

fetcher = ShoonyaHistoricalFetcher(api, debug=True)

data = fetcher.fetch(
    exchange="NFO",
    token="99926000",  # NIFTY token
    symbol="NIFTY-50",
    interval=Interval.DAILY,
    from_date=datetime.now() - timedelta(days=30),
    to_date=datetime.now()
)
```

## Data Structure

Each data point returned is a `HistoricalDataPoint` dataclass with:

```python
@dataclass
class HistoricalDataPoint:
    datetime: datetime      # Full timestamp
    date: str              # YYYY-MM-DD
    time: str              # HH:MM:SS
    symbol: str            # Trading symbol
    open: float            # Open price
    high: float            # High price
    low: float             # Low price
    close: float           # Close price
    volume: int            # Volume
    interval: str          # Interval type
    source: str            # 'angleone' or 'shoonya'
    raw_data: Dict         # Original API response
```

Convert to dictionary:
```python
dict_data = point.to_dict()
```

## Intervals

Supported timeframe intervals:

```python
from historicalDataFetcher import Interval

Interval.ONE_MINUTE      # 1 minute candles
Interval.FIVE_MINUTE     # 5 minute candles
Interval.FIFTEEN_MINUTE  # 15 minute candles
Interval.THIRTY_MINUTE   # 30 minute candles
Interval.HOURLY          # Hourly candles
Interval.DAILY           # Daily candles
Interval.WEEKLY          # Weekly candles
Interval.MONTHLY         # Monthly candles
```

## Unified Fetcher

Use the unified fetcher to work with both sources:

```python
from historicalDataFetcher import HistoricalDataFetcher

fetcher = HistoricalDataFetcher(
    angleone_api_helper=api_helper,
    shoonya_api=None,  # Optional
    debug=True
)

# Check status
status = fetcher.get_status()
print(status['angleone']['validated'])  # True/False
print(status['shoonya']['validated'])   # True/False

# Fetch from Angel One
data = fetcher.fetch_angleone(
    symbol="SBIN-EQ",
    exchange="NSE",
    symboltoken="3045",
    interval="DAILY"
)

# Fetch from Shoonya
data = fetcher.fetch_shoonya(
    exchange="NFO",
    token="99926000",
    interval="DAILY"
)
```

## Testing

Run the test suite to verify setup:

```bash
python test_historical_fetcher.py
```

This will test:
1. Angel One connection
2. Data fetching
3. DataFrame conversion
4. Fetcher status

## Error Handling

All fetchers return `None` on error and log details. Example:

```python
data = fetcher.fetch(...)

if data is None:
    print("Fetch failed - check logs for details")
elif len(data) == 0:
    print("No data available for this symbol/period")
else:
    print(f"Successfully fetched {len(data)} candles")
```

## Performance Tips

1. **Batch Operations**: Fetch multiple symbols in one call
```python
results = fetcher.fetch_multiple_symbols(symbols, interval)
```

2. **Limited Date Range**: Fetch only the data you need
```python
# Instead of 1 year, fetch 1 month
from_date = datetime.now() - timedelta(days=30)
```

3. **Appropriate Intervals**: Use higher intervals for longer periods
```python
# For 1 year of data, use DAILY or WEEKLY, not ONE_MINUTE
```

4. **Caching**: Store fetched data locally to avoid repeated API calls
```python
# Save to CSV for reuse
fetcher_instance.save_to_csv(data, "cache.csv")
```

## Examples

See [examples.py](examples.py) for detailed examples:
- Basic fetch
- Multiple symbols
- Latest N bars
- Shoonya integration
- DataFrame conversion
- Continuous fetching (polling)
- Technical analysis

## Architecture

```
historicalDataFetcher/
├── __init__.py              # Package entry point
├── base.py                  # Base class and data structures
├── angelone_fetcher.py      # Angel One implementation
├── shoonya_fetcher.py       # Shoonya implementation
├── unified_fetcher.py       # Unified interface
├── examples.py              # Usage examples
└── README.md                # This file
```

### Class Hierarchy

```
BaseHistoricalFetcher (abstract)
├── AngelOneHistoricalFetcher
└── ShoonyaHistoricalFetcher

HistoricalDataFetcher (unified factory)
├── uses AngelOneHistoricalFetcher
└── uses ShoonyaHistoricalFetcher
```

## API Reference

### AngelOneHistoricalFetcher

```python
def fetch(symbol, exchange, symboltoken, interval, from_date=None, to_date=None)
    """Fetch historical data"""

def fetch_multiple_symbols(symbols, interval, from_date=None, to_date=None)
    """Fetch data for multiple symbols"""

def get_latest_data(symbol, exchange, symboltoken, interval, bars=100)
    """Get latest N bars"""

def validate_credentials()
    """Check if session is active"""
```

### ShoonyaHistoricalFetcher

```python
def fetch(exchange, token, interval, from_date=None, to_date=None, symbol=None)
    """Fetch historical data"""

def fetch_multiple_symbols(symbols, interval, from_date=None, to_date=None)
    """Fetch data for multiple symbols"""

def get_latest_data(exchange, token, interval, bars=100, symbol=None)
    """Get latest N bars"""

def validate_credentials()
    """Check if API is available"""
```

### HistoricalDataFetcher (Unified)

```python
def fetch_angleone(symbol, exchange, symboltoken, interval, from_date=None, to_date=None)
    """Fetch from Angel One"""

def fetch_shoonya(exchange, token, interval, from_date=None, to_date=None, symbol=None)
    """Fetch from Shoonya"""

def get_as_dataframe(data)
    """Convert to pandas DataFrame"""

def save_to_csv(data, filename)
    """Save to CSV file"""

def compare_sources(symbol, from_date=None, to_date=None, interval="DAILY")
    """Compare data from both sources"""

def get_status()
    """Get status of all fetchers"""
```

## Troubleshooting

### ImportError: attempted relative import with no known parent package

Run scripts from the workspace root:
```bash
cd e:\WORKSPACE\AngelOne - Copy
python test_historical_fetcher.py
```

Do NOT run scripts directly from within historicalDataFetcher folder.

### ModuleNotFoundError: No module named 'historicalDataFetcher'

Add the workspace to Python path:
```python
import sys
sys.path.insert(0, r'e:\WORKSPACE\AngelOne - Copy')
```

### No data returned

Check:
1. ✓ Angel One session is logged in: `api_helper.is_session_active == True`
2. ✓ Symbol token is correct for Angel One
3. ✓ Date range is valid (to_date > from_date)
4. ✓ Market was open during the requested period

### Angel One session not active

Login first:
```bash
python LoginHelper/angelone/LoginHelper.py
```

## Contributing

To add support for another broker:

1. Create a new file: `{broker_name}_fetcher.py`
2. Extend `BaseHistoricalFetcher`
3. Implement required methods: `fetch()`, `validate_credentials()`
4. Add to `unified_fetcher.py`
5. Update `__init__.py`

## License

(Add your license here)

## Support

For issues or questions:
1. Check the [examples.py](examples.py) for usage patterns
2. Review error logs for specific issues
3. Run `test_historical_fetcher.py` to verify setup

## Changelog

### v1.0.0 (2026-04-19)
- Initial release
- Angel One support
- Shoonya support
- Unified fetcher interface
- DataFrame and CSV export
