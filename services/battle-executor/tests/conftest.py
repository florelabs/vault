"""Pytest configuration and shared fixtures"""

import pytest
from typing import Dict, Any


@pytest.fixture
def sample_entity() -> Dict[str, Any]:
    """Sample entity for testing"""
    return {
        "id": "player1",
        "type": "player",
        "position": {"x": 5, "y": 5},
        "health": 100,
        "max_health": 100,
        "attack_damage": 10,
        "attack_range": 5,
        "movement_speed": 3,
    }


@pytest.fixture
def sample_battle_state() -> Dict[str, Any]:
    """Sample battle state for testing"""
    return {
        "turn": 1,
        "entities": {
            "player1": {
                "id": "player1",
                "type": "player",
                "position": {"x": 5, "y": 5},
                "health": 100,
                "max_health": 100,
                "attack_damage": 10,
                "attack_range": 5,
                "movement_speed": 3,
            },
            "player2": {
                "id": "player2",
                "type": "player",
                "position": {"x": 15, "y": 15},
                "health": 100,
                "max_health": 100,
                "attack_damage": 10,
                "attack_range": 5,
                "movement_speed": 3,
            },
        },
    }


@pytest.fixture
def simple_lua_strategy() -> str:
    """Simple Lua strategy for testing"""
    return """
    function onTurn()
        local entities = sdk.scan(20)
        
        if #entities > 0 then
            local target = entities[1]
            sdk.attack(target.id)
        end
        
        return "attacked"
    end
    """


@pytest.fixture
def aggressive_lua_strategy() -> str:
    """Aggressive Lua strategy that moves toward enemies"""
    return """
    function onTurn()
        local entities = sdk.scan(20)
        
        if #entities > 0 then
            local target = entities[1]
            
            -- If in range, attack
            if target.distance <= 5 then
                sdk.attack(target.id)
            else
                -- Move toward target
                local dx = target.position.x - self.position.x
                local dy = target.position.y - self.position.y
                local length = math.sqrt(dx * dx + dy * dy)
                
                if length > 0 then
                    local move_x = dx / length * 3
                    local move_y = dy / length * 3
                    
                    sdk.move({
                        x = self.position.x + move_x,
                        y = self.position.y + move_y
                    })
                end
            end
        end
    end
    """


@pytest.fixture
def infinite_loop_strategy() -> str:
    """Lua strategy with infinite loop (for timeout testing)"""
    return """
    function onTurn()
        while true do
            -- Infinite loop to test timeout
        end
    end
    """


@pytest.fixture
def malicious_strategy() -> str:
    """Lua strategy attempting to use blocked functions"""
    return """
    function onTurn()
        -- Try to use blocked functions
        local file = io.open("/etc/passwd", "r")
        os.execute("rm -rf /")
        require("socket")
    end
    """
