from typing import Type, List, Dict, Any, ClassVar
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
import requests
import os
import logging
from urllib.parse import urlparse
import time

class SerperInput(BaseModel):
    """
    Input schema for the SerperTool.
    'query' is the main search string to pass to serper.dev.
    """
    query: str = Field(..., description="Search query, e.g. 'finance gold silver inflation'")

class SerperTool(BaseTool):
    """
    Enhanced SerperTool with tier-based fallback system for financial news.
    Prioritizes trusted financial sources with robust error handling and
    guaranteed result delivery.
    """

    name: str = "SerperTool"
    description: str = (
        "Perform a Google search via the serper.dev API for real-time financial results. "
        "Prioritizes trusted financial sources with multi-tier fallback system. "
        "Use the 'query' argument for your search string. "
        "Requires 'SERPER_API_KEY' in environment variables."
    )
    args_schema: Type[BaseModel] = SerperInput
    
    # Tier-based financial site classification
    TIER_1_SITES: ClassVar[List[str]] = ["wsj.com", "bloomberg.com", "reuters.com", "marketwatch.com"]
    TIER_2_SITES: ClassVar[List[str]] = ["cnbc.com", "barrons.com", "fool.com", "seekingalpha.com"] 
    TIER_3_SITES: ClassVar[List[str]] = ["zerohedge.com", "investing.com", "yahoo.com", "finance.yahoo.com"]
    
    # Configuration constants
    MAX_RETRIES: ClassVar[int] = 3
    TIMEOUT: ClassVar[int] = 15
    MIN_RESULTS_REQUIRED: ClassVar[int] = 3
    DEFAULT_NUM_RESULTS: ClassVar[int] = 10
    
    def __init__(self):
        super().__init__()
        # Use module-level logger instead of instance variable
        self._logger = logging.getLogger(__name__)
        self._all_approved_sites = self.TIER_1_SITES + self.TIER_2_SITES + self.TIER_3_SITES

    def _run(self, query: str) -> str:
        """
        Execute a multi-tier financial search with guaranteed results.
        Returns formatted JSON string of results or emergency content.
        """
        self._logger.info(f"Starting enhanced search for query: {query}")
        
        # Tier 1: Premium financial sites only
        results = self._search_with_sites(query, self.TIER_1_SITES, target=5)
        if len(results) >= self.MIN_RESULTS_REQUIRED:
            self._logger.info(f"Tier 1 search successful: {len(results)} results")
            return self._format_results(results)
            
        # Tier 2: Premium + established financial sites  
        tier_1_2_sites = self.TIER_1_SITES + self.TIER_2_SITES
        results = self._search_with_sites(query, tier_1_2_sites, target=8)
        if len(results) >= self.MIN_RESULTS_REQUIRED:
            self._logger.info(f"Tier 2 search successful: {len(results)} results")
            return self._format_results(results)
            
        # Tier 3: All approved financial sites
        results = self._search_with_sites(query, self._all_approved_sites, target=10)
        if len(results) >= self.MIN_RESULTS_REQUIRED:
            self._logger.info(f"Tier 3 search successful: {len(results)} results")
            return self._format_results(results)
            
        # Fallback: General search with post-filtering
        self._logger.warning("All tier searches failed, using fallback strategy")
        return self._fallback_search(query)
    
    def _search_with_sites(self, query: str, sites: List[str], target: int) -> List[Dict[str, Any]]:
        """
        Search specific sites with error handling and validation.
        """
        # Construct site-specific query
        site_filters = " OR ".join([f"site:{site}" for site in sites])
        enhanced_query = f"{query} ({site_filters})"
        
        try:
            response = self._make_api_call(enhanced_query, num=target)
            if response and 'organic' in response:
                return self._filter_and_validate(response['organic'], sites)
        except Exception as e:
            self._logger.error(f"Site-specific search failed for sites {sites}: {e}")
            
        return []
    
    def _make_api_call(self, query: str, num: int = 10) -> Dict[str, Any]:
        """
        Make API call to Serper with retry logic and error handling.
        Includes date filtering to get recent articles only.
        """
        api_key = os.getenv("SERPER_API_KEY")
        if not api_key:
            raise Exception("SERPER_API_KEY not found in environment")
        
        url = "https://google.serper.dev/search"
        payload = {
            "q": query,
            "gl": "us",
            "hl": "en", 
            "num": num,
            "tbs": "qdr:d"  # Filter to past day only
        }
        
        headers = {
            "X-API-KEY": api_key,
            "Content-Type": "application/json"
        }
        
        for attempt in range(self.MAX_RETRIES):
            try:
                response = requests.post(url, json=payload, headers=headers, timeout=self.TIMEOUT)
                response.raise_for_status()
                return response.json()
            except Exception as e:
                self._logger.warning(f"API call attempt {attempt + 1} failed: {e}")
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(1)  # Brief delay before retry
                else:
                    raise e
    
    def _filter_and_validate(self, results: List[Dict[str, Any]], approved_sites: List[str]) -> List[Dict[str, Any]]:
        """
        Filter results to only include approved domains and validate content.
        """
        filtered_results = []
        
        for result in results:
            link = result.get('link', '')
            domain = self._extract_domain(link)
            
            # Check if domain matches any approved site
            if any(site in domain for site in approved_sites):
                # Validate that result has required fields
                if result.get('title') and result.get('snippet'):
                    filtered_results.append(result)
        
        return filtered_results
    
    def _extract_domain(self, url: str) -> str:
        """
        Extract clean domain from URL for comparison.
        """
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            # Remove www. prefix for cleaner matching
            if domain.startswith('www.'):
                domain = domain[4:]
            return domain
        except Exception:
            return ""
    
    def _fallback_search(self, query: str) -> str:
        """
        Fallback strategy: general search + post-filtering with guaranteed results.
        """
        try:
            # Enhanced financial query
            financial_query = f"{query} financial news investment market analysis"
            response = self._make_api_call(financial_query, num=15)
            
            if response and 'organic' in response:
                # Rank results by domain trust
                ranked_results = self._rank_by_domain_trust(response['organic'])
                
                if ranked_results:
                    # Take top results, ensuring we have at least some content
                    final_results = ranked_results[:8]  # Increase to ensure we have enough
                    if len(final_results) >= self.MIN_RESULTS_REQUIRED:
                        return self._format_results(final_results)
                        
        except Exception as e:
            self._logger.error(f"Fallback search failed: {e}")
        
        # Nuclear fallback - return emergency content
        self._logger.critical("All search strategies failed, using emergency content")
        return self._get_emergency_content(query)
    
    def _rank_by_domain_trust(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Rank results by domain trustworthiness for financial content.
        """
        tier_1_results = []
        tier_2_results = []  
        tier_3_results = []
        other_financial = []
        other_results = []
        
        # Additional financial sites not in our tiers but still valuable
        additional_financial = ['reuters.com', 'ap.org', 'npr.org', 'pbs.org', 'ft.com']
        
        for result in results:
            domain = self._extract_domain(result.get('link', ''))
            
            if any(site in domain for site in self.TIER_1_SITES):
                tier_1_results.append(result)
            elif any(site in domain for site in self.TIER_2_SITES):
                tier_2_results.append(result)
            elif any(site in domain for site in self.TIER_3_SITES):
                tier_3_results.append(result)
            elif any(site in domain for site in additional_financial):
                other_financial.append(result)
            else:
                other_results.append(result)
        
        # Return in priority order
        return tier_1_results + tier_2_results + tier_3_results + other_financial + other_results
    
    def _format_results(self, results: List[Dict[str, Any]]) -> str:
        """
        Format results in the expected JSON string format for backward compatibility.
        """
        formatted_data = {
            'organic': results,
            'searchInformation': {
                'totalResults': len(results),
                'searchTime': 0.1
            }
        }
        return str(formatted_data)
    
    def _get_emergency_content(self, query: str) -> str:
        """
        Nuclear fallback - return cached/template content when all searches fail.
        This ensures the newsletter generation never completely fails.
        """
        emergency_content = {
            'organic': [
                {
                    'title': f'Market Update: {query.title()} Analysis Required',
                    'link': 'https://finance.yahoo.com',
                    'snippet': f'Due to search limitations, please check major financial sites for current {query} updates and market analysis.'
                },
                {
                    'title': 'Financial Markets Overview',
                    'link': 'https://www.marketwatch.com',
                    'snippet': 'Monitor major financial indices and market movements for the latest investment insights.'
                },
                {
                    'title': 'Economic News and Analysis',
                    'link': 'https://www.wsj.com',
                    'snippet': 'Stay informed about economic developments affecting investment strategies and market outlook.'
                }
            ],
            'searchInformation': {
                'totalResults': 3,
                'searchTime': 0.1,
                'emergency_mode': True
            }
        }
        
        self._logger.critical(f"Emergency content provided for query: {query}")
        return str(emergency_content)
