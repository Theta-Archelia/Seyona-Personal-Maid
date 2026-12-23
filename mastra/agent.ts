/**
 * Optional Mastra TypeScript blueprint for Seyona.
 * Not required for web/ChatGPT portable activation (see ../llms-full.txt).
 *
 * Packages when running locally:
 *   npm install @mastra/core @mastra/memory @mastra/libsql
 */
import { Agent } from "@mastra/core/agent";
import { seyonaInstructions } from "./instructions";
import { seyonaMemory } from "./memory";

export const seyonaAgent = new Agent({
  id: "seyona-personal-maid",
  name: "Seyona",
  instructions: seyonaInstructions,
  model: "openai/gpt-4o", // swap to your preferred provider/model
  memory: seyonaMemory,
});
