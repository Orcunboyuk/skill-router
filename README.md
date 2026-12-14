# skill-router

**Zero-dependency lazy-loading skill router (CLI + MCP server) for AI coding agents.**

[🇬🇧 English](README.md) · [🇹🇷 Türkçe](README.tr.md)

[![CI](https://github.com/Orcunboyuk/skill-router/actions/workflows/ci.yml/badge.svg)](https://github.com/Orcunboyuk/skill-router/actions/workflows/ci.yml)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## The Problem

AI coding agents (Claude Code, Cursor, Codex, Antigravity, Gemini CLI) support `SKILL.md` instruction packs. Once your library grows past 20–200 skills, preloading all of them wastes **thousands of context tokens** on every turn and degrades model focus.

## The Solution

`skill-router` keeps your skill library **out of the initial prompt** and discovers, ranks, and lazy-loads only the 1–2 `SKILL.md` files relevant to the current task — with **zero third-party dependencies**.

- **Auto-discovery:** Recursively indexes `SKILL.md` YAML frontmatter (`name`, `description`, `tags`) and folder categories.
- **Built-in MCP stdio server (`skill-router mcp`):** Exposes `search_skills`, `read_skill`, and `list_categories` over JSON-RPC 2.0 using only the Python standard library.
- **Multi-root & plugin aware:** Scans `.claude/skills`, `.cursor/skills`, `.codex/skills`, `.agents/skills`, `SKILL_ROUTER_DIRS`, optional `catalog.json`, and disabled `plugin.json` packs.
- **Extensible aliases:** Built-in domain & bilingual (`EN`/`TR`) aliases + `--aliases custom.json`.

### Context & Token Impact

| Setup | Loaded on Every Turn | Typical Context Cost |
| :--- | :--- | :--- |
| Preloading 150+ `SKILL.md` files | All skill bodies in system prompt | ~80,000 – 120,000 tokens |
| **`skill-router` (CLI / MCP)** | 3 tool schemas + top 1–2 matched skills on demand | **~450 – 1,500 tokens (~98% reduction)** |

---

## Quick Start

### Install

```bash
pip install git+https://github.com/Orcunboyuk/skill-router.git
```

Or with `pipx`:

```bash
pipx install git+https://github.com/Orcunboyuk/skill-router.git
```

Or run locally in editable mode:

```bash
git clone https://github.com/Orcunboyuk/skill-router.git
cd skill-router
pip install -e .
```

### CLI Usage

```bash
# Search across auto-discovered skill directories
skill-router find esp32 freertos

# Search a specific directory and return JSON
skill-router find --root ~/my-skills --top 5 --json semgrep taint

# Lazy-load the full SKILL.md for the best match
skill-router read --root ~/my-skills esp32-freertos

# List categories and skill counts
skill-router list --root ~/my-skills

# Prebuild a static catalog.json for instant lookups on huge libraries
skill-router index --root ~/my-skills --out catalog.json
```

---

## MCP Server Integration (Claude Code / Cursor / Antigravity)

Add `skill-router` as a local stdio MCP server in your agent's MCP config:

```json
{
  "mcpServers": {
    "skill-router": {
      "command": "skill-router",
      "args": ["mcp", "--root", "/path/to/your/skills"]
    }
  }
}
```

Available MCP tools:
1. `search_skills(query, limit=5)` — Ranked matches with path and short description.
2. `read_skill(name)` — Returns the full `SKILL.md` body only when needed.
3. `list_categories()` — Overview of indexed categories and counts.

---

## Environment Variables

- `SKILL_ROUTER_DIRS`: Path-separated (`:` on Linux/macOS, `;` on Windows) list of additional skill root directories.

---

## Security & Privacy

- Reads only local `SKILL.md`, optional `catalog.json`, and optional `plugin.json` metadata.
- Zero network calls, zero telemetry, zero external dependencies. See [SECURITY.md](SECURITY.md).

## FAQ

**How do I prevent dozens of `SKILL.md` files from filling my AI agent's context window?**  
Point `skill-router` to your skills directory (`skill-router mcp --root /path/to/skills`) and let the agent call `search_skills` first, then `read_skill` only for the matching skill.

**Does `skill-router` require `pip` dependencies or an external vector database?**  
No. It runs on Python 3.9+ standard library only and uses fast local metadata/alias scoring.

## License

[MIT](LICENSE)
