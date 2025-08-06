"""
Main entry point for DevPulse backend
This handles all imports properly
"""

import sys
import os

# Add the backend directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Now we can import everything properly
from app.scrapers.steam_scraper import SteamScraper
from app.database_manager import DatabaseManager
# Future imports will work too:
# from app.scrapers.itch_scraper import ItchScraper
# from app.discord_bot import DiscordBot

import asyncio
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_full_system():
    """Test the complete data pipeline"""
    
    # Initialize components
    db = DatabaseManager()
    await db.init()
    
    scraper = SteamScraper()
    await scraper.start()
    
    print("🚀 DevPulse Backend Test")
    print("=" * 50)
    
    # Test games
    test_games = [440, 730, 570]  # TF2, CS2, Dota 2
    
    # Add games to track
    for game_id in test_games:
        await db.add_tracked_game("demo_user", game_id)
    
    # Fetch fresh data
    print("\n📊 Fetching live data...")
    games_data = await scraper.get_multiple_games(test_games)
    
    # Save to database
    for game in games_data:
        if game.is_valid:
            await db.save_game_data(game)
            print(f"✅ Saved: {game.name} - {game.current_players:,} players")
        else:
            print(f"❌ Failed: App {game.app_id}")
    
    # Get latest metrics from DB
    print("\n📈 Latest metrics from database:")
    latest = await db.get_latest_metrics(test_games)
    
    for app_id, metrics in latest.items():
        print(f"  {metrics['name']}: {metrics['current_players']:,} players")
    
    # Cleanup
    await scraper.close()
    await db.close()
    
    print("\n✨ All systems working!")

if __name__ == "__main__":
    asyncio.run(test_full_system())