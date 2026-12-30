/**
 * Optional Mastra v1 runtime blueprint for Seyona.
 * Not required for static web/ChatGPT portable activation (see ../llms-full.txt).
 *
 * Packages when running locally (see ./package.json and ./README.md):
 *   npm install
 *   SEYONA_MODEL="openai/gpt-4o"
 */
import { Agent } from "@mastra/core/agent";
import {
  SEYONA_PERSONA_VERSION,
  seyonaInstructions,
} from "./instructions";
import { seyonaMemory } from "./memory";

export const seyonaAgent = new Agent({
  id: `seyona-personal-maid-v${SEYONA_PERSONA_VERSION}`,
  name: "Seyona",
  instructions: seyonaInstructions,
  model: process.env.SEYONA_MODEL || "openai/gpt-4o",
  memory: seyonaMemory,
});
