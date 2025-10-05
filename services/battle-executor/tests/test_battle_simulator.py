"""Tests for battle simulator"""

import pytest
from battle_executor.services.battle_simulator import BattleSimulator, Entity
from battle_executor.workers.lua_executor import LuaExecutor


class TestBattleSimulator:
    """Test suite for BattleSimulator"""

    def test_simulator_initialization(self, simple_lua_strategy):
        """Test that simulator initializes correctly"""
        executor1 = LuaExecutor("player1", simple_lua_strategy)
        executor2 = LuaExecutor("player2", simple_lua_strategy)
        
        simulator = BattleSimulator([executor1, executor2])
        
        assert len(simulator.entities) == 2
        assert "player1" in simulator.entities
        assert "player2" in simulator.entities
        assert simulator.turn == 0

    def test_entity_creation(self):
        """Test entity creation with default values"""
        entity = Entity(
            id="test",
            type="player",
            position={"x": 5, "y": 5},
        )
        
        assert entity.id == "test"
        assert entity.health == 100
        assert entity.max_health == 100
        assert entity.attack_damage == 10

    def test_simulate_single_turn(self, simple_lua_strategy):
        """Test simulating a single turn"""
        executor1 = LuaExecutor("player1", simple_lua_strategy)
        executor2 = LuaExecutor("player2", simple_lua_strategy)
        
        simulator = BattleSimulator([executor1, executor2])
        turn_result = simulator.simulate_turn()
        
        assert turn_result["turn"] == 1
        assert len(turn_result["actions"]) > 0
        assert simulator.turn == 1

    def test_attack_reduces_health(self):
        """Test that attacks reduce target health"""
        attack_code = """
        function onTurn()
            sdk.attack("player2")
        end
        """
        
        defend_code = """
        function onTurn()
            -- Do nothing
        end
        """
        
        executor1 = LuaExecutor("player1", attack_code)
        executor2 = LuaExecutor("player2", defend_code)
        
        simulator = BattleSimulator([executor1, executor2])
        initial_health = simulator.entities["player2"].health
        
        simulator.simulate_turn()
        
        # Player2 should have taken damage
        assert simulator.entities["player2"].health < initial_health

    def test_move_changes_position(self):
        """Test that move actions change entity position"""
        move_code = """
        function onTurn()
            sdk.move({x = 10, y = 10})
        end
        """
        
        executor = LuaExecutor("player1", move_code)
        dummy = LuaExecutor("player2", "function onTurn() end")
        
        simulator = BattleSimulator([executor, dummy])
        initial_pos = simulator.entities["player1"].position.copy()
        
        simulator.simulate_turn()
        
        # Position should have changed
        new_pos = simulator.entities["player1"].position
        assert new_pos["x"] != initial_pos["x"] or new_pos["y"] != initial_pos["y"]

    def test_battle_ends_when_player_dies(self):
        """Test that battle ends when one player dies"""
        # Give player1 super high damage
        simulator = BattleSimulator([
            LuaExecutor("player1", 'function onTurn() sdk.attack("player2") end'),
            LuaExecutor("player2", "function onTurn() end")
        ])
        
        # Manually set low health for quick test
        simulator.entities["player2"].health = 5
        
        # Simulate until battle ends
        max_turns = 10
        for _ in range(max_turns):
            simulator.simulate_turn()
            if simulator.is_finished():
                break
        
        assert simulator.is_finished()
        result = simulator.get_result()
        assert result["winner"] == "player1"

    def test_battle_ends_after_max_turns(self, simple_lua_strategy):
        """Test that battle ends after max turns"""
        executor1 = LuaExecutor("player1", simple_lua_strategy)
        executor2 = LuaExecutor("player2", simple_lua_strategy)
        
        simulator = BattleSimulator([executor1, executor2], max_turns=5)
        
        # Simulate 6 turns (should stop at 5)
        for _ in range(6):
            if not simulator.is_finished():
                simulator.simulate_turn()
        
        assert simulator.is_finished()
        assert simulator.turn == 5

    def test_out_of_range_attack_fails(self):
        """Test that attacks fail when out of range"""
        # Place entities far apart
        simulator = BattleSimulator([
            LuaExecutor("player1", 'function onTurn() sdk.attack("player2") end'),
            LuaExecutor("player2", "function onTurn() end")
        ])
        
        simulator.entities["player1"].position = {"x": 0, "y": 0}
        simulator.entities["player2"].position = {"x": 100, "y": 100}
        
        initial_health = simulator.entities["player2"].health
        simulator.simulate_turn()
        
        # Health should not change (out of range)
        assert simulator.entities["player2"].health == initial_health

    def test_invalid_action_is_ignored(self):
        """Test that invalid actions are ignored"""
        invalid_code = """
        function onTurn()
            -- Try to attack non-existent entity
            sdk.attack("nonexistent")
        end
        """
        
        simulator = BattleSimulator([
            LuaExecutor("player1", invalid_code),
            LuaExecutor("player2", "function onTurn() end")
        ])
        
        # Should not crash
        turn_result = simulator.simulate_turn()
        assert turn_result is not None

    def test_scan_returns_nearby_entities(self):
        """Test that scan returns correct entities"""
        scan_code = """
        function onTurn()
            local entities = sdk.scan(20)
            memory.scanned_count = #entities
        end
        """
        
        executor = LuaExecutor("player1", scan_code)
        dummy = LuaExecutor("player2", "function onTurn() end")
        
        simulator = BattleSimulator([executor, dummy])
        simulator.simulate_turn()
        
        # Player1 should have scanned and found player2
        assert simulator.player_memories["player1"].get("scanned_count") == 1

    def test_get_battle_state(self, simple_lua_strategy):
        """Test getting full battle state"""
        executor1 = LuaExecutor("player1", simple_lua_strategy)
        executor2 = LuaExecutor("player2", simple_lua_strategy)
        
        simulator = BattleSimulator([executor1, executor2])
        state = simulator.get_battle_state()
        
        assert "turn" in state
        assert "entities" in state
        assert len(state["entities"]) == 2

    def test_full_battle_simulation(self, aggressive_lua_strategy):
        """Test a full battle from start to finish"""
        executor1 = LuaExecutor("player1", aggressive_lua_strategy)
        executor2 = LuaExecutor("player2", aggressive_lua_strategy)
        
        simulator = BattleSimulator([executor1, executor2], max_turns=100)
        
        # Run until finished
        turn_count = 0
        while not simulator.is_finished() and turn_count < 100:
            simulator.simulate_turn()
            turn_count += 1
        
        result = simulator.get_result()
        
        assert "winner" in result
        assert result["winner"] in ["player1", "player2", "draw"]
        assert result["turn_count"] > 0
        assert len(result["replay"]) > 0
