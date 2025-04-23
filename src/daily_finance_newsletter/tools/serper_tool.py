from typing import Type
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
import requests
import os

class SerperInput(BaseModel):
    """
    Input schema for the SerperTool.
    'query' is the main search string to pass to serper.dev.
    """
    query: str = Field(..., description="Search query, e.g. 'finance gold silver inflation'")

class SerperTool(BaseTool):
    """
    A custom CrewAI tool that calls the serper.dev API to perform
    Google searches in real-time. The default endpoint returns standard
    results (not specifically news). For more advanced usage,
    see https://serper.dev/ or adapt the URL/payload.
    """

    name: str = "SerperTool"
    description: str = (
        "Perform a Google search via the serper.dev API for real-time results. "
        "Use the 'query' argument for your search string. "
        "Requires 'SERPER_API_KEY' in environment variables."
    )
    args_schema: Type[BaseModel] = SerperInput

    def _run(self, query: str) -> str:
        """
        Execute a Google search for 'query' using serper.dev.
        Returns either a JSON-like string of results or an error message.
        """

        # 1. Retrieve the SERPER_API_KEY from environment / .env file
        api_key = os.getenv("SERPER_API_KEY")
        if not api_key:
            return "Error: SERPER_API_KEY not found in environment."

        # 2. Set the search endpoint (serper.dev). The default is:
        #    https://google.serper.dev/search
        #    For news: https://google.serper.dev/news
        url = "https://google.serper.dev/search"

        # 3. Construct the request payload
        payload = {
            "q": query,       # The query text
            "gl": "us",       # Country code
            "hl": "en",       # Language
            "num": 5          # Number of results (max. 5 in this example)
            # 'time_range': 'd'  # If your Serper plan/endpoint supports date-limiting, you can add it.
        }

        # 4. Set up headers with your API key
        headers = {
            "X-API-KEY": api_key,
            "Content-Type": "application/json"
        }

        try:
            # 5. Make the POST request
            resp = requests.post(url, json=payload, headers=headers, timeout=15)
            resp.raise_for_status()

            # 6. Convert to JSON and return as a string
            data = resp.json()
            return str(data)

        except Exception as e:
            return f"Error calling serper.dev: {str(e)}"
