# Battle SDK Development Workflow

## 📦 Package Complete!

The `@florelabs/battle-sdk` package is now ready. Here's what was built:

### File Structure

```
packages/battle-sdk/
├── src/
│   ├── index.ts              ✅ Main exports
│   ├── types.ts              ✅ TypeScript definitions (source of truth)
│   ├── validators.ts         ✅ Action validation logic
│   ├── constants.ts          ✅ Game constants
│   └── runtime/
│       ├── lua-bridge.ts     ✅ JS ↔ Lua bridge utilities
│       └── memory.ts         ✅ Player memory sandboxing
├── dist/
│   ├── index.mjs             ✅ ESM bundle
│   ├── index.cjs             ✅ CommonJS bundle
│   ├── index.d.ts            ✅ TypeScript declarations
│   └── lua/
│       ├── sdk-types.lua     ✅ EmmyLua annotations
│       └── sdk.lua           ✅ Lua SDK stub
├── scripts/
│   └── generate-lua-bindings.ts  ✅ Codegen (TS → Lua)
├── examples/
│   ├── basic-strategy.lua    ✅ Simple combat AI
│   └── advanced-strategy.lua ✅ Complex decision-making
└── .luarc.json               ✅ Lua LSP configuration
```

## 🚀 Development Workflow (Answering Your Question)

### Phase 1: Write Lua Strategy with IDE Support

1. **Create a new Lua file** (e.g., `my-strategy.lua`)
2. **Add type annotation at the top**:

```lua
---@type fun(): nil
function onTurn()
  -- Your IDE now has full autocomplete!
  local enemies = sdk.scan(15) -- ← Autocomplete works here
  
  if #enemies > 0 then
    local result = sdk.attack(enemies[1].id) -- ← And here
    print(result.success)
  end
end
```

3. **IDE Features Available**:
   - ✅ Autocomplete for `sdk.*` functions
   - ✅ Type hints for parameters
   - ✅ Hover documentation
   - ✅ Error highlighting for wrong types

### Phase 2: Test with Server Executor (Coming Next)

Once we build the server executor, you'll be able to:

```bash
# In your development environment
pnpm test:strategy my-strategy.lua
```

This will:
1. Load your Lua script
2. Execute it in a sandboxed Lua VM (Lupa/Wasmoon)
3. Inject the SDK bindings
4. Run simulated battles
5. Show results (damage dealt, turns survived, etc.)

### Phase 3: Development Environment Setup

**Recommended VS Code Extensions**:
- [Lua Language Server](https://marketplace.visualstudio.com/items?itemName=sumneko.lua)
- [Lua Debug](https://marketplace.visualstudio.com/items?itemName=actboy168.lua-debug)

**Workspace Settings** (`.vscode/settings.json`):
```json
{
  "Lua.workspace.library": [
    "packages/battle-sdk/dist/lua"
  ],
  "Lua.diagnostics.globals": ["sdk"],
  "Lua.hint.enable": true
}
```

## 🔄 Full Development Loop

```
┌─────────────────────────────────────────────────────────┐
│ 1. Write Lua Strategy                                   │
│    my-strategy.lua                                      │
│    (Full autocomplete from sdk-types.lua)               │
└─────────────────┬───────────────────────────────────────┘
                  │
                  v
┌─────────────────────────────────────────────────────────┐
│ 2. Test Locally                                         │
│    pnpm test:strategy my-strategy.lua                   │
│    (Uses @florelabs/battle-sdk + server executor)       │
└─────────────────┬───────────────────────────────────────┘
                  │
                  v
┌─────────────────────────────────────────────────────────┐
│ 3. Iterate                                              │
│    - See battle results                                 │
│    - Tweak strategy                                     │
│    - Re-run tests                                       │
└─────────────────┬───────────────────────────────────────┘
                  │
                  v
┌─────────────────────────────────────────────────────────┐
│ 4. Deploy                                               │
│    - Upload to server                                   │
│    - Run in production VM                               │
│    - Compete against other players                      │
└─────────────────────────────────────────────────────────┘
```

## 📝 Usage Examples

### TypeScript (Server-side)

```typescript
import type { BattleSDK, Entity } from '@florelabs/battle-sdk';
import { validateAttack, COMBAT } from '@florelabs/battle-sdk';

// Use in your server executor
function createSDKForPlayer(battleState: BattleState): BattleSDK {
  return {
    scan: (radius) => findEntitiesInRadius(battleState, radius),
    attack: (targetId) => {
      const result = validateAttack(/* ... */);
      if (result.valid) {
        return executeAttack(targetId);
      }
      return { success: false, reason: result.reason };
    },
    // ... other methods
  };
}
```

### Lua (Player Code)

```lua
-- examples/basic-strategy.lua
function onTurn()
  local enemies = sdk.scan(15)
  
  if #enemies > 0 then
    -- Find weakest enemy
    local target = enemies[1]
    for _, enemy in ipairs(enemies) do
      if enemy.health < target.health then
        target = enemy
      end
    end
    
    -- Attack or move closer
    local result = sdk.attack(target.id)
    if not result.success then
      -- Out of range, move closer
      sdk.move(target.position.x, target.position.y)
    end
  end
end
```

## 🔧 Building & Testing

### Build SDK
```bash
cd packages/battle-sdk
pnpm build
```

### Run Tests (once we add them)
```bash
pnpm test
```

### Generate Lua Bindings Only
```bash
pnpm generate:lua
```

### Watch Mode (for development)
```bash
pnpm dev
```

## 🎯 Next Steps

1. **Server Executor Package** 
   - Python + Lupa OR Node.js + Wasmoon
   - Loads Lua scripts
   - Injects SDK bindings
   - Executes battles
   - Returns results

2. **Client Executor Package**
   - Wasmoon in browser
   - For PvE battles
   - Real-time visualization

3. **Integration Tests**
   - Test strategies against mock battles
   - Validate memory sandboxing
   - Measure performance

## 📚 Key Design Decisions

✅ **TypeScript as Source of Truth**
- All types defined in `src/types.ts`
- Generate Lua/Python/Rust bindings from TS
- Single source maintains consistency

✅ **Direct Mutation Model**
- Actions mutate state immediately if valid
- Pre-action validation prevents corruption
- Audit logs for replay/debugging

✅ **Sandboxed Memory**
- 1KB limit enforced
- Automatic size validation
- Only JSON-serializable values

✅ **EmmyLua Annotations**
- Full IDE autocomplete for Lua
- Type checking in development
- Better DX than raw Lua

## 🤝 Questions Answered

**Q: Can I write Lua scripts with type safety and autocompletion?**
✅ Yes! Use VS Code + Lua Language Server + `.luarc.json`

**Q: Can I execute them using the SDK as a dev dependency?**
✅ Yes! Once we build the server executor, you can:
```bash
pnpm add -D @florelabs/battle-sdk @florelabs/battle-executor
pnpm test:strategy my-strategy.lua
```

**Q: Will this work in both development and production?**
✅ Yes! Same SDK, same validators, same types across all environments.

## 🎉 Ready for Server Executor!

The SDK foundation is complete. We can now build:
- Server executor (Python + Lupa or Node + Wasmoon)
- Client executor (Browser + Wasmoon)
- Test harness for strategy development
- Integration with battle-viewer

Let me know when you're ready to build the server executor!
