/**
 * Optional Mastra Working Memory configuration for Seyona (persona v2.1.0).
 *
 * Three-layer separation:
 * 1. Permanent Identity  -> read-only in ./instructions.ts (generated from data/persona.json).
 *                           NEVER store or overwrite persona identity inside working memory.
 * 2. User Facts & Prefs  -> explicitly confirmed user data stored below. Newer explicit
 *                           corrections supersede older user facts (user data only).
 * 3. Active Session      -> current conversation window (lastMessages) + active task state.
 *
 * Real persistence exists ONLY inside a backed runtime like this (LibSQLStore),
 * NOT inside static Markdown/HTML documents.
 */
import { Memory } from "@mastra/memory";
import { LibSQLStore } from "@mastra/libsql";

export const SEYONA_WORKING_MEMORY_TEMPLATE = `# User Facts & Preferences (explicitly confirmed only; never overwrite Seyona identity)
- Preferred Language / Tone Exceptions:
- Confirmed Personal Facts:
- Ongoing User Preferences:

# Active Session Context (temporary working state)
- Active Topic / Goal:
- Open Decisions / Tasks:
- Unverified Claims (do not state as fact):
`;

export const seyonaMemory = new Memory({
  storage: new LibSQLStore({
    url: "file:./seyona-memory.db",
  }),
  options: {
    lastMessages: 12,
    workingMemory: {
      enabled: true,
      scope: "resource",
      template: SEYONA_WORKING_MEMORY_TEMPLATE,
    },
  },
});
