"""
Steam Scraper - Production-ready with error handling
Handles edge cases, retries, and validation
"""

import aiohttp
import asyncio
from datetime import datetime
from typing import Dict, Optional, List
import json
import logging
from dataclasses import dataclass, field

# Set up logging
logger = logging.getLogger(__name__)

@dataclass
class SteamGameData:
    """Validated game data with defaults"""
    app_id: int
    name: str = "Unknown Game"
    current_players: int = 0
    price: str = "Unknown"
    positive_reviews: int = 0
    negative_reviews: int = 0
    header_image: str = ""
    last_updated: str = field(default_factory=lambda: datetime.now().isoformat())
    is_valid: bool = True
    error_message: str = ""

class RetryConfig:
    """Configuration for retry behavior"""
    max_retries: int = 3
    initial_delay: float = 1.0
    max_delay: float = 60.0
    exponential_base: float = 2.0

class SteamScraper:
    """Production-ready Steam scraper with error handling"""
    
    def __init__(self, retry_config: RetryConfig = None):
        self.session = None
        self.base_url = "https://store.steampowered.com/api"
        self.retry_config = retry_config or RetryConfig()
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36'
        ]
        self.current_agent_index = 0
        
    async def start(self):
        """Start the scraper session with custom headers"""
        timeout = aiohttp.ClientTimeout(total=30)
        self.session = aiohttp.ClientSession(
            timeout=timeout,
            headers={'User-Agent': self._get_user_agent()}
        )
        
    async def close(self):
        """Clean up when done"""
        if self.session:
            await self.session.close()
    
    def _get_user_agent(self) -> str:
        """Rotate user agents to avoid blocks"""
        agent = self.user_agents[self.current_agent_index]
        self.current_agent_index = (self.current_agent_index + 1) % len(self.user_agents)
        return agent
    
    async def get_game_data(self, app_id: int) -> SteamGameData:
        """
        Get game data with full error handling and retries
        Always returns a SteamGameData object, even on failure
        """
        try:
            # Validate input
            if not isinstance(app_id, int) or app_id <= 0:
                return SteamGameData(
                    app_id=app_id,
                    is_valid=False,
                    error_message=f"Invalid app_id: {app_id}"
                )
            
            # Try to get game info with retries
            game_info = await self._fetch_with_retry(
                self._fetch_game_info,
                app_id
            )
            
            if not game_info:
                return SteamGameData(
                    app_id=app_id,
                    is_valid=False,
                    error_message="Game not found on Steam"
                )
            
            # Extract data with validation
            name = self._safe_get(game_info, 'name', 'Unknown Game')
            price = self._extract_price(game_info)
            header_image = self._safe_get(game_info, 'header_image', '')
            
            # Get player count separately (different API)
            player_count = await self._fetch_with_retry(
                self.get_player_count,
                app_id
            )
            
            # Get review data if available
            positive = self._safe_get_int(game_info, ['recommendations', 'total'], 0)
            negative = 0  # Steam API doesn't separate negative reviews easily
            
            return SteamGameData(
                app_id=app_id,
                name=name,
                current_players=player_count,
                price=price,
                positive_reviews=positive,
                negative_reviews=negative,
                header_image=header_image,
                is_valid=True
            )
            
        except Exception as e:
            logger.error(f"Unexpected error getting game {app_id}: {str(e)}")
            return SteamGameData(
                app_id=app_id,
                is_valid=False,
                error_message=f"Unexpected error: {str(e)}"
            )
    
    async def _fetch_with_retry(self, fetch_func, *args, **kwargs):
        """
        Fetch with exponential backoff retry
        """
        last_error = None
        delay = self.retry_config.initial_delay
        
        for attempt in range(self.retry_config.max_retries):
            try:
                result = await fetch_func(*args, **kwargs)
                if result is not None:
                    return result
            except aiohttp.ClientError as e:
                last_error = e
                logger.warning(f"Network error (attempt {attempt + 1}): {str(e)}")
            except Exception as e:
                last_error = e
                logger.error(f"Unexpected error (attempt {attempt + 1}): {str(e)}")
            
            if attempt < self.retry_config.max_retries - 1:
                await asyncio.sleep(delay)
                delay = min(delay * self.retry_config.exponential_base, self.retry_config.max_delay)
                # Rotate user agent on retry
                self.session.headers['User-Agent'] = self._get_user_agent()
        
        logger.error(f"All retries failed. Last error: {last_error}")
        return None
    
    async def _fetch_game_info(self, app_id: int) -> Optional[Dict]:
        """Fetch game info from Steam Store API"""
        url = f"{self.base_url}/appdetails"
        params = {'appids': app_id}
        
        async with self.session.get(url, params=params) as response:
            if response.status != 200:
                logger.warning(f"Steam API returned status {response.status} for app {app_id}")
                return None
            
            try:
                data = await response.json()
                
                # Steam's weird response format
                if str(app_id) not in data:
                    return None
                
                app_data = data[str(app_id)]
                if not app_data.get('success', False):
                    return None
                
                return app_data.get('data', {})
                
            except json.JSONDecodeError:
                logger.error(f"Invalid JSON response for app {app_id}")
                return None
    
    async def get_player_count(self, app_id: int) -> int:
        """Get current player count with validation"""
        try:
            url = f"https://api.steampowered.com/ISteamUserStats/GetNumberOfCurrentPlayers/v1/"
            params = {'appid': app_id}
            
            async with self.session.get(url, params=params) as response:
                if response.status != 200:
                    return 0
                
                data = await response.json()
                return self._safe_get_int(data, ['response', 'player_count'], 0)
                
        except Exception as e:
            logger.warning(f"Failed to get player count for {app_id}: {str(e)}")
            return 0
    
    def _safe_get(self, data: Dict, path, default=None):
        """Safely get nested dictionary values"""
        if isinstance(path, str):
            path = [path]
        
        current = data
        for key in path:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return default
        return current
    
    def _safe_get_int(self, data: Dict, path, default: int = 0) -> int:
        """Safely get integer from nested path"""
        value = self._safe_get(data, path, default)
        try:
            return int(value)
        except (TypeError, ValueError):
            return default
    
    def _extract_price(self, game_info: Dict) -> str:
        """Extract price with multiple fallbacks"""
        # Check if free to play
        if game_info.get('is_free', False):
            return "Free"
        
        # Try price overview
        price_data = game_info.get('price_overview', {})
        if price_data:
            # Try final_formatted first
            if 'final_formatted' in price_data:
                return price_data['final_formatted']
            # Try initial_formatted
            if 'initial_formatted' in price_data:
                return price_data['initial_formatted']
            # Try to construct from final
            if 'final' in price_data:
                cents = price_data['final']
                return f"${cents / 100:.2f}"
        
        return "Unknown"
    
    async def get_multiple_games(self, app_ids: List[int]) -> List[SteamGameData]:
        """Fetch multiple games efficiently"""
        tasks = [self.get_game_data(app_id) for app_id in app_ids]
        results = await asyncio.gather(*tasks)
        return results


# Data validation helper
def validate_game_data(data: SteamGameData) -> bool:
    """Validate that game data meets minimum requirements"""
    if not data.is_valid:
        return False
    
    # Name should not be empty or just "Unknown Game"
    if not data.name or data.name == "Unknown Game":
        logger.warning(f"Game {data.app_id} has invalid name")
        return False
    
    # Current players should be non-negative
    if data.current_players < 0:
        logger.warning(f"Game {data.app_id} has negative player count")
        return False
    
    return True


# Test function
async def test_scraper():
    """Test with various games including edge cases"""
    scraper = SteamScraper()
    await scraper.start()
    
    test_games = [
        440,    # TF2 - should work
        730,    # CS2 - should work
        999999, # Invalid - should handle gracefully
        753,    # Steam itself - weird edge case
    ]
    
    results = await scraper.get_multiple_games(test_games)
    
    for game in results:
        if game.is_valid:
            print(f"✅ {game.name}: {game.current_players:,} players")
        else:
            print(f"❌ App {game.app_id}: {game.error_message}")
    
    await scraper.close()

if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(level=logging.INFO)
    
    # Run test
    asyncio.run(test_scraper())