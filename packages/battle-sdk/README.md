# @florelabs/battle-sdk

Type-safe SDK for battle arena game logic with TypeScript + Lua bindings.

## 🎯 Purpose

This package provides:

- **TypeScript type definitions** for battle game logic (source of truth)
- **Auto-generated Lua type annotations** for IDE support (EmmyLua/LuaLS)
- **Validation utilities** for pre-action checks
- **Runtime bridge utilities** for Lua ↔ JS/Python interop
- **Memory sandboxing** for player-managed state

## 📦 Installation

```bash
pnpm add @florelabs/battle-sdk
```

## 🚀 Usage

### TypeScript (Client/Server)

```typescript
import type { BattleSDK, Entity, ActionResult } from '@florelabs/battle-sdk';
import { validateAttack, COMBAT } from '@florelabs/battle-sdk';

// Use types in your battle logic
function processPlayerTurn(sdk: BattleSDK) {
  const enemies = sdk.scan(COMBAT.MAX_SCAN_RADIUS);
  
  if (enemies.length > 0) {
    const result: ActionResult = sdk.attack(enemies[0].id);
    console.log(result.success ? 'Hit!' : result.reason);
  }
}
```

### Lua (Player Code)

```lua
-- Import type definitions for IDE autocomplete
-- Add to your .luarc.json or workspace settings

---@type fun(): nil
function onTurn()
  -- Full autocomplete support
  local enemies = sdk.scan(15)
  
  if #enemies > 0 then
    local result = sdk.attack(enemies[1].id)
    
    if result.success then
      sdk.memory.kills = (sdk.memory.kills or 0) + 1
    end
  end
end
```

### IDE Setup for Lua

1. Install [lua-language-server](https://github.com/LuaLS/lua-language-server) extension in VS Code
2. Create `.luarc.json` in your Lua project:

```json
{
  "workspace.library": [
    "node_modules/@florelabs/battle-sdk/dist/lua"
  ],
  "diagnostics.globals": ["sdk"]
}
```

3. Now you'll get full autocomplete for the SDK in Lua files!

## 📖 API Reference

### Core Types

#### `Entity`

Represents a character or object in the battle.

```typescript
interface Entity {
  id: string;
  type: 'ally' | 'enemy' | 'neutral' | 'obstacle';
  position: { x: number; y: number };
  health: number;
  maxHealth: number;
  distance: number; // From current character
  weapon?: {
    name: string;
    damage: number;
    range: number;
    cooldown: number;
  };
}
```

#### `ActionResult`

Result of an action attempt.

```typescript
interface ActionResult {
  success: boolean;
  reason?: string; // e.g., "Out of range", "No action points"
  value?: number; // e.g., damage dealt
  metadata?: Record<string, unknown>;
}
```

#### `BattleSDK`

Main SDK interface available to player code.

```typescript
interface BattleSDK {
  scan(radius: number): Entity[];
  attack(targetId: string): ActionResult;
  move(x: number, y: number): ActionResult;
  useSkill(skillName: string, targetId?: string): ActionResult;
  getAvailableSkills(): string[];
  distance(from: Position, to: Position): number;
  
  memory: Record<string, unknown>; // Persistent between turns
  context: BattleContext; // Current turn state
}
```

### Constants

```typescript
import { COMBAT, LIMITS, ERRORS } from '@florelabs/battle-sdk';

console.log(COMBAT.MAX_SCAN_RADIUS); // 50
console.log(LIMITS.MAX_MEMORY_SIZE); // 1024 bytes
console.log(ERRORS.OUT_OF_RANGE); // "Target out of range"
```

### Validators

```typescript
import { validateAttack, validateMove } from '@florelabs/battle-sdk';

const ctx: ActionContext = {
  actor: myEntity,
  target: enemyEntity,
  battleState: currentState,
};

const result = validateAttack(ctx);
if (result.valid) {
  // Proceed with attack
} else {
  console.error(result.reason);
}
```

### Runtime Utilities

#### Memory Management

```typescript
import {
  createSandboxedMemory,
  validateMemorySize,
  sanitizeMemory,
} from '@florelabs/battle-sdk';

// Create sandboxed memory (throws on size exceeded)
const memory = createSandboxedMemory({ kills: 0 });
memory.kills = 5; // OK
memory.hugeArray = new Array(10000); // Throws: Memory limit exceeded

// Validate size
const validation = validateMemorySize(memory);
console.log(`Memory: ${validation.size}/${LIMITS.MAX_MEMORY_SIZE} bytes`);

// Sanitize (remove functions, classes, etc.)
const clean = sanitizeMemory(dirtyMemory);
```

#### Lua Bridge

```typescript
import { entityToLua, contextToLua, actionResultToLua } from '@florelabs/battle-sdk';

// Convert JS objects to Lua-friendly format
const luaEntity = entityToLua(jsEntity);
const luaContext = contextToLua(battleContext);
const luaResult = actionResultToLua(actionResult);

// Use with Lua VM (Wasmoon, Lupa, etc.)
lua.global.set('context', luaContext);
```

## 🔧 Development

### Build

```bash
pnpm build
```

This will:
1. Generate Lua bindings (`dist/lua/sdk-types.lua`, `dist/lua/sdk.lua`)
2. Build TypeScript to ESM/CJS (`dist/index.mjs`, `dist/index.cjs`)
3. Generate type declarations (`dist/index.d.ts`)

### Test

```bash
pnpm test
```

### Generate Lua Bindings Only

```bash
pnpm generate:lua
```

## 📁 Package Exports

```json
{
  ".": "./dist/index.mjs", // TypeScript SDK
  "./lua": "./dist/lua/sdk.lua", // Lua SDK stub
  "./lua-types": "./dist/lua/sdk-types.lua" // EmmyLua annotations
}
```

## 🎓 Examples

See `examples/` directory:

- [`basic-strategy.lua`](./examples/basic-strategy.lua) - Simple combat logic
- [`advanced-strategy.lua`](./examples/advanced-strategy.lua) - Complex decision-making

## 🔗 Integration

### With Battle Viewer

```typescript
import type { BattleSDK } from '@florelabs/battle-sdk';
import '@florelabs/battle-viewer';

// Provide SDK to player code, render results with battle-viewer
```

### With Battle Blocks

```typescript
import '@florelabs/battle-blocks';
import type { BattleSDK } from '@florelabs/battle-sdk';

// Generate Lua code from blocks, execute with SDK
```

## 📄 License

MIT

## 🤝 Contributing

See [CONTRIBUTING.md](../../CONTRIBUTING.md) for guidelines.

## 🔮 Future Enhancements

- [ ] Python type stubs generation
- [ ] Rust trait generation
- [ ] JSON Schema export
- [ ] More comprehensive validation rules
- [ ] Built-in skill definitions
- [ ] Terrain pathfinding utilities
