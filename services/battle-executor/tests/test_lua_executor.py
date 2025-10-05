"""Tests for Lua executor"""

import pytest
from battle_executor.workers.lua_executor import LuaExecutor


class TestLuaExecutor:
    """Test suite for LuaExecutor"""

    def test_executor_initialization(self, simple_lua_strategy):
        """Test that executor initializes correctly"""
        executor = LuaExecutor("player1", simple_lua_strategy)
        assert executor.player_id == "player1"
        assert executor.code == simple_lua_strategy

    def test_simple_execution(self, simple_lua_strategy, sample_battle_state):
        """Test basic code execution"""
        executor = LuaExecutor("player1", simple_lua_strategy)
        result = executor.execute_turn({}, sample_battle_state)
        
        assert result["success"] is True
        assert "actions" in result
        assert len(result["actions"]) > 0

    def test_sdk_scan_function(self, sample_battle_state):
        """Test that SDK scan() function works"""
        code = """
        function onTurn()
            local entities = sdk.scan(20)
            
            -- Should find one other entity
            if #entities == 1 then
                return "found_one"
            else
                return "found_multiple"
            end
        end
        """
        
        executor = LuaExecutor("player1", code)
        result = executor.execute_turn({}, sample_battle_state)
        
        assert result["success"] is True
        assert "return_value" in result

    def test_sdk_attack_function(self, sample_battle_state):
        """Test that SDK attack() function works"""
        code = """
        function onTurn()
            sdk.attack("player2")
            return "attacked"
        end
        """
        
        executor = LuaExecutor("player1", code)
        result = executor.execute_turn({}, sample_battle_state)
        
        assert result["success"] is True
        assert any(action["type"] == "attack" for action in result["actions"])

    def test_sdk_move_function(self, sample_battle_state):
        """Test that SDK move() function works"""
        code = """
        function onTurn()
            sdk.move({x = 10, y = 10})
            return "moved"
        end
        """
        
        executor = LuaExecutor("player1", code)
        result = executor.execute_turn({}, sample_battle_state)
        
        assert result["success"] is True
        assert any(action["type"] == "move" for action in result["actions"])

    def test_memory_persistence(self, simple_lua_strategy, sample_battle_state):
        """Test that memory persists between turns"""
        code = """
        function onTurn()
            if memory.turn_count == nil then
                memory.turn_count = 1
            else
                memory.turn_count = memory.turn_count + 1
            end
            
            return memory.turn_count
        end
        """
        
        executor = LuaExecutor("player1", code)
        
        # First turn
        result1 = executor.execute_turn({}, sample_battle_state)
        assert result1["success"] is True
        memory1 = result1["memory"]
        
        # Second turn (memory should persist)
        result2 = executor.execute_turn(memory1, sample_battle_state)
        assert result2["success"] is True
        assert result2["memory"]["turn_count"] == 2

    def test_timeout_enforcement(self, infinite_loop_strategy, sample_battle_state):
        """Test that infinite loops are caught"""
        executor = LuaExecutor("player1", infinite_loop_strategy, timeout=1.0)
        result = executor.execute_turn({}, sample_battle_state)
        
        assert result["success"] is False
        assert "timeout" in result["error"].lower()

    def test_blocked_functions(self, malicious_strategy, sample_battle_state):
        """Test that dangerous functions are blocked"""
        executor = LuaExecutor("player1", malicious_strategy)
        result = executor.execute_turn({}, sample_battle_state)
        
        # Should fail because io, os, require are blocked
        assert result["success"] is False
        assert "error" in result

    def test_syntax_error_handling(self, sample_battle_state):
        """Test that syntax errors are caught"""
        invalid_code = """
        function onTurn()
            -- Missing end statement
            if true then
        end
        """
        
        executor = LuaExecutor("player1", invalid_code)
        result = executor.execute_turn({}, sample_battle_state)
        
        assert result["success"] is False
        assert "error" in result

    def test_runtime_error_handling(self, sample_battle_state):
        """Test that runtime errors are caught"""
        error_code = """
        function onTurn()
            -- Try to access nil value
            local x = nil
            return x.nonexistent
        end
        """
        
        executor = LuaExecutor("player1", error_code)
        result = executor.execute_turn({}, sample_battle_state)
        
        assert result["success"] is False
        assert "error" in result

    def test_memory_size_limit(self, sample_battle_state):
        """Test that memory size is limited"""
        code = """
        function onTurn()
            -- Try to store large data in memory
            memory.large_data = string.rep("x", 2000)
            return "stored"
        end
        """
        
        executor = LuaExecutor("player1", code)
        result = executor.execute_turn({}, sample_battle_state)
        
        # Should fail because memory exceeds 1KB limit
        assert result["success"] is False
        assert "memory" in result["error"].lower()

    def test_self_context_available(self, sample_battle_state):
        """Test that 'self' entity is available in Lua"""
        code = """
        function onTurn()
            return self.id
        end
        """
        
        executor = LuaExecutor("player1", code)
        result = executor.execute_turn({}, sample_battle_state)
        
        assert result["success"] is True
        assert result["return_value"] == "player1"

    def test_multiple_actions_per_turn(self, sample_battle_state):
        """Test executing multiple actions in one turn"""
        code = """
        function onTurn()
            sdk.move({x = 7, y = 7})
            sdk.attack("player2")
            return "done"
        end
        """
        
        executor = LuaExecutor("player1", code)
        result = executor.execute_turn({}, sample_battle_state)
        
        assert result["success"] is True
        assert len(result["actions"]) == 2
        assert result["actions"][0]["type"] == "move"
        assert result["actions"][1]["type"] == "attack"
