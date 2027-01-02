/**
 * Optional Mastra v1 Working Memory configuration for Seyona (persona v2.4.0).
 *
 * Three-layer separation:
 * 1. Permanent Identity  -> read-only in ./instructions.ts (generated from data/*.json).
 *                           NEVER store or overwrite persona identity inside working memory.
 * 2. User Facts & Prefs  -> explicitly confirmed user data stored below. Newer explicit
 *                           corrections supersede older user facts (user data only).
 * 3. Active Session      -> current conversation window (lastMessages) + active task state.
 *
 * Mastra v1 note: LibSQLStore requires an explicit unique `id`.
 * Status: Reference blueprint only — database creation, read/write, resource isolation,
 * and restart persistence are UNVERIFIED until deployed and tested in a Node runtime
 * (see ./README.md).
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

const dbUrl = process.env.SEYONA_DB_URL || "file:./seyona-memory.db";
const dbAuthToken = process.env.SEYONA_DB_AUTH_TOKEN || undefined;

export const seyonaStorage = new LibSQLStore({
  id: "seyona-memory-storage",
  url: dbUrl,
  ...(dbAuthToken ? { authToken: dbAuthToken } : {}),
});

export const seyonaMemory = new Memory({
  storage: seyonaStorage,
  options: {
    lastMessages: 12,
    workingMemory: {
      enabled: true,
      scope: "resource",
      template: SEYONA_WORKING_MEMORY_TEMPLATE,
    },
  },
});
