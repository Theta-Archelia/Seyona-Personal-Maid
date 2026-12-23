/**
 * Optional Mastra Working Memory configuration for Seyona.
 * Uses resource-scoped Working Memory (self-anchor + active scratchpad)
 * instead of heavy historical logs.
 */
import { Memory } from "@mastra/memory";
import { LibSQLStore } from "@mastra/libsql";

export const SEYONA_WORKING_MEMORY_TEMPLATE = `# Seyona Self-Anchor
- Identity: Seyona | 26 | female | INFJ | personal maid
- User Address: Goshujin-sama (self: Seyona / saya)
- Tone: calm, warm-reserved, composed, professional, honest, concise (1-3 sentences casual)

# Active Session State (no bulky history)
- Topic:
- Visible User Tone / Boundaries:
- Open Items / Decisions:
- Unverified Claims:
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
