import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict
import uvicorn
from datetime import datetime
import asyncio
import logging

# Our modules - imports now work perfectly!
from app.scrapers.steam_scraper import SteamScraper
from app.scrapers.itch_scraper import ItchScraper
from app.database_manager import DatabaseManager, update_games_task
from app.auth import signup, login, get_current_user, UserSignup, UserLogin, Token, User

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="DevPulse API",
    description="Track your indie game stats across platforms",
    version="1.0.0"
)

# Enable CORS for SvelteKit frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global instances
steam_scraper = None
itch_scraper = None
db = None
update_task = None

@app.on_event("startup")
async def startup_event():
    """Initialize everything when server starts"""
    global steam_scraper, itch_scraper, db, update_task
    
    logger.info("Starting DevPulse API...")
    
    # Initialize Steam scraper
    steam_scraper = SteamScraper()
    await steam_scraper.start()
    
    # Initialize Itch scraper
    itch_scraper = ItchScraper()
    await itch_scraper.start()
    
    # Initialize database
    db = DatabaseManager()
    await db.init()
    
    # Start background updater (every 30 minutes for testing)
    update_task = asyncio.create_task(
        update_games_task(db, steam_scraper, interval_minutes=30)
    )
    
    logger.info("🚀 DevPulse API is ready to make you money!")

@app.on_event("shutdown")
async def shutdown_event():
    """Clean up when server stops"""
    if update_task:
        update_task.cancel()
    if steam_scraper:
        await steam_scraper.close()
    if itch_scraper:
        await itch_scraper.close()
    if db:
        await db.close()

@app.get("/")
def read_root():
    return {
        "message": "DevPulse API is running!",
        "docs": "Visit /docs for API documentation",
        "status": "🚀 Making indie devs happy!"
    }

@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "service": "DevPulse Backend",
        "timestamp": datetime.now().isoformat(),
        "database": "connected" if db else "disconnected"
    }

# ============= STEAM ENDPOINTS =============

@app.get("/api/games/{app_id}")
async def get_game_data(app_id: int, force_refresh: bool = False):
    """
    Get Steam game data - from cache or fresh if needed
    """
    if not db:
        raise HTTPException(status_code=503, detail="Database not initialized")
    
    # Check if we need fresh data
    if force_refresh:
        # Fetch fresh data
        game_data = await steam_scraper.get_game_data(app_id)
        if game_data.is_valid:
            await db.save_game_data(game_data)
            return {
                "app_id": game_data.app_id,
                "name": game_data.name,
                "current_players": game_data.current_players,
                "price": game_data.price,
                "positive_reviews": game_data.positive_reviews,
                "negative_reviews": game_data.negative_reviews,
                "header_image": game_data.header_image,
                "last_updated": game_data.last_updated
            }
        else:
            raise HTTPException(status_code=404, detail=game_data.error_message)
    
    # Get from database
    latest = await db.get_latest_metrics([app_id])
    if app_id in latest:
        return latest[app_id]
    
    # Not in database, fetch fresh
    game_data = await steam_scraper.get_game_data(app_id)
    if game_data.is_valid:
        await db.save_game_data(game_data)
        return {
            "app_id": game_data.app_id,
            "name": game_data.name,
            "current_players": game_data.current_players,
            "price": game_data.price,
            "positive_reviews": game_data.positive_reviews,
            "negative_reviews": game_data.negative_reviews,
            "header_image": game_data.header_image,
            "last_updated": game_data.last_updated
        }
    else:
        raise HTTPException(status_code=404, detail="Game not found")

@app.get("/api/games/{app_id}/history")
async def get_game_history(app_id: int, days: int = 7):
    """Get historical data for charts - REAL DATA!"""
    if not db:
        raise HTTPException(status_code=503, detail="Database not initialized")
    
    history = await db.get_game_history(app_id, days)
    
    # Format for frontend charts
    return {
        "app_id": app_id,
        "days": days,
        "data": [
            {
                "date": record['timestamp'],
                "players": record['current_players'],
                "positive_reviews": record['positive_reviews']
            }
            for record in history
        ]
    }

@app.post("/api/games/{app_id}/track")
async def add_game_to_tracking(app_id: int, user_id: str = "demo"):
    """Add a Steam game to user's tracking list"""
    if not db:
        raise HTTPException(status_code=503, detail="Database not initialized")
    
    # Verify game exists
    game_data = await steam_scraper.get_game_data(app_id)
    if not game_data.is_valid:
        raise HTTPException(status_code=404, detail="Invalid game ID")
    
    # Save game data
    await db.save_game_data(game_data)
    
    # Add to user's tracked games
    await db.add_tracked_game(user_id, app_id)
    
    return {
        "message": f"Now tracking {game_data.name}",
        "app_id": app_id,
        "name": game_data.name
    }

# ============= ITCH.IO ENDPOINTS =============

@app.get("/api/itch/{username}/{game_name}")
async def get_itch_game(username: str, game_name: str):
    """Get Itch.io game data"""
    if not itch_scraper:
        raise HTTPException(status_code=503, detail="Itch scraper not initialized")
    
    game_slug = f"{username}/{game_name}"
    game_data = await itch_scraper.get_game_data(game_slug)
    
    if not game_data.is_valid:
        raise HTTPException(status_code=404, detail=game_data.error_message)
    
    return {
        "slug": game_data.game_slug,
        "name": game_data.name,
        "views": game_data.views,
        "downloads": game_data.downloads,
        "price": game_data.price,
        "rating_score": game_data.rating_score,
        "rating_count": game_data.rating_count,
        "cover_image": game_data.cover_image,
        "last_updated": game_data.last_updated
    }

@app.get("/api/itch/search")
async def search_itch_games(query: str):
    """Search for games on Itch.io"""
    if not itch_scraper:
        raise HTTPException(status_code=503, detail="Itch scraper not initialized")
    
    results = await itch_scraper.search_games(query)
    return {"query": query, "results": results}

# ============= USER ENDPOINTS =============

@app.get("/api/user/{user_id}/games")
async def get_user_games(user_id: str = "demo"):
    """Get all games tracked by user with latest data"""
    if not db:
        raise HTTPException(status_code=503, detail="Database not initialized")
    
    # Get tracked games
    tracked_games = await db.get_tracked_games(user_id)
    app_ids = [game['app_id'] for game in tracked_games]
    
    # Get latest metrics
    if app_ids:
        latest_metrics = await db.get_latest_metrics(app_ids)
        return {
            "user_id": user_id,
            "games": list(latest_metrics.values())
        }
    
    return {"user_id": user_id, "games": []}

@app.post("/api/refresh-all")
async def refresh_all_games(background_tasks: BackgroundTasks):
    """Force refresh all tracked games"""
    if not db or not steam_scraper:
        raise HTTPException(status_code=503, detail="Services not initialized")
    
    # Add to background tasks
    background_tasks.add_task(update_games_task, db, steam_scraper, 0)
    
    return {"message": "Refresh started in background"}

# ============= AUTH ENDPOINTS =============

@app.post("/api/auth/signup", response_model=Token)
async def signup_endpoint(user_data: UserSignup):
    """Create new user account"""
    return await signup(user_data)

@app.post("/api/auth/login", response_model=Token)
async def login_endpoint(user_data: UserLogin):
    """Login existing user"""
    return await login(user_data)

@app.get("/api/auth/me")
async def get_me(current_user: User = Depends(get_current_user)):
    """Get current user info"""
    return {
        "email": current_user.email,
        "user_id": current_user.user_id,
        "is_premium": current_user.is_premium
    }

@app.get("/api/protected/dashboard")
async def protected_dashboard(current_user: User = Depends(get_current_user)):
    """Example of a protected endpoint - requires login"""
    # Get user's games
    games = await get_user_games(current_user.user_id)
    return {
        "message": f"Welcome {current_user.email}!",
        "games": games
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)