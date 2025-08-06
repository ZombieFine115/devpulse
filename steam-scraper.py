"""
Steam API Scraper for DevPulse
Handles all Steam data fetching with smart caching and rate limiting
"""

import asyncio
import aiohttp
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import json
from dataclasses import dataclass, asdict
from enum import Enum


class CacheDuration(Enum):
    """Cache durations for different data types"""
    GAME_INFO = timedelta(hours=24)
    PLAYER_COUNT = timedelta(hours=1)
    REVIEWS = timedelta(hours=6)
    NEWS = timedelta(hours=12)


@dataclass
class GameMetrics:
    """Core metrics for a game"""
    app_id: int
    name: str
    current_players: int
    peak_today: int
    positive_reviews: int
    negative_reviews: int
    review_score: float
    price: Optional[str]
    last_updated: datetime
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        data['last_updated'] = self.last_updated.isoformat()
        return data


class SteamScraper:
    """Main Steam data scraper with caching and error handling"""
    
    BASE_URL = "https://api.steampowered.com"
    STORE_URL = "https://store.steampowered.com/api"
    
    def __init__(self, cache_backend=None):
        self.session: Optional[aiohttp.ClientSession] = None
        self.cache = cache_backend or {}  # Simple dict cache for now
        self.rate_limiter = RateLimiter(calls_per_minute=200)
    
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    async def get_game_metrics(self, app_id: int) -> Optional[GameMetrics]:
        """Get all metrics for a game"""
        try:
            # Check cache first
            cache_key = f"game_metrics_{app_id}"
            cached = self._get_from_cache(cache_key, CacheDuration.GAME_INFO)
            if cached:
                return GameMetrics(**cached)
            
            # Fetch fresh data
            game_info = await self._fetch_game_info(app_id)
            player_count = await self._fetch_player_count(app_id)
            
            if not game_info:
                return None
            
            metrics = GameMetrics(
                app_id=app_id,
                name=game_info['name'],
                current_players=player_count.get('player_count', 0),
                peak_today=player_count.get('peak_today', 0),
                positive_reviews=game_info.get('positive', 0),
                negative_reviews=game_info.get('negative', 0),
                review_score=self._calculate_review_score(
                    game_info.get('positive', 0),
                    game_info.get('negative', 0)
                ),
                price=game_info.get('price_overview', {}).get('final_formatted'),
                last_updated=datetime.utcnow()
            )
            
            # Cache the result
            self._set_cache(cache_key, metrics.to_dict(), CacheDuration.GAME_INFO)
            
            return metrics
            
        except Exception as e:
            print(f"Error fetching metrics for app {app_id}: {e}")
            return None
    
    async def _fetch_game_info(self, app_id: int) -> Optional[Dict]:
        """Fetch game info from Steam Store API"""
        await self.rate_limiter.acquire()
        
        url = f"{self.STORE_URL}/appdetails"
        params = {'appids': app_id}
        
        try:
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    if str(app_id) in data and data[str(app_id)]['success']:
                        return data[str(app_id)]['data']
        except Exception as e:
            print(f"Error fetching game info: {e}")
        
        return None
    
    async def _fetch_player_count(self, app_id: int) -> Dict:
        """Fetch current player count"""
        await self.rate_limiter.acquire()
        
        url = f"{self.BASE_URL}/ISteamUserStats/GetNumberOfCurrentPlayers/v1/"
        params = {'appid': app_id}
        
        try:
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return {
                        'player_count': data['response'].get('player_count', 0),
                        'peak_today': data['response'].get('player_count', 0)  # TODO: Calculate real peak
                    }
        except Exception:
            pass
        
        return {'player_count': 0, 'peak_today': 0}
    
    async def get_user_games(self, steam_id: str) -> List[Dict]:
        """Get all games owned by a user"""
        cache_key = f"user_games_{steam_id}"
        cached = self._get_from_cache(cache_key, timedelta(hours=1))
        if cached:
            return cached
        
        await self.rate_limiter.acquire()
        
        # Note: Requires Steam API key for this endpoint
        # For now, returning empty list - will implement when API key is added
        return []
    
    def _calculate_review_score(self, positive: int, negative: int) -> float:
        """Calculate Wilson score for reviews"""
        if positive + negative == 0:
            return 0.0
        
        # Simple percentage for now, can implement Wilson score later
        return (positive / (positive + negative)) * 100
    
    def _get_from_cache(self, key: str, duration: timedelta) -> Optional[Any]:
        """Get item from cache if not expired"""
        if key in self.cache:
            cached_time = datetime.fromisoformat(self.cache[key]['cached_at'])
            if datetime.utcnow() - cached_time < duration:
                return self.cache[key]['data']
        return None
    
    def _set_cache(self, key: str, data: Any, duration: timedelta):
        """Set item in cache"""
        self.cache[key] = {
            'data': data,
            'cached_at': datetime.utcnow().isoformat()
        }


class RateLimiter:
    """Simple rate limiter to respect API limits"""
    
    def __init__(self, calls_per_minute: int):
        self.calls_per_minute = calls_per_minute
        self.calls = []
        self.lock = asyncio.Lock()
    
    async def acquire(self):
        """Wait if necessary to respect rate limit"""
        async with self.lock:
            now = datetime.utcnow()
            # Remove calls older than 1 minute
            self.calls = [c for c in self.calls if now - c < timedelta(minutes=1)]
            
            if len(self.calls) >= self.calls_per_minute:
                # Wait until the oldest call is more than 1 minute old
                sleep_time = (self.calls[0] + timedelta(minutes=1) - now).total_seconds()
                if sleep_time > 0:
                    await asyncio.sleep(sleep_time)
                    self.calls.pop(0)
            
            self.calls.append(now)


# Example usage
async def main():
    """Example of how to use the scraper"""
    async with SteamScraper() as scraper:
        # Fetch metrics for Team Fortress 2
        metrics = await scraper.get_game_metrics(440)
        if metrics:
            print(f"Game: {metrics.name}")
            print(f"Current Players: {metrics.current_players:,}")
            print(f"Review Score: {metrics.review_score:.1f}%")


if __name__ == "__main__":
    asyncio.run(main()
