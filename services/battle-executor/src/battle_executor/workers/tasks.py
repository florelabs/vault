"""
Celery tasks for battle execution
"""

import json
import logging
import traceback
from typing import Dict, List, Any
from uuid import uuid4

import redis
from celery import Task

from battle_executor.workers.celery_app import celery_app
from battle_executor.config import settings
from battle_executor.workers.lua_executor import LuaExecutor
from battle_executor.services.battle_simulator import BattleSimulator
from battle_executor.models.battle import BattleResult, BattleStatus

logger = logging.getLogger(__name__)

# Redis client for pub/sub
redis_client = redis.Redis.from_url(settings.get_redis_url(), decode_responses=True)


def publish_update(job_id: str, data: Dict[str, Any]) -> None:
    """
    Publish battle update to Redis pub/sub channel
    
    Args:
        job_id: Unique battle job identifier
        data: Update data to publish
    """
    try:
        redis_client.publish(f"battle:{job_id}", json.dumps(data))
    except Exception as e:
        logger.error(f"Failed to publish update for job {job_id}: {e}")


def store_result(job_id: str, result: Dict[str, Any], ttl: int = 3600) -> None:
    """
    Store battle result in Redis with TTL
    
    Args:
        job_id: Unique battle job identifier
        result: Battle result data
        ttl: Time to live in seconds (default 1 hour)
    """
    try:
        redis_client.setex(f"battle:result:{job_id}", ttl, json.dumps(result))
    except Exception as e:
        logger.error(f"Failed to store result for job {job_id}: {e}")


class BattleTask(Task):
    """Base task class with error handling"""

    def on_failure(self, exc: Exception, task_id: str, args: tuple, kwargs: dict, einfo: Any) -> None:
        """Handle task failure"""
        logger.error(f"Task {task_id} failed: {exc}")
        
        # Try to extract job_id from args
        job_id = args[0] if args else task_id
        
        error_result = {
            "status": BattleStatus.FAILED,
            "error": str(exc),
            "traceback": str(einfo),
        }
        
        store_result(job_id, error_result)
        publish_update(job_id, error_result)


@celery_app.task(bind=True, base=BattleTask, name="execute_battle")
def execute_battle(
    self: Task, job_id: str, player_data: List[Dict[str, Any]], game_mode: str = "pvp"
) -> Dict[str, Any]:
    """
    Execute a battle between players
    
    Args:
        job_id: Unique battle job identifier
        player_data: List of player configurations
            [{"id": "player1", "code": "lua code", "name": "Player 1"}, ...]
        game_mode: Game mode (pvp, pve, ranked, tournament)
    
    Returns:
        Battle result with replay data and audit log
    """
    logger.info(f"Starting battle {job_id} with {len(player_data)} players (mode: {game_mode})")
    
    try:
        # Publish initial status
        publish_update(
            job_id,
            {
                "status": BattleStatus.RUNNING,
                "progress": 0,
                "turn": 0,
                "message": "Initializing battle...",
            },
        )
        
        # Create Lua executors for each player
        executors = []
        for player in player_data:
            try:
                executor = LuaExecutor(
                    player_id=player["id"],
                    lua_code=player["code"],
                    player_name=player.get("name", player["id"]),
                )
                executors.append(executor)
            except Exception as e:
                logger.error(f"Failed to create executor for player {player['id']}: {e}")
                raise ValueError(f"Invalid Lua code for player {player['id']}: {e}")
        
        # Initialize battle simulator
        battle = BattleSimulator(executors, game_mode=game_mode)
        
        # Run simulation
        max_turns = settings.max_battle_turns
        
        for turn in range(max_turns):
            # Execute turn
            battle.simulate_turn()
            
            # Publish progress every 10 turns
            if turn % 10 == 0 or battle.is_finished():
                progress = int((turn / max_turns) * 100)
                publish_update(
                    job_id,
                    {
                        "status": BattleStatus.RUNNING,
                        "progress": progress,
                        "turn": turn,
                        "message": f"Turn {turn}/{max_turns}",
                    },
                )
            
            # Check if battle is finished
            if battle.is_finished():
                logger.info(f"Battle {job_id} finished at turn {turn}")
                break
        
        # Get battle result
        result_data = battle.get_result()
        
        result = {
            "status": BattleStatus.COMPLETED,
            "job_id": job_id,
            "winner": result_data.winner,
            "turns": result_data.turn_count,
            "duration_seconds": result_data.duration_seconds,
            "replay": result_data.replay_data,
            "audit_log": result_data.audit_log,
            "statistics": result_data.statistics,
        }
        
        # Store result
        store_result(job_id, result)
        
        # Publish completion
        publish_update(job_id, {**result, "progress": 100})
        
        logger.info(f"Battle {job_id} completed. Winner: {result['winner']}")
        
        return result
        
    except Exception as e:
        logger.error(f"Battle {job_id} failed: {e}\n{traceback.format_exc()}")
        
        error_result = {
            "status": BattleStatus.FAILED,
            "job_id": job_id,
            "error": str(e),
            "traceback": traceback.format_exc(),
        }
        
        store_result(job_id, error_result)
        publish_update(job_id, error_result)
        
        raise


@celery_app.task(bind=True, base=BattleTask, name="execute_ranked_battle", priority=0)
def execute_ranked_battle(
    self: Task, job_id: str, player_data: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Execute a ranked battle (high priority)
    
    Args:
        job_id: Unique battle job identifier
        player_data: List of player configurations
    
    Returns:
        Battle result
    """
    return execute_battle(self, job_id, player_data, game_mode="ranked")


@celery_app.task(bind=True, base=BattleTask, name="execute_tournament", priority=5)
def execute_tournament(
    self: Task, tournament_id: str, player_data: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Execute a tournament with multiple battles
    
    Args:
        tournament_id: Unique tournament identifier
        player_data: List of all tournament participants
    
    Returns:
        Tournament results with all battle outcomes
    """
    logger.info(f"Starting tournament {tournament_id} with {len(player_data)} players")
    
    # TODO: Implement tournament bracket logic
    # For now, just run round-robin
    
    results = {
        "tournament_id": tournament_id,
        "status": BattleStatus.COMPLETED,
        "battles": [],
        "standings": [],
    }
    
    # Run all battles
    total_battles = len(player_data) * (len(player_data) - 1) // 2
    battle_count = 0
    
    for i, player1 in enumerate(player_data):
        for player2 in player_data[i + 1 :]:
            battle_count += 1
            job_id = f"{tournament_id}_battle_{battle_count}"
            
            battle_result = execute_battle(
                self, job_id, [player1, player2], game_mode="tournament"
            )
            
            results["battles"].append(battle_result)
            
            # Publish tournament progress
            progress = int((battle_count / total_battles) * 100)
            publish_update(
                tournament_id,
                {
                    "status": BattleStatus.RUNNING,
                    "progress": progress,
                    "battles_completed": battle_count,
                    "total_battles": total_battles,
                },
            )
    
    # Calculate standings
    # TODO: Implement scoring system
    
    store_result(tournament_id, results, ttl=86400)  # 24 hour TTL
    publish_update(tournament_id, {**results, "progress": 100})
    
    return results
