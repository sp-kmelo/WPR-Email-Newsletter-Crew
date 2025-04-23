from typing import Type, Optional
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
import yfinance as yf

# Feel free to customize this list to include the symbols you want by default
DEFAULT_SYMBOLS = [
    "GC=F",   # Gold
    "SI=F",   # Silver
    "^IXIC",  # Nasdaq
    "^GSPC",  # S&P 500
    "^DJI",   # Dow
    "^RUT",   # Russell 2000
    "^TNX",   # 10-Year Treasury Yield
    "CL=F"    # Crude Oil (WTI)
]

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
        "e.g. gold, silver, indices, etc."
    )
    args_schema: Type[BaseModel] = MarketDataInput

    def _run(self, symbols: Optional[str] = None) -> str:
        """
        Fetch market data for the given symbols (or default) and return
        the 'day-before' close (previous trading day). 
        """
        # 1. Determine which symbols to use.
        if not symbols or symbols.strip() == "":
            symbol_list = DEFAULT_SYMBOLS
        else:
            symbol_list = [s.strip() for s in symbols.split(",")]

        results = []

        # 2. For each symbol, fetch data using yfinance
        for symbol in symbol_list:
            try:
                ticker = yf.Ticker(symbol)
                # Fetch the last two trading days of data
                data = ticker.history(period="2d")
                if data.empty or len(data) < 2:
                    results.append(f"{symbol}: Not enough data for yesterday's close.")
                else:
                    # 'iloc[-2]' = second-to-last row = previous trading day's close
                    day_before_close = data["Close"].iloc[-2]
                    results.append(f"{symbol}: Yesterday's Close = ${day_before_close:.2f}")
            except Exception as e:
                results.append(f"{symbol}: Error fetching data ({str(e)})")

        # 3. Combine results into a newline-separated string
        return "\n".join(results)

if __name__ == "__main__":
    # Create an instance of the tool
    tool = MarketDataTool()
    
    # Call the tool WITHOUT specifying symbols (uses default)
    output_default = tool.run()
    print("=== DEFAULT SYMBOLS (Day-Before Close) ===")
    print(output_default, "\n")
    
    # Call the tool WITH custom symbols
    custom_symbols = "GC=F, SI=F, ^IXIC"
    output_custom = tool.run(argument=custom_symbols)
    print("=== CUSTOM SYMBOLS (Day-Before Close) ===")
    print(output_custom)
