-- Advanced Battle Strategy
-- Demonstrates complex decision-making and state management

---@type fun(): nil
function onTurn()
  local self = sdk.context.self
  local turn = sdk.context.turn
  local enemies = sdk.scan(20)
  local allies = sdk.context.allies
  
  -- Initialize strategy state
  if not sdk.memory.strategy then
    sdk.memory.strategy = "aggressive"
    sdk.memory.kills = 0
    sdk.memory.damageDealt = 0
  end
  
  -- Adapt strategy based on health
  local healthPercent = self.health / self.maxHealth
  
  if healthPercent < 0.3 then
    sdk.memory.strategy = "defensive"
  elseif healthPercent > 0.7 and #enemies > 0 then
    sdk.memory.strategy = "aggressive"
  else
    sdk.memory.strategy = "balanced"
  end
  
  -- Execute strategy
  if sdk.memory.strategy == "aggressive" then
    executeAggressiveStrategy(enemies, self)
  elseif sdk.memory.strategy == "defensive" then
    executeDefensiveStrategy(enemies, allies, self)
  else
    executeBalancedStrategy(enemies, self)
  end
end

---@param enemies Entity[]
---@param self Entity
function executeAggressiveStrategy(enemies, self)
  if #enemies == 0 then
    return
  end
  
  -- Target weakest enemy
  local target = findWeakestEnemy(enemies)
  
  -- Use skill if available
  local skills = sdk.getAvailableSkills()
  if #skills > 0 and sdk.context.actionPoints >= 2 then
    local result = sdk.useSkill(skills[1], target.id)
    if result.success then
      sdk.memory.damageDealt = (sdk.memory.damageDealt or 0) + (result.value or 0)
      return
    end
  end
  
  -- Otherwise, attack
  local result = sdk.attack(target.id)
  if result.success then
    sdk.memory.damageDealt = (sdk.memory.damageDealt or 0) + (result.value or 0)
  else
    -- Move closer
    moveToward(target.position, self.position)
  end
end

---@param enemies Entity[]
---@param allies Entity[]
---@param self Entity
function executeDefensiveStrategy(enemies, allies, self)
  -- Retreat toward nearest ally
  if #allies > 0 then
    local nearestAlly = allies[1]
    for _, ally in ipairs(allies) do
      if ally.distance < nearestAlly.distance then
        nearestAlly = ally
      end
    end
    
    moveToward(nearestAlly.position, self.position)
  else
    -- No allies, just retreat from enemies
    if #enemies > 0 then
      local closestEnemy = enemies[1]
      retreatFrom(closestEnemy.position, self.position)
    end
  end
end

---@param enemies Entity[]
---@param self Entity
function executeBalancedStrategy(enemies, self)
  if #enemies == 0 then
    return
  end
  
  -- Target closest enemy
  local target = enemies[1]
  
  -- Maintain optimal distance
  local optimalRange = self.weapon and self.weapon.range * 0.8 or 2
  
  if target.distance < optimalRange then
    -- Too close, back up
    retreatFrom(target.position, self.position)
  elseif target.distance > optimalRange * 1.2 then
    -- Too far, move closer
    moveToward(target.position, self.position)
  else
    -- Optimal range, attack
    sdk.attack(target.id)
  end
end

-- Helper functions

---@param enemies Entity[]
---@return Entity
function findWeakestEnemy(enemies)
  local weakest = enemies[1]
  for _, enemy in ipairs(enemies) do
    if enemy.health < weakest.health then
      weakest = enemy
    end
  end
  return weakest
end

---@param targetPos Position
---@param currentPos Position
function moveToward(targetPos, currentPos)
  local dx = targetPos.x - currentPos.x
  local dy = targetPos.y - currentPos.y
  local distance = math.sqrt(dx * dx + dy * dy)
  
  if distance > 0 and sdk.context.movementPoints > 0 then
    local stepX = currentPos.x + (dx / distance)
    local stepY = currentPos.y + (dy / distance)
    sdk.move(stepX, stepY)
  end
end

---@param threatPos Position
---@param currentPos Position
function retreatFrom(threatPos, currentPos)
  local dx = currentPos.x - threatPos.x
  local dy = currentPos.y - threatPos.y
  local distance = math.sqrt(dx * dx + dy * dy)
  
  if distance > 0 and sdk.context.movementPoints > 0 then
    local stepX = currentPos.x + (dx / distance)
    local stepY = currentPos.y + (dy / distance)
    sdk.move(stepX, stepY)
  end
end
