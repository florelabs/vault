"""
Battle data models
"""

from datetime import datetime
from enum import Enum
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field


class BattleStatus(str, Enum):
    """Battle execution status"""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class PlayerConfig(BaseModel):
    """Player configuration for battle"""

    id: str = Field(..., description="Unique player identifier")
    code: str = Field(..., description="Lua strategy code")
    name: Optional[str] = Field(None, description="Player display name")


class BattleRequest(BaseModel):
    """Request to create a new battle"""

    players: List[PlayerConfig] = Field(..., min_length=2, max_length=10)
    game_mode: str = Field(default="pvp", description="Game mode (pvp, pve, ranked, tournament)")


class BattleProgress(BaseModel):
    """Battle progress update"""

    status: BattleStatus
    progress: int = Field(..., ge=0, le=100, description="Progress percentage")
    turn: int = Field(default=0, description="Current turn number")
    message: Optional[str] = Field(None, description="Status message")


class PlayerStatistics(BaseModel):
    """Player statistics for a battle"""

    player_id: str
    damage_dealt: int = 0
    damage_taken: int = 0
    kills: int = 0
    turns_survived: int = 0
    actions_executed: int = 0
    errors: int = 0


class BattleResult(BaseModel):
    """Complete battle result"""

    job_id: str
    status: BattleStatus
    winner: Optional[str] = Field(None, description="Winner player ID")
    turn_count: int = Field(default=0, description="Total turns executed")
    duration_seconds: float = Field(default=0.0, description="Execution time")
    replay_data: Dict[str, Any] = Field(default_factory=dict, description="Replay data for visualization")
    audit_log: List[Dict[str, Any]] = Field(default_factory=list, description="Turn-by-turn audit log")
    statistics: Dict[str, PlayerStatistics] = Field(
        default_factory=dict, description="Player statistics"
    )
    error: Optional[str] = Field(None, description="Error message if failed")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class BattleResponse(BaseModel):
    """Response when creating a battle"""

    job_id: str
    status: BattleStatus
    status_url: str
    stream_url: str
    message: str = "Battle queued successfully"
