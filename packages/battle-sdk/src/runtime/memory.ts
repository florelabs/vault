/**
 * @fileoverview Player memory serialization and sandboxing
 */

import { LIMITS, ERRORS } from "../constants.js";
import type { PlayerMemory } from "../types.js";

/**
 * Serialize player memory to JSON string
 */
export function serializeMemory(memory: PlayerMemory): string {
  return JSON.stringify(memory);
}

/**
 * Deserialize player memory from JSON string
 */
export function deserializeMemory(json: string): PlayerMemory {
  try {
    return JSON.parse(json) as PlayerMemory;
  } catch {
    return {};
  }
}

/**
 * Validate memory size (enforce 1KB limit)
 */
export function validateMemorySize(memory: PlayerMemory): {
  valid: boolean;
  size: number;
  reason?: string;
} {
  const serialized = serializeMemory(memory);
  const size = new Blob([serialized]).size;

  if (size > LIMITS.MAX_MEMORY_SIZE) {
    return {
      valid: false,
      size,
      reason: ERRORS.MEMORY_LIMIT,
    };
  }

  return { valid: true, size };
}

/**
 * Sanitize memory (remove non-serializable values)
 */
export function sanitizeMemory(memory: PlayerMemory): PlayerMemory {
  const sanitized: PlayerMemory = {};

  for (const [key, value] of Object.entries(memory)) {
    // Only allow primitive types and plain objects/arrays
    const type = typeof value;
    if (
      type === "string" ||
      type === "number" ||
      type === "boolean" ||
      value === null ||
      Array.isArray(value) ||
      (type === "object" && value !== undefined && value.constructor === Object)
    ) {
      sanitized[key] = value;
    }
  }

  return sanitized;
}

/**
 * Create a proxied memory object with size validation
 */
export function createSandboxedMemory(
  initial: PlayerMemory = {},
): PlayerMemory {
  const memory = { ...initial };

  return new Proxy(memory, {
    set(target, prop, value) {
      if (typeof prop === "string") {
        target[prop] = value;

        // Validate size after modification
        const validation = validateMemorySize(target);
        if (!validation.valid) {
          // Revert change
          delete target[prop];
          throw new Error(
            `${ERRORS.MEMORY_LIMIT}: ${validation.size}/${LIMITS.MAX_MEMORY_SIZE} bytes`,
          );
        }
      }
      return true;
    },
  });
}
