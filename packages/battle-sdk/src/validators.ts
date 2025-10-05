/**
 * @fileoverview Pre-action validation logic
 */

import type {
  ActionContext,
  ValidationResult,
  Position,
} from "./types.js";
import { COMBAT, ERRORS, ACTION_COSTS } from "./constants.js";

/**
 * Calculate Euclidean distance between two positions
 */
export function calculateDistance(from: Position, to: Position): number {
  const dx = to.x - from.x;
  const dy = to.y - from.y;
  return Math.sqrt(dx * dx + dy * dy);
}

/**
 * Validate attack action
 */
export function validateAttack(ctx: ActionContext): ValidationResult {
  if (!ctx.target) {
    return { valid: false, reason: ERRORS.NO_TARGET };
  }

  if (ctx.actor.id === ctx.target.id) {
    return { valid: false, reason: ERRORS.INVALID_TARGET };
  }

  // Check action points
  const actionPoints = (ctx.actor as any).actionPoints ?? 0;
  if (actionPoints < ACTION_COSTS.ATTACK) {
    return { valid: false, reason: ERRORS.NO_ACTION_POINTS };
  }

  // Check range
  const distance = calculateDistance(ctx.actor.position, ctx.target.position);
  const weaponRange = ctx.actor.weapon?.range ?? COMBAT.BASE_ATTACK_RANGE;

  if (distance > weaponRange) {
    return { valid: false, reason: ERRORS.OUT_OF_RANGE };
  }

  return { valid: true };
}

/**
 * Validate move action
 */
export function validateMove(
  ctx: ActionContext,
  x: number,
  y: number,
): ValidationResult {
  const targetPos = { x, y };

  // Check movement points
  const movementPoints = (ctx.actor as any).movementPoints ?? 0;
  if (movementPoints < ACTION_COSTS.MOVE) {
    return { valid: false, reason: ERRORS.NO_MOVEMENT_POINTS };
  }

  // Check if position is valid
  const isValid =
    targetPos.x >= 0 &&
    targetPos.x < ctx.battleState.terrain.width &&
    targetPos.y >= 0 &&
    targetPos.y < ctx.battleState.terrain.height;

  if (!isValid) {
    return { valid: false, reason: ERRORS.INVALID_POSITION };
  }

  // Check terrain walkability
  if (!ctx.battleState.terrain.isWalkable(x, y)) {
    return { valid: false, reason: ERRORS.TERRAIN_BLOCKED };
  }

  return { valid: true };
}

/**
 * Validate skill usage
 */
export function validateSkill(
  ctx: ActionContext,
  _skillName: string,
  _targetId?: string,
): ValidationResult {
  // Check action points
  const actionPoints = (ctx.actor as any).actionPoints ?? 0;
  if (actionPoints < ACTION_COSTS.SKILL_BASE) {
    return { valid: false, reason: ERRORS.NO_ACTION_POINTS };
  }

  // TODO: Check skill availability
  // TODO: Check skill cooldown
  // TODO: Check skill range if targeted

  return { valid: true };
}

/**
 * Validate scan action (always succeeds, but can be limited)
 */
export function validateScan(
  _ctx: ActionContext,
  radius: number,
): ValidationResult {
  if (radius > COMBAT.MAX_SCAN_RADIUS) {
    return {
      valid: false,
      reason: `Scan radius exceeds maximum (${COMBAT.MAX_SCAN_RADIUS}m)`,
    };
  }

  return { valid: true };
}
