# Quick Start: Developing Battle Strategies

This guide shows you how to write Lua battle strategies with full IDE support.

## Prerequisites

1. **VS Code** with [Lua Language Server](https://marketplace.visualstudio.com/items?itemName=sumneko.lua) extension
2. **Node.js** and **pnpm** installed
3. This package built: `pnpm build`

## Step 1: Create Your Strategy File

Create a new file `my-strategy.lua`:

```lua
---@type fun(): nil
function onTurn()
  -- TODO: Write your strategy
end
```

## Step 2: Configure Lua LSP

Create `.luarc.json` in your project root:

```json
{
  "workspace.library": [
    "node_modules/@florelabs/battle-sdk/dist/lua"
  ],
  "diagnostics.globals": ["sdk"]
}
```

## Step 3: Write Your Strategy (with Autocomplete!)

```lua
---@type fun(): nil
function onTurn()
  -- Type 'sdk.' and VS Code will show all available methods!
  
  -- Scan for enemies
  local enemies = sdk.scan(15) -- ← Autocomplete works here
  
  -- Check context
  local self = sdk.context.self
  local turn = sdk.context.turn
  
  -- Make decisions
  if #enemies > 0 then
    local target = enemies[1]
    
    -- Try to attack
    local result = sdk.attack(target.id)
    
    if result.success then
      -- Track stats in memory
      sdk.memory.kills = (sdk.memory.kills or 0) + 1
    else
      -- Move closer if attack failed
      if result.reason == "Target out of range" then
        sdk.move(target.position.x, target.position.y)
      end
    end
  end
end
```

## Step 4: Test Your Strategy (Coming Soon)

Once the server executor is built, you'll run:

```bash
pnpm test:strategy my-strategy.lua
```

## Available SDK Methods

### `sdk.scan(radius: number): Entity[]`
Scan for entities within radius (meters).

```lua
local enemies = sdk.scan(20)
for _, enemy in ipairs(enemies) do
  print(enemy.id, enemy.health, enemy.distance)
end
```

### `sdk.attack(targetId: string): ActionResult`
Attack a target entity.

```lua
local result = sdk.attack(enemy.id)
if result.success then
  print("Hit for", result.value, "damage")
else
  print("Miss:", result.reason)
end
```

### `sdk.move(x: number, y: number): ActionResult`
Move to a position.

```lua
local result = sdk.move(10, 5)
if not result.success then
  print("Can't move:", result.reason)
end
```

### `sdk.useSkill(skillName: string, targetId?: string): ActionResult`
Use a character skill.

```lua
local result = sdk.useSkill("fireball", enemy.id)
if result.success then
  print("Cast fireball for", result.value, "damage")
end
```

### `sdk.getAvailableSkills(): string[]`
Get list of available skills.

```lua
local skills = sdk.getAvailableSkills()
for _, skill in ipairs(skills) do
  print("Available:", skill)
end
```

### `sdk.distance(from: Position, to: Position): number`
Calculate distance between two positions.

```lua
local dist = sdk.distance(
  {x = 0, y = 0},
  {x = 3, y = 4}
)
print(dist) -- 5.0
```

## Context & Memory

### `sdk.context`
Current turn state (read-only).

```lua
local ctx = sdk.context
print("Turn:", ctx.turn)
print("My HP:", ctx.self.health, "/", ctx.self.maxHealth)
print("Action Points:", ctx.actionPoints)
print("Movement Points:", ctx.movementPoints)
print("Allies:", #ctx.allies)
print("Enemies:", #ctx.enemies)
```

### `sdk.memory`
Persistent storage between turns (max 1KB).

```lua
-- Initialize
sdk.memory.strategy = sdk.memory.strategy or "aggressive"
sdk.memory.kills = sdk.memory.kills or 0

-- Update
sdk.memory.kills = sdk.memory.kills + 1

-- Store complex data
sdk.memory.targetHistory = {
  lastTarget = "enemy-123",
  previousTargets = {"enemy-456", "enemy-789"}
}
```

## Common Patterns

### Find Closest Enemy
```lua
local enemies = sdk.scan(20)
if #enemies > 0 then
  local closest = enemies[1]
  for _, enemy in ipairs(enemies) do
    if enemy.distance < closest.distance then
      closest = enemy
    end
  end
  sdk.attack(closest.id)
end
```

### Kiting (Hit and Run)
```lua
local enemies = sdk.scan(15)
if #enemies > 0 then
  local target = enemies[1]
  
  -- Attack if in range
  if target.distance <= 5 then
    sdk.attack(target.id)
    
    -- Back away
    local dx = sdk.context.self.position.x - target.position.x
    local dy = sdk.context.self.position.y - target.position.y
    local dist = math.sqrt(dx * dx + dy * dy)
    
    if dist > 0 then
      local retreatX = sdk.context.self.position.x + (dx / dist) * 2
      local retreatY = sdk.context.self.position.y + (dy / dist) * 2
      sdk.move(retreatX, retreatY)
    end
  end
end
```

### Health-based Strategy
```lua
local healthPercent = sdk.context.self.health / sdk.context.self.maxHealth

if healthPercent < 0.3 then
  -- Defensive: retreat
  sdk.memory.strategy = "retreat"
elseif healthPercent > 0.7 then
  -- Aggressive: attack
  sdk.memory.strategy = "attack"
end
```

## Debugging Tips

### Log to Memory
```lua
sdk.memory.debug = sdk.memory.debug or {}
table.insert(sdk.memory.debug, {
  turn = sdk.context.turn,
  action = "attack",
  result = "success"
})
```

### Check Action Results
```lua
local result = sdk.attack(target.id)
if not result.success then
  print("Failed:", result.reason)
  -- Common reasons:
  -- "Target out of range"
  -- "Insufficient action points"
  -- "Invalid target"
end
```

## Examples

See the `examples/` directory:
- [`basic-strategy.lua`](./examples/basic-strategy.lua) - Simple combat logic
- [`advanced-strategy.lua`](./examples/advanced-strategy.lua) - Complex AI

## Next Steps

1. Write your strategy
2. Test locally (once executor is built)
3. Upload to server
4. Watch it fight!

Happy coding! 🎮
