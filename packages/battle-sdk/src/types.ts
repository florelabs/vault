/**
 * @fileoverview Battle SDK type definitions
 * Source of truth for all language bindings (Lua, Python, Rust)
 */

/**
 * Position in 2D battle space
 */
export interface Position {
  x: number;
  y: number;
}

/**
 * Entity type classification
 */
export type EntityType = "ally" | "enemy" | "neutral" | "obstacle";

/**
 * Combat entity (player, enemy, NPC)
 */
export interface Entity {
  /** Unique identifier */
  id: string;
  /** Entity classification */
  type: EntityType;
  /** Current position */
  position: Position;
  /** Current health points */
  health: number;
  /** Maximum health capacity */
  maxHealth: number;
  /** Distance from current character (meters) */
  distance: number;
  /** Optional: equipped weapon */
  weapon?: {
    name: string;
    damage: number;
    range: number;
    cooldown: number;
  };
  /** Optional: active status effects */
  effects?: Array<{
    name: string;
    duration: number;
    stacks?: number;
  }>;
}

/**
 * Terrain tile information
 */
export interface TerrainTile {
  position: Position;
  type: "walkable" | "blocked" | "hazard" | "cover";
  /** Movement cost multiplier (1.0 = normal) */
  movementCost: number;
  /** Optional: visual theme */
  theme?: string;
}

/**
 * Terrain grid information
 */
export interface TerrainInfo {
  width: number;
  height: number;
  tiles: TerrainTile[];
  /** Check if position is walkable */
  isWalkable(x: number, y: number): boolean;
  /** Get tile at position */
  getTile(x: number, y: number): TerrainTile | null;
}

/**
 * Result of an action attempt
 */
export interface ActionResult {
  /** Whether action succeeded */
  success: boolean;
  /** Human-readable reason (if failed) */
  reason?: string;
  /** Optional: numeric result (e.g., damage dealt) */
  value?: number;
  /** Optional: additional metadata */
  metadata?: Record<string, unknown>;
}

/**
 * Battle context available each turn
 */
export interface BattleContext {
  /** Current turn number (0-indexed) */
  turn: number;
  /** Current character state */
  self: Entity;
  /** Visible allied entities */
  allies: Entity[];
  /** Visible enemy entities */
  enemies: Entity[];
  /** Terrain information */
  terrain: TerrainInfo;
  /** Remaining action points this turn */
  actionPoints: number;
  /** Remaining movement points this turn */
  movementPoints: number;
}

/**
 * Player-managed persistent memory
 * Max 1KB serialized JSON
 */
export type PlayerMemory = Record<string, unknown>;

/**
 * Battle SDK interface
 * All functions available to player code
 */
export interface BattleSDK {
  /**
   * Scan for entities within radius
   * Read-only, always succeeds
   * @param radius - Detection range in meters
   * @returns Array of detected entities
   */
  scan(radius: number): Entity[];

  /**
   * Attack target entity
   * Mutates state if valid
   * @param targetId - Unique entity identifier
   * @returns ActionResult with success flag and details
   */
  attack(targetId: string): ActionResult;

  /**
   * Move character to position
   * Mutates state if valid
   * @param x - X coordinate
   * @param y - Y coordinate
   * @returns ActionResult with success flag and details
   */
  move(x: number, y: number): ActionResult;

  /**
   * Use character skill/ability
   * Mutates state if valid
   * @param skillName - Name of skill to activate
   * @param targetId - Optional target (for targeted skills)
   * @returns ActionResult with success flag and details
   */
  useSkill(skillName: string, targetId?: string): ActionResult;

  /**
   * Get available skills for current character
   * Read-only
   * @returns Array of skill names
   */
  getAvailableSkills(): string[];

  /**
   * Calculate distance between two positions
   * Utility function, read-only
   * @param from - Start position
   * @param to - End position
   * @returns Distance in meters
   */
  distance(from: Position, to: Position): number;

  /**
   * Player-managed memory (persists between turns)
   * Sandboxed: max 1KB serialized JSON
   */
  memory: PlayerMemory;

  /**
   * Read-only context (current turn, self state)
   */
  context: BattleContext;
}

/**
 * Validation result for pre-action checks
 */
export interface ValidationResult {
  valid: boolean;
  reason?: string;
}

/**
 * Action context for validation
 */
export interface ActionContext {
  actor: Entity;
  target?: Entity;
  battleState: BattleState;
}

/**
 * Battle state (full game state)
 */
export interface BattleState {
  turn: number;
  entities: Map<string, Entity>;
  terrain: TerrainInfo;
  effects: Array<{
    id: string;
    name: string;
    target: string;
    duration: number;
  }>;
}

/**
 * Turn audit log entry
 */
export interface TurnAuditLog {
  turn: number;
  playerId: string;
  actions: Array<{
    type: "scan" | "attack" | "move" | "useSkill";
    timestamp: number;
    input: unknown;
    output: unknown;
    stateHash: string;
  }>;
  finalStateHash: string;
  errors?: string[];
}

/**
 * Execution result from Lua VM
 */
export interface ExecutionResult {
  success: boolean;
  auditLog: TurnAuditLog;
  error?: {
    message: string;
    stack?: string;
    line?: number;
  };
  performance: {
    executionTime: number;
    memoryUsed: number;
  };
}
