/**
 * @florelabs/battle-sdk
 * Type-safe SDK for battle arena game logic
 */

// Core types
export type {
  Position,
  EntityType,
  Entity,
  TerrainTile,
  TerrainInfo,
  ActionResult,
  BattleContext,
  PlayerMemory,
  BattleSDK,
  ValidationResult,
  ActionContext,
  BattleState,
  TurnAuditLog,
  ExecutionResult,
} from "./types.js";

// Constants
export { ACTION_COSTS, MOVEMENT, COMBAT, LIMITS, ERRORS } from "./constants.js";

// Validators
export {
  calculateDistance,
  validateAttack,
  validateMove,
  validateSkill,
  validateScan,
} from "./validators.js";

// Runtime utilities
export {
  serializeMemory,
  deserializeMemory,
  validateMemorySize,
  sanitizeMemory,
  createSandboxedMemory,
} from "./runtime/memory.js";

export {
  entityToLua,
  entitiesToLua,
  positionToLua,
  positionFromLua,
  actionResultToLua,
  contextToLua,
  stringFromLua,
  numberFromLua,
  booleanFromLua,
  hashState,
} from "./runtime/lua-bridge.js";
