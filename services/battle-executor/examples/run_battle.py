"""Example: Run a simple battle between two strategies"""

import asyncio
import httpx
import json


# Sample Lua strategies
AGGRESSIVE_STRATEGY = """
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

DEFENSIVE_STRATEGY = """
function onTurn()
    local entities = sdk.scan(20)
    
    if #entities > 0 then
        local target = entities[1]
        
        -- Maintain safe distance
        if target.distance < 6 then
            -- Too close, retreat
            local dx = self.position.x - target.position.x
            local dy = self.position.y - target.position.y
            local length = math.sqrt(dx * dx + dy * dy)
            
            if length > 0 then
                local move_x = dx / length * 3
                local move_y = dy / length * 3
                
                sdk.move({
                    x = self.position.x + move_x,
                    y = self.position.y + move_y
                })
            end
        elseif target.distance <= 8 then
            -- Good range, attack
            sdk.attack(target.id)
        end
    end
end
"""


async def run_battle(api_url: str = "http://localhost:8000"):
    """Run a battle and print results"""
    
    async with httpx.AsyncClient() as client:
        # Create battle
        print("Creating battle...")
        response = await client.post(
            f"{api_url}/battles",
            json={
                "players": [
                    {
                        "id": "aggressive",
                        "name": "Aggressive Bot",
                        "code": AGGRESSIVE_STRATEGY,
                    },
                    {
                        "id": "defensive",
                        "name": "Defensive Bot",
                        "code": DEFENSIVE_STRATEGY,
                    },
                ],
                "config": {
                    "max_turns": 100,
                    "map_size": {"width": 30, "height": 30},
                },
            },
            timeout=30.0,
        )
        
        if response.status_code != 201:
            print(f"Error creating battle: {response.text}")
            return
        
        battle_data = response.json()
        battle_id = battle_data["battle_id"]
        print(f"Battle created: {battle_id}")
        print(f"Status: {battle_data['status']}")
        
        # Wait for battle to complete
        print("\nWaiting for battle to complete...")
        while True:
            await asyncio.sleep(2)
            
            status_response = await client.get(f"{api_url}/battles/{battle_id}")
            status_data = status_response.json()
            
            print(f"Status: {status_data['status']} - Progress: {status_data.get('progress', 0)}%")
            
            if status_data["status"] in ["completed", "failed"]:
                break
        
        # Get final result
        print("\n" + "="*60)
        print("BATTLE RESULT")
        print("="*60)
        
        if status_data["status"] == "completed":
            result = status_data["result"]
            print(f"Winner: {result['winner']}")
            print(f"Total turns: {result['turn_count']}")
            print(f"Duration: {result.get('duration', 'N/A')}s")
            
            # Print final entity states
            print("\nFinal States:")
            for entity_id, entity in result.get("final_state", {}).get("entities", {}).items():
                print(f"  {entity_id}: {entity['health']}/{entity['max_health']} HP")
            
            # Save replay
            replay_file = f"battle_{battle_id}_replay.json"
            with open(replay_file, "w") as f:
                json.dump(result["replay"], f, indent=2)
            print(f"\nReplay saved to: {replay_file}")
        else:
            print(f"Battle failed: {status_data.get('error', 'Unknown error')}")


async def stream_battle(api_url: str = "http://localhost:8000"):
    """Run a battle and stream progress in real-time"""
    
    async with httpx.AsyncClient() as client:
        # Create battle
        print("Creating battle with streaming...")
        response = await client.post(
            f"{api_url}/battles",
            json={
                "players": [
                    {"id": "player1", "name": "Bot 1", "code": AGGRESSIVE_STRATEGY},
                    {"id": "player2", "name": "Bot 2", "code": DEFENSIVE_STRATEGY},
                ],
            },
            timeout=30.0,
        )
        
        battle_id = response.json()["battle_id"]
        print(f"Battle ID: {battle_id}\n")
        
        # Stream progress
        print("Streaming battle progress...")
        print("-" * 60)
        
        async with client.stream("GET", f"{api_url}/battles/{battle_id}/stream") as stream_response:
            async for line in stream_response.aiter_lines():
                if line.startswith("data: "):
                    data = json.loads(line[6:])
                    
                    if data["type"] == "progress":
                        print(f"Turn {data['turn']}/{data.get('max_turns', '?')}: {data.get('message', '')}")
                    
                    elif data["type"] == "completed":
                        print("\n" + "="*60)
                        print(f"Battle completed! Winner: {data['result']['winner']}")
                        print(f"Total turns: {data['result']['turn_count']}")
                        print("="*60)
                        break
                    
                    elif data["type"] == "error":
                        print(f"\nError: {data['error']}")
                        break


if __name__ == "__main__":
    import sys
    
    mode = sys.argv[1] if len(sys.argv) > 1 else "wait"
    
    if mode == "stream":
        print("Running battle with streaming...\n")
        asyncio.run(stream_battle())
    else:
        print("Running battle with polling...\n")
        asyncio.run(run_battle())
