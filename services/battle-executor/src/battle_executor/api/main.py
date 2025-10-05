"""
FastAPI application - REST API and SSE endpoints
"""

import json
import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

import redis.asyncio as redis
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from battle_executor.config import settings
from battle_executor.models.battle import BattleRequest, BattleResponse, BattleStatus
from battle_executor.workers.tasks import execute_battle, execute_ranked_battle, execute_tournament

logger = logging.getLogger(__name__)

# Redis client for async operations
redis_client: redis.Redis = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for FastAPI app"""
    global redis_client
    
    # Startup
    logger.info("Starting Battle Executor API")
    redis_client = await redis.from_url(settings.get_redis_url(), decode_responses=True)
    
    yield
    
    # Shutdown
    logger.info("Shutting down Battle Executor API")
    await redis_client.close()


# Create FastAPI app
app = FastAPI(
    title="Battle Executor API",
    description="Asynchronous battle simulation engine with Lua code execution",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "service": "battle-executor",
        "version": "0.1.0",
        "status": "healthy",
    }


@app.get("/health")
async def health_check():
    """Health check with dependencies"""
    try:
        # Test Redis connection
        await redis_client.ping()
        
        return {
            "status": "healthy",
            "redis": "connected",
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e),
        }


@app.post("/battles", response_model=BattleResponse)
async def create_battle(request: BattleRequest):
    """
    Create a new battle
    
    Enqueues battle for async execution and returns job ID
    """
    try:
        # Generate job ID
        import uuid
        job_id = str(uuid.uuid4())
        
        # Convert players to dict
        player_data = [player.dict() for player in request.players]
        
        # Enqueue task based on game mode
        if request.game_mode == "ranked":
            execute_ranked_battle.delay(job_id, player_data)
        else:
            execute_battle.delay(job_id, player_data, request.game_mode)
        
        return BattleResponse(
            job_id=job_id,
            status=BattleStatus.PENDING,
            status_url=f"/battles/{job_id}",
            stream_url=f"/battles/{job_id}/stream",
        )
        
    except Exception as e:
        logger.error(f"Failed to create battle: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/battles/{job_id}")
async def get_battle_status(job_id: str):
    """
    Get battle status and result
    
    Returns final result if complete, otherwise current status
    """
    try:
        # Try to get result from Redis
        result_key = f"battle:result:{job_id}"
        result_data = await redis_client.get(result_key)
        
        if not result_data:
            return {
                "job_id": job_id,
                "status": BattleStatus.PENDING,
                "message": "Battle not found or still pending",
            }
        
        result = json.loads(result_data)
        return result
        
    except Exception as e:
        logger.error(f"Failed to get battle status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/battles/{job_id}/stream")
async def stream_battle_progress(job_id: str):
    """
    Stream battle progress via Server-Sent Events (SSE)
    
    Clients receive real-time updates as battle progresses
    """
    async def event_generator() -> AsyncGenerator[str, None]:
        """Generate SSE events from Redis pub/sub"""
        pubsub = redis_client.pubsub()
        await pubsub.subscribe(f"battle:{job_id}")
        
        try:
            async for message in pubsub.listen():
                if message["type"] == "message":
                    data = message["data"]
                    
                    # Send SSE event
                    yield f"data: {data}\n\n"
                    
                    # Check if battle is complete
                    try:
                        parsed = json.loads(data)
                        if parsed.get("status") in [
                            BattleStatus.COMPLETED,
                            BattleStatus.FAILED,
                            BattleStatus.CANCELLED,
                        ]:
                            break
                    except json.JSONDecodeError:
                        pass
                        
        finally:
            await pubsub.unsubscribe(f"battle:{job_id}")
            await pubsub.close()
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
        },
    )


@app.post("/tournaments", response_model=BattleResponse)
async def create_tournament(request: BattleRequest):
    """
    Create a tournament with multiple battles
    
    Runs round-robin or bracket tournament
    """
    try:
        import uuid
        tournament_id = str(uuid.uuid4())
        
        player_data = [player.dict() for player in request.players]
        
        execute_tournament.delay(tournament_id, player_data)
        
        return BattleResponse(
            job_id=tournament_id,
            status=BattleStatus.PENDING,
            status_url=f"/tournaments/{tournament_id}",
            stream_url=f"/tournaments/{tournament_id}/stream",
            message="Tournament queued successfully",
        )
        
    except Exception as e:
        logger.error(f"Failed to create tournament: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/tournaments/{tournament_id}")
async def get_tournament_status(tournament_id: str):
    """Get tournament status and results"""
    # Similar to get_battle_status
    return await get_battle_status(tournament_id)


@app.get("/tournaments/{tournament_id}/stream")
async def stream_tournament_progress(tournament_id: str):
    """Stream tournament progress via SSE"""
    # Similar to stream_battle_progress
    return await stream_battle_progress(tournament_id)


def run():
    """Entry point for running API server"""
    import uvicorn
    
    uvicorn.run(
        "battle_executor.api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
        log_level=settings.log_level,
    )


if __name__ == "__main__":
    run()
