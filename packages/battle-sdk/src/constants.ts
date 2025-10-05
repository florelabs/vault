/**
 * @fileoverview Game constants and configuration
 */

/**
 * Action point costs
 */
export const ACTION_COSTS = {
  /** Cost to perform a basic attack */
  ATTACK: 1,
  /** Cost to move one tile */
  MOVE: 1,
  /** Cost to use a skill (varies by skill) */
  SKILL_BASE: 1,
} as const;

/**
 * Movement constants
 */
export const MOVEMENT = {
  /** Base movement range per turn */
  BASE_RANGE: 5,
  /** Movement points per turn */
  POINTS_PER_TURN: 3,
} as const;

/**
 * Combat constants
 */
export const COMBAT = {
  /** Base attack range (meters) */
  BASE_ATTACK_RANGE: 2,
  /** Maximum scan radius (meters) */
  MAX_SCAN_RADIUS: 50,
  /** Critical hit multiplier */
  CRIT_MULTIPLIER: 2.0,
} as const;

/**
 * Resource limits
 */
export const LIMITS = {
  /** Maximum player memory size (bytes) */
  MAX_MEMORY_SIZE: 1024,
  /** Maximum code execution time (ms) */
  MAX_EXECUTION_TIME: 100,
  /** Maximum code length (characters) */
  MAX_CODE_LENGTH: 5000,
  /** Maximum loop iterations */
  MAX_ITERATIONS: 1000,
} as const;

/**
 * Validation error messages
 */
export const ERRORS = {
  NO_TARGET: "No target specified",
  INVALID_TARGET: "Invalid target",
  OUT_OF_RANGE: "Target out of range",
  NO_ACTION_POINTS: "Insufficient action points",
  NO_MOVEMENT_POINTS: "Insufficient movement points",
  TERRAIN_BLOCKED: "Terrain is blocked",
  SKILL_ON_COOLDOWN: "Skill is on cooldown",
  SKILL_NOT_FOUND: "Skill not found",
  INVALID_POSITION: "Invalid position",
  EXECUTION_TIMEOUT: "Execution timeout exceeded",
  MEMORY_LIMIT: "Memory limit exceeded",
} as const;
