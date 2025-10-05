-- Basic Battle Strategy
-- This example demonstrates simple combat logic

---@type fun(): nil
function onTurn()
  -- Access current state
  local self = sdk.context.self
  local turn = sdk.context.turn
  
  -- Log to memory (for debugging)
  sdk.memory.turnsPlayed = (sdk.memory.turnsPlayed or 0) + 1
  
  -- Scan for enemies within 15 meters
  local enemies = sdk.scan(15)
  
  if #enemies == 0 then
    -- No enemies nearby, do nothing
    return
  end
  
  -- Find closest enemy
  local target = enemies[1]
  for _, enemy in ipairs(enemies) do
    if enemy.distance < target.distance then
      target = enemy
    end
  end
  
  -- Try to attack
  local attackResult = sdk.attack(target.id)
  
  if attackResult.success then
    -- Track successful attacks
    sdk.memory.totalAttacks = (sdk.memory.totalAttacks or 0) + 1
    sdk.memory.lastTarget = target.id
  else
    -- Attack failed (out of range, no AP, etc.)
    -- Try to move closer
    if sdk.context.movementPoints > 0 then
      local dx = target.position.x - self.position.x
      local dy = target.position.y - self.position.y
      local distance = math.sqrt(dx * dx + dy * dy)
      
      if distance > 0 then
        -- Move one step toward target
        local stepX = self.position.x + (dx / distance)
        local stepY = self.position.y + (dy / distance)
        sdk.move(stepX, stepY)
      end
    end
  end
end
