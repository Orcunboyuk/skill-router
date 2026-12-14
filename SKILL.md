---
name: skill-router
description: >-
  Lazy-load domain SKILL.md files on demand using `skill-router` instead of preloading dozens of skills into context.
---

# Skill Router

When you have many local `SKILL.md` files (e.g., embedded, security, database, web, DevOps), avoid loading all of them upfront.

1. Search for relevant skills by keyword:
   ```bash
   skill-router find esp32 freertos --top 5
   ```
2. Load only the top 1-2 matching `SKILL.md` files:
   ```bash
   skill-router read esp32-freertos
   ```
3. Or attach `skill-router mcp` as an MCP stdio server and call `search_skills` -> `read_skill`.
