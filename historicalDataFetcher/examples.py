"""
Historical Data Fetcher Examples
Demonstrates usage of HistoricalDataFetcher with both Angel One and Shoonya APIs
"""

import sys
import os
from datetime import datetime, timedelta

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from historicalDataFetcher import (
        HistoricalDataFetcher,
        AngelOneHistoricalFetcher,
        ShoonyaHistoricalFetcher,
        Interval
    )
except ImportError:
    # Fallback for direct script execution
    from historicalDataFetcher.base import Interval, HistoricalDataPoint
    from historicalDataFetcher.angelone_fetcher import AngelOneHistoricalFetcher
    from historicalDataFetcher.shoonya_fetcher import ShoonyaHistoricalFetcher
    from historicalDataFetcher.unified_fetcher import HistoricalDataFetcher


# ============================================================================
# EXAMPLE 1: Fetch Angel One Historical Data
# ============================================================================

def example_angelone_basic():
    """
    Fetch historical candle data from Angel One
    """
    print("\n" + "="*70)
    print("EXAMPLE 1: Angel One - Basic Historical Data Fetch")
    print("="*70 + "\n")
    
    # Assuming you have initialized AngelOneApiHelper and logged in
    from LoginHelper.angelone import get_api_instance
    
    try:
        # Get Angel One API instance
        api_helper = get_api_instance()
        
        if not api_helper or not api_helper.is_session_active:
            print("✗ Angel One session not active")
            return
        
        # Create fetcher
        fetcher = AngelOneHistoricalFetcher(api_helper, debug=True)
        
        # Fetch SBIN daily data for last 30 days
        data = fetcher.fetch(
            symbol="SBIN-EQ",
            exchange="NSE",
            symboltoken="3045",
            interval=Interval.DAILY,
            from_date=datetime.now() - timedelta(days=30),
            to_date=datetime.now()
        )
        
        if data:
            print(f"\n✓ Fetched {len(data)} candles\n")
            print("First 5 candles:")
            for point in data[:5]:
                print(f"  {point.date} {point.time}: O={point.open}, H={point.high}, L={point.low}, C={point.close}")
            print("\n...")
            print("\nLast 5 candles:")
            for point in data[-5:]:
                print(f"  {point.date} {point.time}: O={point.open}, H={point.high}, L={point.low}, C={point.close}")
        else:
            print("✗ No data returned")
            
    except Exception as e:
        print(f"✗ Error: {e}")


def example_angelone_multiple_symbols():
    """
    Fetch historical data for multiple Angel One symbols
    """
    print("\n" + "="*70)
    print("EXAMPLE 2: Angel One - Multiple Symbols")
    print("="*70 + "\n")
    
    from LoginHelper.angelone import get_api_instance
    
    try:
        api_helper = get_api_instance()
        
        if not api_helper or not api_helper.is_session_active:
            print("✗ Angel One session not active")
            return
        
        fetcher = AngelOneHistoricalFetcher(api_helper, debug=True)
        
        # Define multiple symbols for Angel One
        # You need to get symboltoken from Angel One symbol master
        symbols = [
            {"symbol": "SBIN-EQ", "exchange": "NSE", "symboltoken": "3045"},
            {"symbol": "INFY-EQ", "exchange": "NSE", "symboltoken": "1594"},
            {"symbol": "RELIANCE-EQ", "exchange": "NSE", "symboltoken": "2885"},
        ]
        
        # Fetch data for all symbols
        results = fetcher.fetch_multiple_symbols(
            symbols=symbols,
            interval=Interval.DAILY,
            from_date=datetime.now() - timedelta(days=30),
            to_date=datetime.now()
        )
        
        print(f"\n✓ Fetched data for {len(results)} symbols:\n")
        for symbol, data in results.items():
            if data:
                print(f"  {symbol}: {len(data)} candles")
                if data:
                    print(f"    Latest: {data[-1].date} Close={data[-1].close}")
            else:
                print(f"  {symbol}: No data")
                
    except Exception as e:
        print(f"✗ Error: {e}")


def example_angelone_latest_bars():
    """
    Fetch latest N bars from Angel One
    """
    print("\n" + "="*70)
    print("EXAMPLE 3: Angel One - Latest N Bars")
    print("="*70 + "\n")
    
    from LoginHelper.angelone import get_api_instance
    
    try:
        api_helper = get_api_instance()
        
        if not api_helper or not api_helper.is_session_active:
            print("✗ Angel One session not active")
            return
        
        fetcher = AngelOneHistoricalFetcher(api_helper, debug=True)
        
        # Get latest 50 hourly candles
        data = fetcher.get_latest_data(
            symbol="SBIN-EQ",
            exchange="NSE",
            symboltoken="3045",
            interval=Interval.HOURLY,
            bars=50
        )
        
        if data:
            print(f"\n✓ Fetched latest {len(data)} hourly candles\n")
            for point in data[-10:]:
                print(f"  {point.datetime}: O={point.open}, H={point.high}, L={point.low}, C={point.close}")
        else:
            print("✗ No data returned")
            
    except Exception as e:
        print(f"✗ Error: {e}")


# ============================================================================
# EXAMPLE 4: Fetch Shoonya Historical Data
# ============================================================================

def example_shoonya_basic():
    """
    Fetch historical data from Shoonya
    """
    print("\n" + "="*70)
    print("EXAMPLE 4: Shoonya - Basic Historical Data Fetch")
    print("="*70 + "\n")
    
    # Assuming you have Shoonya API initialized
    try:
        from NorenRestApi import NorenApi
        
        # Initialize Shoonya API
        api = NorenApi(
            host='https://api.shoonya.com/NorenWClientTP/',
            websocket='wss://api.shoonya.com/NorenWClientTP/',
            debug=True
        )
        
        # Would need login here - credentials required
        # This is just for demonstration
        
        fetcher = ShoonyaHistoricalFetcher(api, debug=True)
        
        # Fetch NIFTY data
        data = fetcher.fetch(
            exchange="NFO",
            token="99926000",  # NIFTY token in Shoonya
            interval=Interval.DAILY,
            symbol="NIFTY-50",
            from_date=datetime.now() - timedelta(days=30),
            to_date=datetime.now()
        )
        
        if data:
            print(f"\n✓ Fetched {len(data)} candles\n")
            for point in data[:5]:
                print(f"  {point.date}: O={point.open}, H={point.high}, L={point.low}, C={point.close}")
        else:
            print("✗ No data returned")
            
    except Exception as e:
        print(f"✗ Error: {e}")


# ============================================================================
# EXAMPLE 5: Unified Fetcher - Both Sources
# ============================================================================

def example_unified_fetcher():
    """
    Use unified fetcher with both Angel One and Shoonya
    """
    print("\n" + "="*70)
    print("EXAMPLE 5: Unified Fetcher - Both Sources")
    print("="*70 + "\n")
    
    from LoginHelper.angelone import get_api_instance
    
    try:
        # Initialize Angel One
        angleone_api = get_api_instance()
        
        # For Shoonya, you would initialize separately
        # shoonya_api = NorenApi(...)
        
        # Create unified fetcher
        fetcher = HistoricalDataFetcher(
            angleone_api_helper=angleone_api,
            shoonya_api=None,  # Would be shoonya_api if available
            debug=True
        )
        
        # Check status
        status = fetcher.get_status()
        print("Fetcher Status:")
        print(f"  Angel One: {status['angleone']}")
        print(f"  Shoonya: {status['shoonya']}\n")
        
        # Fetch from Angel One
        if status['angleone']['initialized']:
            data = fetcher.fetch_angleone(
                symbol="SBIN-EQ",
                exchange="NSE",
                symboltoken="3045",
                interval="DAILY"
            )
            
            if data:
                print(f"✓ Fetched {len(data)} candles from Angel One")
            
    except Exception as e:
        print(f"✗ Error: {e}")


# ============================================================================
# EXAMPLE 6: Convert to DataFrame and Save to CSV
# ============================================================================

def example_save_to_csv():
    """
    Fetch data and save to CSV using pandas
    """
    print("\n" + "="*70)
    print("EXAMPLE 6: Save Historical Data to CSV")
    print("="*70 + "\n")
    
    from LoginHelper.angelone import get_api_instance
    
    try:
        api_helper = get_api_instance()
        
        if not api_helper or not api_helper.is_session_active:
            print("✗ Angel One session not active")
            return
        
        fetcher = AngelOneHistoricalFetcher(api_helper, debug=True)
        
        # Fetch data
        data = fetcher.fetch(
            symbol="SBIN-EQ",
            exchange="NSE",
            symboltoken="3045",
            interval=Interval.DAILY,
            from_date=datetime.now() - timedelta(days=30),
            to_date=datetime.now()
        )
        
        if data:
            # Create unified fetcher for utilities
            unified = HistoricalDataFetcher(angleone_api_helper=api_helper)
            
            # Convert to DataFrame
            df = unified.get_as_dataframe(data)
            print(f"\n✓ DataFrame shape: {df.shape}")
            print(f"\nDataFrame columns: {list(df.columns)}\n")
            print(df.head())
            
            # Save to CSV
            csv_file = "historical_data_sbin.csv"
            if unified.save_to_csv(data, csv_file):
                print(f"\n✓ Data saved to {csv_file}")
            
    except Exception as e:
        print(f"✗ Error: {e}")


# ============================================================================
# EXAMPLE 7: Real-time Update Pattern
# ============================================================================

def example_continuous_fetch():
    """
    Continuously fetch updated data (polling pattern)
    """
    print("\n" + "="*70)
    print("EXAMPLE 7: Continuous Data Fetching (Polling)")
    print("="*70 + "\n")
    
    from LoginHelper.angelone import get_api_instance
    import time
    
    try:
        api_helper = get_api_instance()
        
        if not api_helper or not api_helper.is_session_active:
            print("✗ Angel One session not active")
            return
        
        fetcher = AngelOneHistoricalFetcher(api_helper, debug=False)
        
        print("Fetching latest 10 1-minute candles every 60 seconds...\n")
        print("Press Ctrl+C to stop\n")
        
        iteration = 0
        while iteration < 3:  # Demo: only 3 iterations
            iteration += 1
            
            # Fetch latest 10 minute candles
            data = fetcher.get_latest_data(
                symbol="SBIN-EQ",
                exchange="NSE",
                symboltoken="3045",
                interval=Interval.ONE_MINUTE,
                bars=10
            )
            
            if data:
                latest = data[-1]
                print(f"[{datetime.now().strftime('%H:%M:%S')}] SBIN: Close={latest.close}, "
                      f"High={latest.high}, Low={latest.low}")
                
                # In real scenario, wait before next fetch
                if iteration < 3:
                    time.sleep(30)  # Wait 30 seconds (demo)
        
    except KeyboardInterrupt:
        print("\nStopped")
    except Exception as e:
        print(f"✗ Error: {e}")


# ============================================================================
# EXAMPLE 8: Data Analysis
# ============================================================================

def example_data_analysis():
    """
    Analyze historical data (calculate indicators)
    """
    print("\n" + "="*70)
    print("EXAMPLE 8: Historical Data Analysis")
    print("="*70 + "\n")
    
    from LoginHelper.angelone import get_api_instance
    
    try:
        api_helper = get_api_instance()
        
        if not api_helper or not api_helper.is_session_active:
            print("✗ Angel One session not active")
            return
        
        fetcher = AngelOneHistoricalFetcher(api_helper, debug=True)
        unified = HistoricalDataFetcher(angleone_api_helper=api_helper)
        
        # Fetch data
        data = fetcher.fetch(
            symbol="SBIN-EQ",
            exchange="NSE",
            symboltoken="3045",
            interval=Interval.DAILY,
            from_date=datetime.now() - timedelta(days=90),
            to_date=datetime.now()
        )
        
        if not data:
            print("✗ No data")
            return
        
        # Convert to DataFrame
        df = unified.get_as_dataframe(data)
        
        print(f"\n✓ Fetched {len(df)} daily candles\n")
        
        # Calculate indicators
        df['SMA_20'] = df['close'].rolling(window=20).mean()
        df['SMA_50'] = df['close'].rolling(window=50).mean()
        df['daily_return'] = df['close'].pct_change() * 100
        df['highlow_range'] = ((df['high'] - df['low']) / df['low'] * 100)
        
        print("Statistics:")
        print(f"  Close Price: Min={df['close'].min():.2f}, Max={df['close'].max():.2f}, Mean={df['close'].mean():.2f}")
        print(f"  Volume: Total={df['volume'].sum():.0f}, Avg={df['volume'].mean():.0f}")
        print(f"  Daily Return: Mean={df['daily_return'].mean():.4f}%, Std={df['daily_return'].std():.4f}%")
        print(f"  High-Low Range: Mean={df['highlow_range'].mean():.4f}%\n")
        
        print("Last 10 days with indicators:")
        print(df[['date', 'open', 'high', 'low', 'close', 'SMA_20', 'SMA_50', 'daily_return']].tail(10).to_string())
        
    except Exception as e:
        print(f"✗ Error: {e}")


# ============================================================================
# Main Entry Point
# ============================================================================

if __name__ == "__main__":
    print("\n" + "="*70)
    print("HISTORICAL DATA FETCHER - EXAMPLES")
    print("="*70)
    
    print("\nAvailable Examples:")
    print("  1. Angel One - Basic Fetch")
    print("  2. Angel One - Multiple Symbols")
    print("  3. Angel One - Latest N Bars")
    print("  4. Shoonya - Basic Fetch")
    print("  5. Unified Fetcher")
    print("  6. Save to CSV")
    print("  7. Continuous Fetching")
    print("  8. Data Analysis")
    
    print("\nNote: Ensure you have:")
    print("  - Angel One credentials configured in config/default.json")
    print("  - Logged in successfully to Angel One")
    print("  - (Optional) Shoonya credentials for Shoonya examples")
    
    # Uncomment to run specific example:
    # example_angelone_basic()
    # example_angelone_multiple_symbols()
    # example_angelone_latest_bars()
    # example_shoonya_basic()
    # example_unified_fetcher()
    # example_save_to_csv()
    # example_continuous_fetch()
    # example_data_analysis()

