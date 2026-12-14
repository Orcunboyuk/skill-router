"""Minimal zero-dependency MCP (Model Context Protocol) stdio server for skill-router."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from .router import discover_skills, load_aliases, search_skills

PROTOCOL_VERSION = "2024-11-05"


def _tool_schemas() -> List[Dict[str, Any]]:
    return [
        {
            "name": "search_skills",
            "description": (
                "Search indexed SKILL.md files by keywords or domain terms without loading full skill bodies "
                "into context. Returns ranked matches with file paths and short descriptions."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Space-separated keywords (e.g. 'esp32 freertos')"},
                    "limit": {"type": "integer", "description": "Max results to return (default 5)", "default": 5},
                },
                "required": ["query"],
            },
        },
        {
            "name": "read_skill",
            "description": "Lazy-load the full SKILL.md content of a specific skill by name.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Exact or partial skill name"},
                },
                "required": ["name"],
            },
        },
        {
            "name": "list_categories",
            "description": "List all discovered skill categories and counts.",
            "inputSchema": {"type": "object", "properties": {}},
        },
    ]


def handle_mcp_request(
    req: Dict[str, Any],
    roots: Optional[Sequence[Path]] = None,
    catalog_path: Optional[Path] = None,
    plugins_dir: Optional[Path] = None,
    aliases_path: Optional[Path] = None,
) -> Optional[Dict[str, Any]]:
    """Process a single JSON-RPC 2.0 MCP message and return a response dict (or None for notifications)."""
    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params") or {}

    if method == "notifications/initialized" or req_id is None:
        return None

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "skill-router", "version": "0.1.0"},
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": _tool_schemas()}}

    if method == "tools/call":
        tool_name = params.get("name")
        args = params.get("arguments") or {}
        entries = discover_skills(roots=roots, catalog_path=catalog_path, plugins_dir=plugins_dir)
        aliases = load_aliases(aliases_path)

        if tool_name == "search_skills":
            query = str(args.get("query", "")).strip()
            limit = int(args.get("limit", 5) or 5)
            hits = search_skills(entries, [query], aliases=aliases, limit=limit)
            payload = [
                {
                    "score": sc,
                    "name": item.name,
                    "category": item.category,
                    "skill_file": item.skill_file,
                    "description": item.description[:200],
                }
                for sc, item in hits
            ]
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=2)}]},
            }

        if tool_name == "read_skill":
            target = str(args.get("name", "")).strip().lower()
            exact = [e for e in entries if e.name.lower() == target]
            if not exact:
                hits = search_skills(entries, [target], aliases=aliases, limit=1)
                exact = [hits[0][1]] if hits else []
            if not exact:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "isError": True,
                        "content": [{"type": "text", "text": f"Skill not found: {target}"}],
                    },
                }
            chosen = exact[0]
            content = Path(chosen.skill_file).read_text(encoding="utf-8", errors="ignore")
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": content}]},
            }

        if tool_name == "list_categories":
            counts: Dict[str, int] = {}
            for e in entries:
                counts[e.category] = counts.get(e.category, 0) + 1
            summary = {"total": len(entries), "categories": dict(sorted(counts.items()))}
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": json.dumps(summary, ensure_ascii=False, indent=2)}]},
            }

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Unknown tool: {tool_name}"},
        }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def serve_stdio(
    roots: Optional[Sequence[Path]] = None,
    catalog_path: Optional[Path] = None,
    plugins_dir: Optional[Path] = None,
    aliases_path: Optional[Path] = None,
) -> int:
    """Run blocking line-delimited JSON-RPC stdio loop."""
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    for line in sys.stdin:
        raw = line.strip()
        if not raw:
            continue
        try:
            req = json.loads(raw)
        except json.JSONDecodeError:
            continue
        resp = handle_mcp_request(
            req,
            roots=roots,
            catalog_path=catalog_path,
            plugins_dir=plugins_dir,
            aliases_path=aliases_path,
        )
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0
