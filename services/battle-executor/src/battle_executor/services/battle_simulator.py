"""
Battle simulator - core game logic
Manages battle state, turn execution, and result generation
"""

import logging
import time
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field

from battle_executor.workers.lua_executor import LuaExecutor
from battle_executor.models.battle import BattleResult, PlayerStatistics, BattleStatus

logger = logging.getLogger(__name__)


@dataclass
class Entity:
    """Battle entity (player character)"""

    id: str
    name: str
    position: Dict[str, float]
    health: float
    max_health: float
    action_points: int = 2
    movement_points: int = 3
    damage_dealt: int = 0
    damage_taken: int = 0
    kills: int = 0
    is_alive: bool = True


@dataclass
class BattleState:
    """Complete battle state"""

    turn: int = 0
    entities: Dict[str, Entity] = field(default_factory=dict)
    terrain_width: int = 50
    terrain_height: int = 50
    replay_data: List[Dict[str, Any]] = field(default_factory=list)
    audit_log: List[Dict[str, Any]] = field(default_factory=list)


class BattleSimulator:
    """
    Battle simulator - executes turns and manages game state
    
    Integrates with @florelabs/battle-sdk validation logic
    """

    def __init__(self, executors: List[LuaExecutor], game_mode: str = "pvp"):
        """
        Initialize battle simulator
        
        Args:
            executors: List of LuaExecutor instances (one per player)
            game_mode: Game mode (pvp, pve, ranked, tournament)
        """
        self.executors = executors
        self.game_mode = game_mode
        self.state = BattleState()
        self.start_time = time.time()
        self.winner: Optional[str] = None
        
        self._initialize_battle()

    def _initialize_battle(self) -> None:
        """Initialize battle state and spawn entities"""
        # Create entities for each player
        spawn_positions = self._get_spawn_positions(len(self.executors))
        
        for i, executor in enumerate(self.executors):
            entity = Entity(
                id=executor.player_id,
                name=executor.player_name,
                position=spawn_positions[i],
                health=100.0,
                max_health=100.0,
            )
            self.state.entities[entity.id] = entity
        
        logger.info(f"Initialized battle with {len(self.executors)} players")

    def _get_spawn_positions(self, num_players: int) -> List[Dict[str, float]]:
        """Generate spawn positions for players"""
        # Simple: place players in a circle
        positions = []
        radius = 20.0
        center_x = self.state.terrain_width / 2
        center_y = self.state.terrain_height / 2
        
        import math
        
        for i in range(num_players):
            angle = (2 * math.pi * i) / num_players
            x = center_x + radius * math.cos(angle)
            y = center_y + radius * math.sin(angle)
            positions.append({"x": x, "y": y})
        
        return positions

    def simulate_turn(self) -> None:
        """Execute one turn of the battle"""
        self.state.turn += 1
        
        # Reset action/movement points
        for entity in self.state.entities.values():
            if entity.is_alive:
                entity.action_points = 2
                entity.movement_points = 3
        
        # Execute each player's turn
        for executor in self.executors:
            entity = self.state.entities.get(executor.player_id)
            
            if not entity or not entity.is_alive:
                continue
            
            # Build context for player
            context = self._build_context(entity)
            
            # Execute player code
            result = executor.execute_turn(context, self)
            
            # Log turn result
            self.state.audit_log.append({
                "turn": self.state.turn,
                "player_id": executor.player_id,
                "success": result["success"],
                "execution_time_ms": result.get("execution_time_ms", 0),
                "error": result.get("error"),
            })
        
        # Record turn state for replay
        self._record_turn_state()

    def _build_context(self, entity: Entity) -> Dict[str, Any]:
        """Build battle context for a player"""
        # Get other entities
        allies = []
        enemies = []
        
        for other_id, other in self.state.entities.items():
            if not other.is_alive or other_id == entity.id:
                continue
            
            distance = self._calculate_distance(entity.position, other.position)
            
            entity_data = {
                "id": other.id,
                "type": "ally" if self.game_mode == "pve" else "enemy",  # Simplified
                "position": other.position,
                "health": other.health,
                "maxHealth": other.max_health,
                "distance": distance,
            }
            
            if entity_data["type"] == "ally":
                allies.append(entity_data)
            else:
                enemies.append(entity_data)
        
        return {
            "turn": self.state.turn,
            "self": {
                "id": entity.id,
                "type": "ally",
                "position": entity.position,
                "health": entity.health,
                "maxHealth": entity.max_health,
                "distance": 0,
            },
            "allies": allies,
            "enemies": enemies,
            "terrain": {
                "width": self.state.terrain_width,
                "height": self.state.terrain_height,
            },
            "actionPoints": entity.action_points,
            "movementPoints": entity.movement_points,
        }

    def _record_turn_state(self) -> None:
        """Record current state for replay"""
        turn_data = {
            "turn": self.state.turn,
            "entities": [
                {
                    "id": e.id,
                    "name": e.name,
                    "position": e.position,
                    "health": e.health,
                    "isAlive": e.is_alive,
                }
                for e in self.state.entities.values()
            ],
        }
        self.state.replay_data.append(turn_data)

    # SDK Action implementations (called by Lua code)

    def scan(self, player_id: str, radius: float) -> List[Dict[str, Any]]:
        """Scan for entities within radius"""
        entity = self.state.entities.get(player_id)
        if not entity:
            return []
        
        entities = []
        for other_id, other in self.state.entities.items():
            if other_id == player_id or not other.is_alive:
                continue
            
            distance = self._calculate_distance(entity.position, other.position)
            
            if distance <= radius:
                entities.append({
                    "id": other.id,
                    "type": "enemy",  # Simplified
                    "position": other.position,
                    "health": other.health,
                    "maxHealth": other.max_health,
                    "distance": distance,
                })
        
        return entities

    def attack(self, player_id: str, target_id: str) -> Dict[str, Any]:
        """Execute attack action"""
        attacker = self.state.entities.get(player_id)
        target = self.state.entities.get(target_id)
        
        if not attacker or not attacker.is_alive:
            return {"success": False, "reason": "Attacker not found or dead"}
        
        if not target or not target.is_alive:
            return {"success": False, "reason": "Target not found or dead"}
        
        if attacker.action_points < 1:
            return {"success": False, "reason": "Insufficient action points"}
        
        distance = self._calculate_distance(attacker.position, target.position)
        attack_range = 5.0  # Base attack range
        
        if distance > attack_range:
            return {"success": False, "reason": "Target out of range"}
        
        # Execute attack
        damage = 10  # Base damage
        target.health = max(0, target.health - damage)
        attacker.action_points -= 1
        attacker.damage_dealt += damage
        target.damage_taken += damage
        
        if target.health <= 0:
            target.is_alive = False
            attacker.kills += 1
        
        return {"success": True, "value": damage}

    def move(self, player_id: str, x: float, y: float) -> Dict[str, Any]:
        """Execute move action"""
        entity = self.state.entities.get(player_id)
        
        if not entity or not entity.is_alive:
            return {"success": False, "reason": "Entity not found or dead"}
        
        if entity.movement_points < 1:
            return {"success": False, "reason": "Insufficient movement points"}
        
        # Validate position
        if x < 0 or x >= self.state.terrain_width or y < 0 or y >= self.state.terrain_height:
            return {"success": False, "reason": "Position out of bounds"}
        
        # Simple move (no collision detection for now)
        distance = self._calculate_distance(entity.position, {"x": x, "y": y})
        
        if distance > 5.0:  # Max move distance per action
            return {"success": False, "reason": "Distance too far"}
        
        entity.position = {"x": x, "y": y}
        entity.movement_points -= 1
        
        return {"success": True}

    def use_skill(
        self, player_id: str, skill_name: str, target_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Execute skill action"""
        # TODO: Implement skill system
        return {"success": False, "reason": "Skills not yet implemented"}

    def get_available_skills(self, player_id: str) -> List[str]:
        """Get available skills for player"""
        # TODO: Implement skill system
        return []

    def _calculate_distance(self, pos1: Dict[str, float], pos2: Dict[str, float]) -> float:
        """Calculate Euclidean distance"""
        dx = pos2["x"] - pos1["x"]
        dy = pos2["y"] - pos1["y"]
        return (dx * dx + dy * dy) ** 0.5

    def is_finished(self) -> bool:
        """Check if battle is finished"""
        alive_entities = [e for e in self.state.entities.values() if e.is_alive]
        
        if len(alive_entities) <= 1:
            if alive_entities:
                self.winner = alive_entities[0].id
            return True
        
        return False

    def get_result(self) -> BattleResult:
        """Get final battle result"""
        duration = time.time() - self.start_time
        
        # Build statistics
        statistics = {}
        for executor in self.executors:
            entity = self.state.entities.get(executor.player_id)
            if entity:
                statistics[executor.player_id] = PlayerStatistics(
                    player_id=executor.player_id,
                    damage_dealt=entity.damage_dealt,
                    damage_taken=entity.damage_taken,
                    kills=entity.kills,
                    turns_survived=self.state.turn if entity.is_alive else self.state.turn - 10,
                    actions_executed=executor.actions_executed,
                    errors=len(executor.errors),
                )
        
        return BattleResult(
            job_id="",  # Set by task
            status=BattleStatus.COMPLETED,
            winner=self.winner,
            turn_count=self.state.turn,
            duration_seconds=duration,
            replay_data={"turns": self.state.replay_data},
            audit_log=self.state.audit_log,
            statistics=statistics,
        )
