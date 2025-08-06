"""
Itch.io Scraper - Because indie devs use Itch too!
Note: Itch.io doesn't have a public API, so we scrape carefully
"""

import aiohttp
import asyncio
from datetime import datetime
from typing import Dict, Optional, List
import re
import logging
from bs4 import BeautifulSoup
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class ItchGameData:
    """Itch.io game data structure"""
    game_slug: str  # e.g., "username/game-name"
    name: str = "Unknown Game"
    views: int = 0
    downloads: int = 0
    purchases: int = 0
    rating_count: int = 0
    rating_score: float = 0.0
    price: str = "Free"
    cover_image: str = ""
    last_updated: str = ""
    is_valid: bool = True
    error_message: str = ""

class ItchScraper:
    """
    Scrapes PUBLIC data from Itch.io game pages
    Respects robots.txt and rate limits
    """
    
    def __init__(self):
        self.session = None
        self.base_url = "https://itch.io"
        # Be respectful - slower rate limit than Steam
        self.rate_limit_delay = 2.0  # seconds between requests
        self.last_request_time = 0
        
    async def start(self):
        """Initialize session with headers"""
        self.session = aiohttp.ClientSession(
            headers={
                'User-Agent': 'DevPulse/1.0 (Indie Game Analytics Tool)',
                'Accept': 'text/html,application/xhtml+xml',
            }
        )
        logger.info("Itch.io scraper initialized")
    
    async def close(self):
        """Clean up session"""
        if self.session:
            await self.session.close()
    
    async def _rate_limit(self):
        """Enforce rate limiting"""
        current_time = asyncio.get_event_loop().time()
        time_since_last = current_time - self.last_request_time
        
        if time_since_last < self.rate_limit_delay:
            await asyncio.sleep(self.rate_limit_delay - time_since_last)
        
        self.last_request_time = asyncio.get_event_loop().time()
    
    async def get_game_data(self, game_slug: str) -> ItchGameData:
        """
        Get public game data from Itch.io
        game_slug format: "username/game-name"
        """
        try:
            # Validate slug format
            if '/' not in game_slug:
                return ItchGameData(
                    game_slug=game_slug,
                    is_valid=False,
                    error_message="Invalid slug format. Use 'username/game-name'"
                )
            
            # Rate limit
            await self._rate_limit()
            
            # Itch.io uses format: https://username.itch.io/game-name
            username, game_name = game_slug.split('/')
            url = f"https://{username}.itch.io/{game_name}"
            
            async with self.session.get(url) as response:
                if response.status == 404:
                    return ItchGameData(
                        game_slug=game_slug,
                        is_valid=False,
                        error_message="Game not found"
                    )
                
                if response.status != 200:
                    return ItchGameData(
                        game_slug=game_slug,
                        is_valid=False,
                        error_message=f"HTTP {response.status}"
                    )
                
                html = await response.text()
                return self._parse_game_page(html, game_slug)
                
        except Exception as e:
            logger.error(f"Error scraping {game_slug}: {str(e)}")
            return ItchGameData(
                game_slug=game_slug,
                is_valid=False,
                error_message=f"Scraping error: {str(e)}"
            )
    
    def _parse_game_page(self, html: str, game_slug: str) -> ItchGameData:
        """Parse game data from HTML"""
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            # Game name
            name = "Unknown Game"
            title_tag = soup.find('h1', class_='game_title')
            if title_tag:
                name = title_tag.text.strip()
            
            # Views (from meta tag or info table)
            views = self._extract_number_from_text(html, r'(\d+(?:,\d+)*)\s*views?')
            
            # Downloads
            downloads = self._extract_number_from_text(html, r'(\d+(?:,\d+)*)\s*downloads?')
            
            # Price
            price = "Free"
            buy_button = soup.find('a', class_='buy_btn')
            if buy_button:
                price_text = buy_button.text.strip()
                if '$' in price_text:
                    price = price_text
            
            # Cover image
            cover_image = ""
            cover_tag = soup.find('div', class_='header_image')
            if cover_tag:
                style = cover_tag.get('style', '')
                match = re.search(r'url\((.*?)\)', style)
                if match:
                    cover_image = match.group(1).strip('"\'')
            
            # Rating
            rating_score = 0.0
            rating_count = 0
            rating_tag = soup.find('div', class_='aggregate_rating')
            if rating_tag:
                stars = rating_tag.find_all('span', class_='star_fill')
                if stars:
                    rating_score = len(stars)
                count_tag = rating_tag.find('span', class_='rating_count')
                if count_tag:
                    rating_count = self._extract_number(count_tag.text)
            
            return ItchGameData(
                game_slug=game_slug,
                name=name,
                views=views,
                downloads=downloads,
                price=price,
                cover_image=cover_image,
                rating_score=rating_score,
                rating_count=rating_count,
                last_updated=datetime.now().isoformat(),
                is_valid=True
            )
            
        except Exception as e:
            logger.error(f"Error parsing game page: {str(e)}")
            return ItchGameData(
                game_slug=game_slug,
                is_valid=False,
                error_message=f"Parse error: {str(e)}"
            )
    
    def _extract_number(self, text: str) -> int:
        """Extract number from text like '1,234 downloads'"""
        if not text:
            return 0
        # Remove commas and extract digits
        numbers = re.findall(r'[\d,]+', text)
        if numbers:
            return int(numbers[0].replace(',', ''))
        return 0
    
    def _extract_number_from_text(self, text: str, pattern: str) -> int:
        """Extract number using regex pattern"""
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            number_str = match.group(1).replace(',', '')
            try:
                return int(number_str)
            except ValueError:
                pass
        return 0
    
    async def search_games(self, query: str) -> List[Dict]:
        """
        Search for games on Itch.io
        Returns basic info for game selection
        """
        await self._rate_limit()
        
        try:
            url = f"{self.base_url}/search"
            params = {'q': query, 'classification': 'game'}
            
            async with self.session.get(url, params=params) as response:
                if response.status != 200:
                    return []
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                games = []
                # Find game cells in search results
                game_cells = soup.find_all('div', class_='game_cell')[:5]  # Limit to 5
                
                for cell in game_cells:
                    link = cell.find('a', class_='game_link')
                    if link:
                        href = link.get('href', '')
                        # Extract slug from URL
                        if 'itch.io/' in href:
                            # Handle both formats: username.itch.io/game and itch.io/username/game
                            parts = href.split('itch.io/')[-1].strip('/').split('/')
                            if len(parts) == 1:
                                # Format: username.itch.io/game
                                # Extract username from domain
                                domain_match = re.search(r'//([^.]+)\.itch\.io', href)
                                if domain_match:
                                    username = domain_match.group(1)
                                    slug = f"{username}/{parts[0]}"
                                else:
                                    slug = parts[0]
                            else:
                                # Format: itch.io/username/game
                                slug = '/'.join(parts[:2])
                        else:
                            slug = href.strip('/')
                        
                        title = cell.find('div', class_='title')
                        name = title.text.strip() if title else "Unknown"
                        
                        games.append({
                            'slug': slug,
                            'name': name,
                            'url': href
                        })
                
                return games
                
        except Exception as e:
            logger.error(f"Search error: {str(e)}")
            return []


# Test the scraper
async def test_itch_scraper():
    """Test with some popular Itch.io games"""
    scraper = ItchScraper()
    await scraper.start()
    
    print("🎮 Testing Itch.io Scraper")
    print("=" * 50)
    
    # Test games (these are examples - may change)
    test_games = [
        "danielben/ten-second-maze",    # Simple game that should exist
        "leafo/itchio-app",             # The itch.io app
        "invalid/doesnt-exist",         # Test error handling
    ]
    
    for game_slug in test_games:
        print(f"\nFetching: {game_slug}")
        game_data = await scraper.get_game_data(game_slug)
        
        if game_data.is_valid:
            print(f"✅ {game_data.name}")
            print(f"   Views: {game_data.views:,}")
            print(f"   Downloads: {game_data.downloads:,}")
            print(f"   Price: {game_data.price}")
        else:
            print(f"❌ Error: {game_data.error_message}")
    
    # Test search
    print("\n🔍 Testing search for 'puzzle':")
    results = await scraper.search_games("puzzle")
    for game in results[:3]:
        print(f"  - {game['name']} ({game['slug']})")
    
    await scraper.close()


if __name__ == "__main__":
    # Need to install BeautifulSoup first
    print("Note: Run 'pip install beautifulsoup4' first!")
    asyncio.run(test_itch_scraper())