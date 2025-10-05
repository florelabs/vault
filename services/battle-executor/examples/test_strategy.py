"""Example: Test a Lua strategy locally without API"""

from battle_executor.workers.lua_executor import LuaExecutor
from battle_executor.services.battle_simulator import BattleSimulator


def test_strategy(strategy_code: str, opponent_code: str = None):
    """
    Test a Lua strategy against a default opponent
    
    Args:
        strategy_code: Your Lua strategy code
        opponent_code: Opponent's Lua code (or use default)
    """
    
    if opponent_code is None:
        # Default aggressive opponent
        opponent_code = """
        function onTurn()
            local entities = sdk.scan(20)
            
            if #entities > 0 then
                local target = entities[1]
                
                if target.distance <= 5 then
                    sdk.attack(target.id)
                else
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
    
    # Create executors
    print("Creating battle simulator...")
    player_executor = LuaExecutor("your_bot", strategy_code)
    opponent_executor = LuaExecutor("opponent", opponent_code)
    
    # Create simulator
    simulator = BattleSimulator(
        executors=[player_executor, opponent_executor],
        max_turns=100
    )
    
    print("Running battle simulation...\n")
    print("-" * 60)
    
    # Run simulation
    turn_count = 0
    while not simulator.is_finished():
        turn_result = simulator.simulate_turn()
        turn_count += 1
        
        # Print turn summary
        your_bot = simulator.entities["your_bot"]
        opponent = simulator.entities["opponent"]
        
        print(f"Turn {turn_count}:")
        print(f"  Your Bot:  {your_bot.health}/{your_bot.max_health} HP at ({your_bot.position['x']:.1f}, {your_bot.position['y']:.1f})")
        print(f"  Opponent:  {opponent.health}/{opponent.max_health} HP at ({opponent.position['x']:.1f}, {opponent.position['y']:.1f})")
        
        # Print actions
        for action in turn_result.get("actions", []):
            player = action["player_id"]
            action_type = action["type"]
            print(f"  [{player}] {action_type}")
    
    # Print result
    print("\n" + "=" * 60)
    print("BATTLE RESULT")
    print("=" * 60)
    
    result = simulator.get_result()
    print(f"Winner: {result['winner']}")
    print(f"Total turns: {result['turn_count']}")
    
    if result["winner"] == "your_bot":
        print("\n🎉 Congratulations! Your bot won!")
    elif result["winner"] == "opponent":
        print("\n💀 Your bot lost. Try a different strategy!")
    else:
        print("\n🤝 It's a draw!")
    
    return result


if __name__ == "__main__":
    # Example: Test a simple strategy
    
    my_strategy = """
    function onTurn()
        -- Simple aggressive strategy
        local entities = sdk.scan(20)
        
        if #entities > 0 then
            local target = entities[1]
            
            -- Track how many times we've attacked
            if memory.attack_count == nil then
                memory.attack_count = 0
            end
            
            if target.distance <= 5 then
                sdk.attack(target.id)
                memory.attack_count = memory.attack_count + 1
            else
                -- Move toward target
                local dx = target.position.x - self.position.x
                local dy = target.position.y - self.position.y
                local length = math.sqrt(dx * dx + dy * dy)
                
                if length > 0 then
                    sdk.move({
                        x = self.position.x + dx / length * 3,
                        y = self.position.y + dy / length * 3
                    })
                end
            end
        end
    end
    """
    
    print("Testing your Lua strategy...\n")
    result = test_strategy(my_strategy)
    
    print("\n" + "=" * 60)
    print("ANALYSIS")
    print("=" * 60)
    
    # Analyze performance
    your_bot_memory = result.get("final_memories", {}).get("your_bot", {})
    attack_count = your_bot_memory.get("attack_count", 0)
    
    print(f"Your bot made {attack_count} attacks")
    print(f"Average attacks per turn: {attack_count / result['turn_count']:.2f}")
