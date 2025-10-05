"""Example: Run a tournament with multiple strategies"""

import asyncio
import httpx
import json
from itertools import combinations
from typing import List, Dict


class Tournament:
    """Simple round-robin tournament runner"""
    
    def __init__(self, api_url: str = "http://localhost:8000"):
        self.api_url = api_url
        self.results = []
    
    async def run_battle(self, player1: Dict, player2: Dict) -> Dict:
        """Run a single battle"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.api_url}/battles",
                json={
                    "players": [player1, player2],
                    "config": {"max_turns": 100},
                },
                timeout=30.0,
            )
            
            battle_id = response.json()["battle_id"]
            
            # Wait for completion
            while True:
                await asyncio.sleep(1)
                status = await client.get(f"{self.api_url}/battles/{battle_id}")
                status_data = status.json()
                
                if status_data["status"] in ["completed", "failed"]:
                    return status_data
    
    async def run_tournament(self, strategies: List[Dict]):
        """
        Run round-robin tournament
        
        Args:
            strategies: List of dicts with 'id', 'name', 'code'
        """
        print(f"Starting tournament with {len(strategies)} strategies...")
        print("=" * 60)
        
        # Generate all matchups
        matchups = list(combinations(strategies, 2))
        total_battles = len(matchups)
        
        print(f"Total battles: {total_battles}\n")
        
        # Track wins
        wins = {s["id"]: 0 for s in strategies}
        battles_played = {s["id"]: 0 for s in strategies}
        
        # Run all battles
        for i, (player1, player2) in enumerate(matchups, 1):
            print(f"Battle {i}/{total_battles}: {player1['name']} vs {player2['name']}")
            
            result = await self.run_battle(player1, player2)
            
            if result["status"] == "completed":
                winner = result["result"]["winner"]
                turns = result["result"]["turn_count"]
                
                print(f"  Winner: {winner} in {turns} turns\n")
                
                wins[winner] += 1
                battles_played[player1["id"]] += 1
                battles_played[player2["id"]] += 1
                
                self.results.append({
                    "player1": player1["id"],
                    "player2": player2["id"],
                    "winner": winner,
                    "turns": turns,
                })
            else:
                print(f"  Battle failed: {result.get('error', 'Unknown')}\n")
        
        # Print standings
        print("\n" + "=" * 60)
        print("TOURNAMENT STANDINGS")
        print("=" * 60)
        
        standings = []
        for strategy in strategies:
            strategy_id = strategy["id"]
            win_count = wins[strategy_id]
            battle_count = battles_played[strategy_id]
            win_rate = win_count / battle_count if battle_count > 0 else 0
            
            standings.append({
                "name": strategy["name"],
                "wins": win_count,
                "battles": battle_count,
                "win_rate": win_rate,
            })
        
        # Sort by win rate
        standings.sort(key=lambda x: x["win_rate"], reverse=True)
        
        for i, s in enumerate(standings, 1):
            print(f"{i}. {s['name']}")
            print(f"   Wins: {s['wins']}/{s['battles']} ({s['win_rate']*100:.1f}%)")
        
        # Save detailed results
        with open("tournament_results.json", "w") as f:
            json.dump({
                "standings": standings,
                "battles": self.results,
            }, f, indent=2)
        
        print("\nDetailed results saved to: tournament_results.json")


# Sample strategies for tournament
STRATEGIES = [
    {
        "id": "aggressive",
        "name": "Aggressive Rusher",
        "code": """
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
                        sdk.move({
                            x = self.position.x + dx / length * 3,
                            y = self.position.y + dy / length * 3
                        })
                    end
                end
            end
        end
        """,
    },
    {
        "id": "defensive",
        "name": "Defensive Kiter",
        "code": """
        function onTurn()
            local entities = sdk.scan(20)
            if #entities > 0 then
                local target = entities[1]
                if target.distance < 6 then
                    -- Retreat
                    local dx = self.position.x - target.position.x
                    local dy = self.position.y - target.position.y
                    local length = math.sqrt(dx * dx + dy * dy)
                    if length > 0 then
                        sdk.move({
                            x = self.position.x + dx / length * 3,
                            y = self.position.y + dy / length * 3
                        })
                    end
                elseif target.distance <= 8 then
                    sdk.attack(target.id)
                end
            end
        end
        """,
    },
    {
        "id": "balanced",
        "name": "Balanced Fighter",
        "code": """
        function onTurn()
            local entities = sdk.scan(20)
            if #entities > 0 then
                local target = entities[1]
                
                -- Attack if in optimal range
                if target.distance >= 4 and target.distance <= 6 then
                    sdk.attack(target.id)
                elseif target.distance < 4 then
                    -- Too close, back up a bit
                    local dx = self.position.x - target.position.x
                    local dy = self.position.y - target.position.y
                    local length = math.sqrt(dx * dx + dy * dy)
                    if length > 0 then
                        sdk.move({
                            x = self.position.x + dx / length * 1.5,
                            y = self.position.y + dy / length * 1.5
                        })
                    end
                else
                    -- Too far, move closer
                    local dx = target.position.x - self.position.x
                    local dy = target.position.y - self.position.y
                    local length = math.sqrt(dx * dx + dy * dy)
                    if length > 0 then
                        sdk.move({
                            x = self.position.x + dx / length * 2,
                            y = self.position.y + dy / length * 2
                        })
                    end
                end
            end
        end
        """,
    },
    {
        "id": "scanner",
        "name": "Scanner Bot",
        "code": """
        function onTurn()
            -- Keep distance and scan frequently
            local entities = sdk.scan(20)
            
            if memory.scan_count == nil then
                memory.scan_count = 0
            end
            memory.scan_count = memory.scan_count + 1
            
            if #entities > 0 then
                local target = entities[1]
                
                if target.distance <= 5 then
                    sdk.attack(target.id)
                elseif target.distance > 10 then
                    -- Move closer
                    local dx = target.position.x - self.position.x
                    local dy = target.position.y - self.position.y
                    local length = math.sqrt(dx * dx + dy * dy)
                    if length > 0 then
                        sdk.move({
                            x = self.position.x + dx / length * 2,
                            y = self.position.y + dy / length * 2
                        })
                    end
                end
            end
        end
        """,
    },
]


async def main():
    """Run the tournament"""
    tournament = Tournament()
    await tournament.run_tournament(STRATEGIES)


if __name__ == "__main__":
    print("Battle Executor Tournament Runner")
    print("=" * 60)
    print()
    
    asyncio.run(main())
