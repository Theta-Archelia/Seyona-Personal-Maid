# Seyona — Mastra v1 Runtime Blueprint (Optional)

> **Status: UNVERIFIED reference blueprint.** Static repository CI validates Python build/schema/checksum integrity only; it does **not** install npm packages, typecheck TypeScript, create a SQLite/LibSQL database, or run live persistence tests.

## What Changed in v2.3.x
- Fixed `LibSQLStore` initialization for **Mastra v1**, which requires an explicit unique `id` (`"seyona-memory-storage"`).
- Added optional environment variables (`SEYONA_DB_URL`, `SEYONA_DB_AUTH_TOKEN`, `SEYONA_MODEL`) with empty-string-safe fallbacks (`||`) and conditional `authToken` spread for strict TypeScript configs.
- Added `package.json` and `tsconfig.json` so you can typecheck cleanly when Node.js is available.
- Wrapped `instructions.ts` in `<instruction_hierarchy>` XML sections to clarify priority over conversation history.
- Current companion version: persona `v2.4.0`, schema `v2.4`.

## Verification Checklist (Before Claiming Persistent Memory Works)
Run inside `mastra/` on a machine with Node.js:
1. `npm install`
2. `npm run typecheck` (confirm zero TypeScript errors against installed `@mastra/*` v1 versions; update API usage if upstream minor releases differ).
3. Verify database creation (`seyona-memory.db` or remote Turso/LibSQL URL).
4. Write a confirmed user preference in thread A with `resource: "user-1"`.
5. Start thread B with `resource: "user-1"` and verify the preference is readable.
6. Start thread C with `resource: "user-2"` and verify user-1's preference does **not** leak.
7. Restart the Node process and verify user-1's preference survives restart.
8. Verify chat input cannot overwrite read-only Permanent Identity in `instructions.ts`.
