/**
 * @fileoverview Lua ↔ JavaScript bridge utilities
 */

import type { Entity, Position, ActionResult, BattleContext } from "../types.js";

/**
 * Convert JS Entity to Lua-friendly table
 */
export function entityToLua(entity: Entity): Record<string, unknown> {
  return {
    id: entity.id,
    type: entity.type,
    position: { x: entity.position.x, y: entity.position.y },
    health: entity.health,
    maxHealth: entity.maxHealth,
    distance: entity.distance,
    weapon: entity.weapon
      ? {
          name: entity.weapon.name,
          damage: entity.weapon.damage,
          range: entity.weapon.range,
          cooldown: entity.weapon.cooldown,
        }
      : null,
    effects: entity.effects ?? [],
  };
}

/**
 * Convert array of entities to Lua-friendly array (1-indexed)
 */
export function entitiesToLua(entities: Entity[]): Record<number, Record<string, unknown>> {
  const luaArray: Record<number, Record<string, unknown>> = {};
  entities.forEach((entity, index) => {
    luaArray[index + 1] = entityToLua(entity); // Lua is 1-indexed
  });
  return luaArray;
}

/**
 * Convert JS Position to Lua table
 */
export function positionToLua(pos: Position): Record<string, number> {
  return { x: pos.x, y: pos.y };
}

/**
 * Convert Lua table to JS Position
 */
export function positionFromLua(luaPos: Record<string, unknown>): Position {
  return {
    x: Number(luaPos.x ?? 0),
    y: Number(luaPos.y ?? 0),
  };
}

/**
 * Convert JS ActionResult to Lua table
 */
export function actionResultToLua(result: ActionResult): Record<string, unknown> {
  return {
    success: result.success,
    reason: result.reason ?? null,
    value: result.value ?? null,
    metadata: result.metadata ?? {},
  };
}

/**
 * Convert JS BattleContext to Lua table
 */
export function contextToLua(context: BattleContext): Record<string, unknown> {
  return {
    turn: context.turn,
    self: entityToLua(context.self),
    allies: entitiesToLua(context.allies),
    enemies: entitiesToLua(context.enemies),
    terrain: {
      width: context.terrain.width,
      height: context.terrain.height,
      // Note: isWalkable and getTile are functions, handled separately
    },
    actionPoints: context.actionPoints,
    movementPoints: context.movementPoints,
  };
}

/**
 * Extract string from Lua value
 */
export function stringFromLua(value: unknown): string {
  return String(value ?? "");
}

/**
 * Extract number from Lua value
 */
export function numberFromLua(value: unknown): number {
  const num = Number(value);
  return Number.isNaN(num) ? 0 : num;
}

/**
 * Extract boolean from Lua value
 */
export function booleanFromLua(value: unknown): boolean {
  return Boolean(value);
}

/**
 * Hash battle state for audit logs
 */
export function hashState(state: unknown): string {
  // Simple hash for now (use crypto in production)
  const json = JSON.stringify(state);
  let hash = 0;
  for (let i = 0; i < json.length; i++) {
    const char = json.charCodeAt(i);
    hash = (hash << 5) - hash + char;
    hash = hash & hash; // Convert to 32bit integer
  }
  return hash.toString(36);
}
