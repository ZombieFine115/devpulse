"""
Database Manager - Handles all data storage
This is what makes your app valuable - historical data!
"""

from datetime import datetime, timedelta
from typing import List, Dict, Optional
import asyncio
from dataclasses import asdict
import logging

# For now, we'll use SQLite for local development
# Easy to switch to Supabase later
import aiosqlite
import json

logger = logging.getLogger(__name__)

class DatabaseManager:
    """Manages game metrics storage and retrieval"""
    
    def __init__(self, db_path: str = "devpulse.db"):
        self.db_path = db_path
        self.db = None
    
    async def init(self):
        """Initialize database and create tables"""
        self.db = await aiosqlite.connect(self.db_path)
        await self._create_tables()
        logger.info("Database initialized")
    
    async def close(self):
        """Close database connection"""
        if self.db:
            await self.db.close()
    
    async def _create_tables(self):
        """Create tables if they don't exist"""
        
        # Games table
        await self.db.execute("""
            CREATE TABLE IF NOT EXISTS games (
                app_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                platform TEXT DEFAULT 'steam',
                header_image TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Game metrics history
        await self.db.execute("""
            CREATE TABLE IF NOT EXISTS game_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                app_id INTEGER NOT NULL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                current_players INTEGER DEFAULT 0,
                peak_today INTEGER DEFAULT 0,
                positive_reviews INTEGER DEFAULT 0,
                negative_reviews INTEGER DEFAULT 0,
                price TEXT,
                FOREIGN KEY (app_id) REFERENCES games (app_id)
            )
        """)
        
        # Create indexes for fast queries
        await self.db.execute("""
            CREATE INDEX IF NOT EXISTS idx_metrics_app_time 
            ON game_metrics(app_id, timestamp DESC)
        """)
        
        # User tracked games (for later)
        await self.db.execute("""
            CREATE TABLE IF NOT EXISTS user_games (
                user_id TEXT NOT NULL,
                app_id INTEGER NOT NULL,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, app_id),
                FOREIGN KEY (app_id) REFERENCES games (app_id)
            )
        """)
        
        await self.db.commit()
    
    async def save_game_data(self, game_data):
        """Save or update game data"""
        try:
            # First, save/update game info
            await self.db.execute("""
                INSERT OR REPLACE INTO games (app_id, name, header_image)
                VALUES (?, ?, ?)
            """, (game_data.app_id, game_data.name, game_data.header_image))
            
            # Then save metrics snapshot
            await self.db.execute("""
                INSERT INTO game_metrics 
                (app_id, current_players, positive_reviews, negative_reviews, price)
                VALUES (?, ?, ?, ?, ?)
            """, (
                game_data.app_id,
                game_data.current_players,
                game_data.positive_reviews,
                game_data.negative_reviews,
                game_data.price
            ))
            
            await self.db.commit()
            logger.info(f"Saved data for game {game_data.app_id}")
            
        except Exception as e:
            logger.error(f"Error saving game data: {e}")
            await self.db.rollback()
    
    async def get_game_history(self, app_id: int, days: int = 7) -> List[Dict]:
        """Get historical data for charts"""
        since = datetime.now() - timedelta(days=days)
        
        cursor = await self.db.execute("""
            SELECT 
                timestamp,
                current_players,
                positive_reviews,
                negative_reviews
            FROM game_metrics
            WHERE app_id = ? AND timestamp >= ?
            ORDER BY timestamp DESC
        """, (app_id, since))
        
        rows = await cursor.fetchall()
        
        return [
            {
                'timestamp': row[0],
                'current_players': row[1],
                'positive_reviews': row[2],
                'negative_reviews': row[3]
            }
            for row in rows
        ]
    
    async def get_tracked_games(self, user_id: str = "demo") -> List[int]:
        """Get list of games tracked by user"""
        cursor = await self.db.execute("""
            SELECT DISTINCT g.app_id, g.name 
            FROM games g
            LEFT JOIN user_games ug ON g.app_id = ug.app_id
            WHERE ug.user_id = ? OR ug.user_id IS NULL
            ORDER BY g.name
        """, (user_id,))
        
        rows = await cursor.fetchall()
        return [{'app_id': row[0], 'name': row[1]} for row in rows]
    
    async def add_tracked_game(self, user_id: str, app_id: int):
        """Add a game to user's tracked list"""
        try:
            await self.db.execute("""
                INSERT OR IGNORE INTO user_games (user_id, app_id)
                VALUES (?, ?)
            """, (user_id, app_id))
            await self.db.commit()
            logger.info(f"Added game {app_id} for user {user_id}")
        except Exception as e:
            logger.error(f"Error adding tracked game: {e}")
            await self.db.rollback()
    
    async def get_latest_metrics(self, app_ids: List[int]) -> Dict[int, Dict]:
        """Get latest metrics for multiple games"""
        placeholders = ','.join('?' * len(app_ids))
        
        cursor = await self.db.execute(f"""
            SELECT 
                m.app_id,
                g.name,
                m.current_players,
                m.price,
                m.positive_reviews,
                m.timestamp
            FROM game_metrics m
            JOIN games g ON m.app_id = g.app_id
            WHERE m.app_id IN ({placeholders})
            AND m.timestamp = (
                SELECT MAX(timestamp) 
                FROM game_metrics 
                WHERE app_id = m.app_id
            )
        """, app_ids)
        
        rows = await cursor.fetchall()
        
        return {
            row[0]: {
                'app_id': row[0],
                'name': row[1],
                'current_players': row[2],
                'price': row[3],
                'positive_reviews': row[4],
                'last_updated': row[5]
            }
            for row in rows
        }


# Background task to update games periodically
async def update_games_task(db_manager, scraper, interval_minutes=60):
    """Background task that updates all tracked games"""
    while True:
        try:
            # Get all tracked games
            tracked_games = await db_manager.get_tracked_games()
            app_ids = [game['app_id'] for game in tracked_games]
            
            if app_ids:
                logger.info(f"Updating {len(app_ids)} games...")
                
                # Fetch latest data
                games_data = await scraper.get_multiple_games(app_ids)
                
                # Save to database
                for game_data in games_data:
                    if game_data.is_valid:
                        await db_manager.save_game_data(game_data)
                
                logger.info("Update complete!")
            
        except Exception as e:
            logger.error(f"Error in update task: {e}")
        
        # Wait for next update
        await asyncio.sleep(interval_minutes * 60)


# Test the database
async def test_database():
    """Test database operations"""
    from scrapers.steam_scraper import SteamScraper
    
    db = DatabaseManager()
    await db.init()
    
    scraper = SteamScraper()
    await scraper.start()
    
    # Add some games
    print("Adding games to track...")
    await db.add_tracked_game("demo", 440)  # TF2
    await db.add_tracked_game("demo", 730)  # CS2
    
    # Fetch and save data
    print("Fetching game data...")
    game_data = await scraper.get_game_data(440)
    if game_data.is_valid:
        await db.save_game_data(game_data)
    
    # Get history
    print("\nGame history:")
    history = await db.get_game_history(440)
    for record in history:
        print(f"  {record['timestamp']}: {record['current_players']} players")
    
    # Get tracked games
    print("\nTracked games:")
    tracked = await db.get_tracked_games("demo")
    for game in tracked:
        print(f"  {game['name']} (ID: {game['app_id']})")
    
    await scraper.close()
    await db.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(test_database())