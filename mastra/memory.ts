/**
 * Optional Mastra Working Memory configuration for Seyona (v2.0.0).
 * Real persistent storage exists ONLY in a backed runtime like this
 * (LibSQLStore), NOT inside static web Markdown/HTML documents.
 */
import { Memory } from "@mastra/memory";
import { LibSQLStore } from "@mastra/libsql";

export const SEYONA_WORKING_MEMORY_TEMPLATE = `# Active Session State (explicit, stored in LibSQL)
- Active Topic:
- Confirmed User Facts:
- Open Decisions / Tasks:
- Unverified Items:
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
