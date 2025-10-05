"""
Lua executor with Lupa integration
Executes player Lua code in sandboxed environment
"""

import logging
import time
from typing import Dict, Any, List, Optional

from lupa import LuaRuntime, LuaError

from battle_executor.config import settings

logger = logging.getLogger(__name__)


class LuaExecutor:
    """
    Executes Lua player code with SDK injection and sandboxing
    
    Integrates with @florelabs/battle-sdk types and validation
    """

    def __init__(self, player_id: str, lua_code: str, player_name: Optional[str] = None):
        """
        Initialize Lua executor for a player
        
        Args:
            player_id: Unique player identifier
            lua_code: Player's Lua strategy code
            player_name: Optional display name
        """
        self.player_id = player_id
        self.player_name = player_name or player_id
        self.lua_code = lua_code
        self.lua: Optional[LuaRuntime] = None
        self.memory: Dict[str, Any] = {}
        self.errors: List[str] = []
        self.actions_executed = 0
        
        # Validate code length
        if len(lua_code) > settings.max_code_length:
            raise ValueError(
                f"Code length ({len(lua_code)}) exceeds maximum ({settings.max_code_length})"
            )
        
        self._initialize_lua()

    def _initialize_lua(self) -> None:
        """Initialize Lua runtime and inject SDK"""
        try:
            # Create sandboxed Lua runtime
            self.lua = LuaRuntime(unpack_returned_tuples=True)
            
            # Remove dangerous functions
            self._sandbox_lua()
            
            # Inject SDK structure
            self._inject_sdk()
            
            # Load player code
            self.lua.execute(self.lua_code)
            
            # Verify onTurn function exists
            on_turn = self.lua.globals().onTurn
            if not on_turn:
                logger.warning(f"Player {self.player_id} has no onTurn function")
                
        except LuaError as e:
            error_msg = f"Lua initialization error: {e}"
            logger.error(error_msg)
            raise ValueError(error_msg)

    def _sandbox_lua(self) -> None:
        """Remove dangerous Lua functions for security"""
        if not self.lua:
            return
            
        dangerous_functions = [
            "io",
            "os",
            "require",
            "dofile",
            "loadfile",
            "load",
            "loadstring",
            "debug",
            "package",
        ]
        
        for func in dangerous_functions:
            self.lua.globals()[func] = None

    def _inject_sdk(self) -> None:
        """Inject battle SDK into Lua environment"""
        if not self.lua:
            return
            
        # Create SDK table
        sdk = self.lua.eval("""
        {
            scan = nil,
            attack = nil,
            move = nil,
            useSkill = nil,
            getAvailableSkills = nil,
            distance = nil,
            memory = {},
            context = nil
        }
        """)
        
        # Bind Python functions (these will be set by battle_simulator)
        sdk.memory = self.memory
        
        self.lua.globals().sdk = sdk

    def execute_turn(self, context: Dict[str, Any], battle_state: Any) -> Dict[str, Any]:
        """
        Execute one turn of player code
        
        Args:
            context: Battle context (turn, self, enemies, etc.)
            battle_state: Current battle state for SDK actions
            
        Returns:
            Execution result with success flag and any errors
        """
        if not self.lua:
            return {"success": False, "error": "Lua runtime not initialized"}
        
        start_time = time.time()
        
        try:
            # Update context
            sdk = self.lua.globals().sdk
            sdk.context = self._py_to_lua(context)
            
            # Inject SDK action functions (bound to battle_state)
            sdk.scan = lambda radius: battle_state.scan(self.player_id, radius)
            sdk.attack = lambda target_id: battle_state.attack(self.player_id, target_id)
            sdk.move = lambda x, y: battle_state.move(self.player_id, x, y)
            sdk.useSkill = lambda skill_name, target_id=None: battle_state.use_skill(
                self.player_id, skill_name, target_id
            )
            sdk.getAvailableSkills = lambda: battle_state.get_available_skills(self.player_id)
            sdk.distance = lambda from_pos, to_pos: self._calculate_distance(from_pos, to_pos)
            
            # Call onTurn function
            on_turn = self.lua.globals().onTurn
            if on_turn:
                on_turn()
            
            execution_time = (time.time() - start_time) * 1000  # Convert to ms
            
            # Check timeout
            if execution_time > settings.execution_timeout_ms:
                logger.warning(
                    f"Player {self.player_id} exceeded timeout: {execution_time:.2f}ms"
                )
            
            self.actions_executed += 1
            
            return {
                "success": True,
                "execution_time_ms": execution_time,
            }
            
        except LuaError as e:
            error_msg = f"Lua execution error: {e}"
            logger.error(f"Player {self.player_id}: {error_msg}")
            self.errors.append(error_msg)
            
            return {
                "success": False,
                "error": error_msg,
                "execution_time_ms": (time.time() - start_time) * 1000,
            }
        except Exception as e:
            error_msg = f"Unexpected error: {e}"
            logger.error(f"Player {self.player_id}: {error_msg}")
            self.errors.append(error_msg)
            
            return {
                "success": False,
                "error": error_msg,
                "execution_time_ms": (time.time() - start_time) * 1000,
            }

    def _py_to_lua(self, obj: Any) -> Any:
        """
        Convert Python objects to Lua-friendly format
        
        Args:
            obj: Python object (dict, list, primitive)
            
        Returns:
            Lua-compatible object
        """
        if obj is None:
            return None
        elif isinstance(obj, dict):
            lua_table = self.lua.table()
            for key, value in obj.items():
                lua_table[key] = self._py_to_lua(value)
            return lua_table
        elif isinstance(obj, list):
            lua_table = self.lua.table()
            for i, value in enumerate(obj, start=1):  # Lua is 1-indexed
                lua_table[i] = self._py_to_lua(value)
            return lua_table
        else:
            return obj

    def _calculate_distance(self, from_pos: Any, to_pos: Any) -> float:
        """Calculate Euclidean distance between two positions"""
        try:
            from_x = float(from_pos["x"] if isinstance(from_pos, dict) else from_pos.x)
            from_y = float(from_pos["y"] if isinstance(from_pos, dict) else from_pos.y)
            to_x = float(to_pos["x"] if isinstance(to_pos, dict) else to_pos.x)
            to_y = float(to_pos["y"] if isinstance(to_pos, dict) else to_pos.y)
            
            dx = to_x - from_x
            dy = to_y - from_y
            
            return (dx * dx + dy * dy) ** 0.5
        except Exception as e:
            logger.error(f"Distance calculation error: {e}")
            return 0.0

    def get_memory(self) -> Dict[str, Any]:
        """Get player's persistent memory"""
        return self.memory

    def get_statistics(self) -> Dict[str, Any]:
        """Get execution statistics"""
        return {
            "player_id": self.player_id,
            "player_name": self.player_name,
            "actions_executed": self.actions_executed,
            "errors": len(self.errors),
            "error_messages": self.errors,
        }

    def cleanup(self) -> None:
        """Cleanup Lua runtime"""
        if self.lua:
            self.lua = None
