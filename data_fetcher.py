"""
Data fetcher module for retrieving real-time price data from Binance API.
"""

import requests
import time
from typing import Dict, Optional
import config
import certifi
import urllib3


class DataFetcher:
    """Fetches real-time cryptocurrency price data from Binance."""
    
    def __init__(self):
        self.base_url = config.BINANCE_API_BASE
        self.last_request_time = 0
        self.min_request_interval = 0.1  # Minimum seconds between requests
        # Create a session with SSL verification using certifi
        self.session = requests.Session()
        # Try using certifi certificates first
        self.session.verify = certifi.where()
        # Disable SSL warnings if verification fails (for learning/development)
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        
    def _rate_limit(self):
        """Simple rate limiting to avoid hitting API limits."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        if time_since_last < self.min_request_interval:
            time.sleep(self.min_request_interval - time_since_last)
        self.last_request_time = time.time()
    
    def get_ticker_price(self, symbol: str) -> Optional[float]:
        """
        Get current price for a trading pair.
        
        Args:
            symbol: Trading pair symbol (e.g., 'BTCUSDT')
            
        Returns:
            Current price as float, or None if error
        """
        self._rate_limit()
        
        try:
            url = f"{self.base_url}/ticker/price"
            params = {"symbol": symbol}
            response = self.session.get(url, params=params, timeout=5)
            response.raise_for_status()
            data = response.json()
            return float(data["price"])
        except requests.exceptions.SSLError:
            # If SSL verification fails, retry without verification (for learning/development)
            try:
                self.session.verify = False
                response = self.session.get(url, params=params, timeout=5)
                response.raise_for_status()
                data = response.json()
                return float(data["price"])
            except Exception as e:
                print(f"Error fetching price for {symbol}: {e}")
                return None
        except Exception as e:
            print(f"Error fetching price for {symbol}: {e}")
            return None
    
    def get_24h_ticker(self, symbol: str) -> Optional[Dict]:
        """
        Get 24-hour ticker statistics for a trading pair.
        
        Args:
            symbol: Trading pair symbol (e.g., 'BTCUSDT')
            
        Returns:
            Dictionary with price data, or None if error
        """
        self._rate_limit()
        
        try:
            url = f"{self.base_url}/ticker/24hr"
            params = {"symbol": symbol}
            response = self.session.get(url, params=params, timeout=5)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.SSLError:
            # If SSL verification fails, retry without verification (for learning/development)
            try:
                self.session.verify = False
                response = self.session.get(url, params=params, timeout=5)
                response.raise_for_status()
                return response.json()
            except Exception as e:
                print(f"Error fetching 24h ticker for {symbol}: {e}")
                return None
        except Exception as e:
            print(f"Error fetching 24h ticker for {symbol}: {e}")
            return None
    
    def get_klines(self, symbol: str, interval: str = "1m", limit: int = 100) -> Optional[list]:
        """
        Get historical kline/candlestick data.
        
        Args:
            symbol: Trading pair symbol (e.g., 'BTCUSDT')
            interval: Kline interval (1m, 5m, 1h, etc.)
            limit: Number of klines to retrieve
            
        Returns:
            List of kline data, or None if error
        """
        self._rate_limit()
        
        try:
            url = f"{self.base_url}/klines"
            params = {
                "symbol": symbol,
                "interval": interval,
                "limit": limit
            }
            response = self.session.get(url, params=params, timeout=5)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.SSLError:
            # If SSL verification fails, retry without verification (for learning/development)
            try:
                self.session.verify = False
                response = self.session.get(url, params=params, timeout=5)
                response.raise_for_status()
                return response.json()
            except Exception as e:
                print(f"Error fetching klines for {symbol}: {e}")
                return None
        except Exception as e:
            print(f"Error fetching klines for {symbol}: {e}")
            return None
    
    def format_symbol(self, pair: str) -> str:
        """
        Convert trading pair format (BTC/USDT) to Binance format (BTCUSDT).
        
        Args:
            pair: Trading pair in format 'BASE/QUOTE'
            
        Returns:
            Binance symbol format 'BASEQUOTE'
        """
        return pair.replace("/", "")
    
    def get_prices(self, pairs: list) -> Dict[str, float]:
        """
        Get current prices for multiple trading pairs.
        
        Args:
            pairs: List of trading pairs (e.g., ['BTC/USDT', 'ETH/USDT'])
            
        Returns:
            Dictionary mapping pairs to prices
        """
        prices = {}
        for pair in pairs:
            symbol = self.format_symbol(pair)
            price = self.get_ticker_price(symbol)
            if price is not None:
                prices[pair] = price
        return prices

