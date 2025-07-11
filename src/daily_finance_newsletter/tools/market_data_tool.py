from typing import Type, Optional
import os
import time
import requests
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from alpha_vantage.timeseries import TimeSeries

# Define symbols for different data sources
# Metals to use GoldAPI.io
GOLDAPI_SYMBOLS = ["GC=F", "SI=F"]  # Gold and Silver

# Mapping for metals to GoldAPI format
GOLDAPI_MAPPING = {
    "GC=F": "XAU",  # Gold
    "SI=F": "XAG",  # Silver
}

# Symbol mapping for Alpha Vantage (for non-metal assets)
ALPHA_VANTAGE_MAPPING = {
    # Crude Oil
    "CL=F": "USO",      # Crude Oil (using United States Oil Fund ETF as proxy)
    
    # Indices - Use ETFs that track these indices
    "^IXIC": "QQQ",     # Nasdaq (using Invesco QQQ Trust ETF as proxy)
    "^GSPC": "SPY",     # S&P 500 (using SPDR S&P 500 ETF as proxy)
    "^DJI": "DIA",      # Dow (using SPDR Dow Jones Industrial Average ETF as proxy)
    "^RUT": "IWM",      # Russell 2000 (using iShares Russell 2000 ETF as proxy)
    
    # Treasuries
    "^TNX": "TLT",      # 10-Year Treasury (using iShares 20+ Year Treasury Bond ETF as proxy)
}

# Default symbols to fetch if none are provided
DEFAULT_SYMBOLS = GOLDAPI_SYMBOLS + list(ALPHA_VANTAGE_MAPPING.keys())

# Multipliers for converting ETF prices to index values (rough approximations)
INDEX_MULTIPLIERS = {
    "^IXIC": 30,   # Nasdaq from QQQ
    "^GSPC": 10,   # S&P 500 from SPY
    "^DJI": 100,   # Dow from DIA
}

class MarketDataInput(BaseModel):
    """
    If no 'symbols' string is provided, we'll use the DEFAULT_SYMBOLS.
    Otherwise, pass a comma-separated list (e.g. 'GC=F, SI=F, ^IXIC').
    """
    symbols: Optional[str] = Field(
        None,
        description="Comma-separated list of market symbols to fetch data for. "
                    "If not provided, default symbols are used."
    )

class MarketDataTool(BaseTool):
    name: str = "MarketDataTool"
    description: str = (
        "Fetches the previous trading day's close for specified market symbols, "
        "using specialized APIs for different asset types."
    )
    args_schema: Type[BaseModel] = MarketDataInput

    def _run(self, symbols: Optional[str] = None) -> str:
        """
        Fetch market data for the given symbols (or default) using the appropriate
        API for each asset type:
        - Gold and Silver: GoldAPI.io
        - Other assets: Alpha Vantage
        """
        # Determine which symbols to use
        if not symbols or symbols.strip() == "":
            symbol_list = DEFAULT_SYMBOLS
        else:
            symbol_list = [s.strip() for s in symbols.split(",")]

        results = []

        # Process symbols for Gold API (precious metals)
        goldapi_symbols = [s for s in symbol_list if s in GOLDAPI_SYMBOLS]
        if goldapi_symbols:
            metal_results = self._fetch_metals_data(goldapi_symbols)
            results.extend(metal_results)

        # Process symbols for Alpha Vantage (everything else)
        alphavantage_symbols = [s for s in symbol_list if s not in GOLDAPI_SYMBOLS]
        if alphavantage_symbols:
            av_results = self._fetch_alphavantage_data(alphavantage_symbols)
            results.extend(av_results)

        # Combine results into a newline-separated string
        return "\n".join(results)

    def _fetch_metals_data(self, symbols):
        """Fetch data for precious metals using GoldAPI.io"""
        results = []
        
        # Get API key from environment or use the provided one
        api_key = os.getenv("GOLDAPI_API_KEY", "goldapi-q88y5smalrvtrw-io")
        
        # Set up headers for API request
        headers = {
            'x-access-token': api_key,
            'Content-Type': 'application/json'
        }
        
        for symbol in symbols:
            try:
                # Map the symbol to GoldAPI format
                metal_symbol = GOLDAPI_MAPPING.get(symbol, symbol)
                
                # Build the URL for the current metal
                url = f"https://www.goldapi.io/api/{metal_symbol}/USD"
                
                # Make the API request
                response = requests.get(url, headers=headers)
                
                # Check for successful response
                if response.status_code == 200:
                    data = response.json()
                    
                    # Extract price information
                    price = data.get('price', 0)
                    ch_24h_pct = data.get('ch_24h_pct', 0)  # 24-hour percentage change
                    
                    # Format the change string
                    if ch_24h_pct:
                        change_str = f" ({ch_24h_pct:+.2f}%)"
                    else:
                        change_str = ""
                    
                    # Format the result
                    results.append(f"{symbol}: Yesterday's Close = ${price:.2f}{change_str}")
                else:
                    results.append(f"{symbol}: Data unavailable (API status: {response.status_code})")
                
            except Exception as e:
                results.append(f"{symbol}: Data unavailable")
            
            # Add a delay between requests to respect API limits
            time.sleep(1)
            
        return results

    def _fetch_alphavantage_data(self, symbols):
        """Fetch data for non-metal assets using Alpha Vantage"""
        results = []
        
        # Get API key from environment or fallback to default
        api_key = os.getenv("ALPHA_VANTAGE_API_KEY", "NZOCNJ1BZP0YQ3PT")
        
        # Initialize Alpha Vantage TimeSeries
        ts = TimeSeries(key=api_key, output_format='pandas')
        
        for symbol in symbols:
            try:
                # Map the symbol to Alpha Vantage compatible symbol
                av_symbol = ALPHA_VANTAGE_MAPPING.get(symbol, symbol)
                
                # Fetch daily data
                data, meta_data = ts.get_daily(symbol=av_symbol, outputsize='compact')
                
                if data.empty or len(data) < 2:
                    results.append(f"{symbol}: Not enough data for yesterday's close.")
                    continue
                
                # Get the second-to-last row (yesterday's close)
                day_before_close = data["4. close"].iloc[-2]
                day_before_open = data["1. open"].iloc[-2]
                
                # Calculate percentage change
                if day_before_open != 0:
                    percent_change = ((day_before_close - day_before_open) / day_before_open) * 100
                    change_str = f" ({percent_change:+.2f}%)"  # Added + sign for positive changes
                else:
                    change_str = ""
                
                # Format differently based on symbol type
                if symbol == "^TNX":
                    # For Treasury Bond ETF, derive yield approximation
                    yield_approx = 100.0 / day_before_close * 3.0  # Rough approximation
                    results.append(f"{symbol}: Yesterday's Close = {yield_approx:.2f}%{change_str}")
                    
                elif symbol in INDEX_MULTIPLIERS:
                    # Apply multiplier for indices to convert from ETF to index value
                    multiplier = INDEX_MULTIPLIERS[symbol]
                    index_value = day_before_close * multiplier
                    results.append(f"{symbol}: Yesterday's Close = ${index_value:.2f}{change_str}")
                    
                else:
                    # Regular stocks/ETFs without adjustments
                    results.append(f"{symbol}: Yesterday's Close = ${day_before_close:.2f}{change_str}")
            
            except Exception as e:
                results.append(f"{symbol}: Data unavailable")
            
            # Add delay to avoid rate limiting
            time.sleep(0.35)
            
        return results

if __name__ == "__main__":
    # Create an instance of the tool
    tool = MarketDataTool()
    
    # Call the tool WITHOUT specifying symbols (uses default)
    output_default = tool.run()
    print("=== DEFAULT SYMBOLS (Latest Market Data) ===")
    print(output_default, "\n")
    
    # Call the tool WITH custom symbols
    custom_symbols = "GC=F, SI=F, ^IXIC"
    output_custom = tool.run(argument=custom_symbols)
    print("=== CUSTOM SYMBOLS (Latest Market Data) ===")
    print(output_custom)