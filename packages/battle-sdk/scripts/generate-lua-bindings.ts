#!/usr/bin/env tsx
/**
 * @fileoverview Generate Lua type annotations from TypeScript SDK
 * Generates EmmyLua annotations for IDE autocomplete support
 */

import * as fs from "node:fs";
import * as path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

interface LuaType {
  name: string;
  fields: Array<{
    name: string;
    type: string;
    optional?: boolean;
    comment?: string;
  }>;
  functions?: Array<{
    name: string;
    params: Array<{ name: string; type: string }>;
    returns: string;
    comment?: string;
  }>;
}

/**
 * TypeScript to Lua type mapping
 */
function tsTypeToLua(tsType: string): string {
  const mapping: Record<string, string> = {
    string: "string",
    number: "number",
    boolean: "boolean",
    "void": "nil",
    "unknown": "any",
    "any": "any",
    "Position": "Position",
    "Entity": "Entity",
    "EntityType": "string",
    "ActionResult": "ActionResult",
    "BattleContext": "BattleContext",
    "PlayerMemory": "table",
    "TerrainInfo": "TerrainInfo",
  };

  // Handle arrays
  if (tsType.includes("[]")) {
    const elementType = tsType.replace("[]", "");
    return `${tsTypeToLua(elementType)}[]`;
  }

  // Handle optional types
  if (tsType.includes(" | undefined")) {
    return tsTypeToLua(tsType.replace(" | undefined", "")) + "?";
  }

  return mapping[tsType] || "any";
}

/**
 * Generate EmmyLua annotations
 */
function generateLuaTypes(): string {
  const types: LuaType[] = [
    {
      name: "Position",
      fields: [
        { name: "x", type: "number", comment: "X coordinate" },
        { name: "y", type: "number", comment: "Y coordinate" },
      ],
    },
    {
      name: "Entity",
      fields: [
        { name: "id", type: "string", comment: "Unique identifier" },
        { name: "type", type: "string", comment: "Entity type (ally/enemy/neutral)" },
        { name: "position", type: "Position", comment: "Current position" },
        { name: "health", type: "number", comment: "Current health points" },
        { name: "maxHealth", type: "number", comment: "Maximum health capacity" },
        { name: "distance", type: "number", comment: "Distance from self (meters)" },
        {
          name: "weapon",
          type: "table?",
          optional: true,
          comment: "Equipped weapon",
        },
        {
          name: "effects",
          type: "table[]?",
          optional: true,
          comment: "Active status effects",
        },
      ],
    },
    {
      name: "ActionResult",
      fields: [
        { name: "success", type: "boolean", comment: "Whether action succeeded" },
        {
          name: "reason",
          type: "string?",
          optional: true,
          comment: "Failure reason",
        },
        {
          name: "value",
          type: "number?",
          optional: true,
          comment: "Numeric result (e.g., damage)",
        },
        {
          name: "metadata",
          type: "table?",
          optional: true,
          comment: "Additional data",
        },
      ],
    },
    {
      name: "BattleContext",
      fields: [
        { name: "turn", type: "number", comment: "Current turn number" },
        { name: "self", type: "Entity", comment: "Current character" },
        { name: "allies", type: "Entity[]", comment: "Visible allies" },
        { name: "enemies", type: "Entity[]", comment: "Visible enemies" },
        { name: "terrain", type: "TerrainInfo", comment: "Terrain information" },
        { name: "actionPoints", type: "number", comment: "Remaining action points" },
        { name: "movementPoints", type: "number", comment: "Remaining movement points" },
      ],
    },
    {
      name: "TerrainInfo",
      fields: [
        { name: "width", type: "number", comment: "Grid width" },
        { name: "height", type: "number", comment: "Grid height" },
      ],
      functions: [
        {
          name: "isWalkable",
          params: [
            { name: "x", type: "number" },
            { name: "y", type: "number" },
          ],
          returns: "boolean",
          comment: "Check if position is walkable",
        },
        {
          name: "getTile",
          params: [
            { name: "x", type: "number" },
            { name: "y", type: "number" },
          ],
          returns: "table?",
          comment: "Get tile at position",
        },
      ],
    },
    {
      name: "sdk",
      fields: [
        { name: "memory", type: "table", comment: "Persistent player memory" },
        { name: "context", type: "BattleContext", comment: "Current battle context" },
      ],
      functions: [
        {
          name: "scan",
          params: [{ name: "radius", type: "number" }],
          returns: "Entity[]",
          comment: "Scan for entities within radius",
        },
        {
          name: "attack",
          params: [{ name: "targetId", type: "string" }],
          returns: "ActionResult",
          comment: "Attack target entity",
        },
        {
          name: "move",
          params: [
            { name: "x", type: "number" },
            { name: "y", type: "number" },
          ],
          returns: "ActionResult",
          comment: "Move to position",
        },
        {
          name: "useSkill",
          params: [
            { name: "skillName", type: "string" },
            { name: "targetId", type: "string?" },
          ],
          returns: "ActionResult",
          comment: "Use character skill",
        },
        {
          name: "getAvailableSkills",
          params: [],
          returns: "string[]",
          comment: "Get available skills",
        },
        {
          name: "distance",
          params: [
            { name: "from", type: "Position" },
            { name: "to", type: "Position" },
          ],
          returns: "number",
          comment: "Calculate distance between positions",
        },
      ],
    },
  ];

  let output = "-- Auto-generated Lua type definitions\n";
  output += "-- Generated from TypeScript SDK\n";
  output += "-- Compatible with lua-language-server (LuaLS)\n\n";

  for (const type of types) {
    output += `---@class ${type.name}\n`;

    // Fields
    for (const field of type.fields) {
      if (field.comment) {
        output += `--- ${field.comment}\n`;
      }
      output += `---@field ${field.name} ${field.type}\n`;
    }

    // Functions
    if (type.functions) {
      for (const func of type.functions) {
        if (func.comment) {
          output += `--- ${func.comment}\n`;
        }
        for (const param of func.params) {
          output += `---@param ${param.name} ${param.type}\n`;
        }
        output += `---@return ${func.returns}\n`;
        output += `---@diagnostic disable-next-line: unused-local\n`;
        const params = func.params.map((p) => p.name).join(", ");
        output += `function ${type.name}:${func.name}(${params}) end\n`;
      }
    }

    output += "\n";
  }

  // Add global sdk annotation
  output += "---@type sdk\n";
  output += "sdk = {}\n\n";

  // Add helper comment
  output += "-- Entry point function signature\n";
  output += "---@type fun(): nil\n";
  output += "function onTurn() end\n";

  return output;
}

/**
 * Generate simple Lua SDK stub
 */
function generateLuaSDK(): string {
  let output = "-- Battle SDK stub for Lua\n";
  output += "-- This file is loaded in the Lua VM before player code\n\n";

  output += "local sdk = {\n";
  output += "  memory = {},\n";
  output += "  context = nil, -- Injected by runtime\n";
  output += "}\n\n";

  output += "-- These functions are replaced by runtime bindings\n";
  output += "function sdk.scan(radius) end\n";
  output += "function sdk.attack(targetId) end\n";
  output += "function sdk.move(x, y) end\n";
  output += "function sdk.useSkill(skillName, targetId) end\n";
  output += "function sdk.getAvailableSkills() end\n";
  output += "function sdk.distance(from, to) end\n\n";

  output += "return sdk\n";

  return output;
}

/**
 * Main execution
 */
function main() {
  const distDir = path.join(__dirname, "..", "dist", "lua");

  // Ensure directory exists
  fs.mkdirSync(distDir, { recursive: true });

  // Generate files
  const typesContent = generateLuaTypes();
  const sdkContent = generateLuaSDK();

  // Write files
  fs.writeFileSync(path.join(distDir, "sdk-types.lua"), typesContent);
  fs.writeFileSync(path.join(distDir, "sdk.lua"), sdkContent);

  console.log("✅ Generated Lua bindings:");
  console.log("  - dist/lua/sdk-types.lua (EmmyLua annotations)");
  console.log("  - dist/lua/sdk.lua (SDK stub)");
}

main();
