"""Command-line interface for skill-router."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from .mcp_server import serve_stdio
from .router import discover_skills, load_aliases, search_skills

SUBCOMMANDS = {"find", "read", "list", "index", "mcp"}


def _build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--root",
        action="append",
        dest="roots",
        default=[],
        help="Skill root directory to scan (can be passed multiple times)",
    )
    common.add_argument("--catalog", type=Path, help="Optional prebuilt catalog.json path")
    common.add_argument("--plugins-dir", type=Path, help="Optional plugins directory to scan disabled plugins")
    common.add_argument("--aliases", type=Path, help="Optional JSON file with custom keyword aliases")

    parser = argparse.ArgumentParser(
        prog="skill-router",
        description="Lazy-load SKILL.md files on demand to keep AI coding agent context lean.",
    )
    sub = parser.add_subparsers(dest="command")

    p_find = sub.add_parser("find", parents=[common], help="Search skills by keywords")
    p_find.add_argument("terms", nargs="*", help="Search keywords")
    p_find.add_argument("--top", type=int, default=10, help="Max results to display (default: 10)")
    p_find.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")

    p_read = sub.add_parser("read", parents=[common], help="Print full SKILL.md content by skill name")
    p_read.add_argument("name", help="Exact or partial skill name")

    p_list = sub.add_parser("list", parents=[common], help="List discovered categories and total skill count")
    p_list.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")

    p_index = sub.add_parser("index", parents=[common], help="Generate a static catalog.json index")
    p_index.add_argument("--out", type=Path, default=Path("catalog.json"), help="Output catalog path")

    sub.add_parser("mcp", parents=[common], help="Start MCP JSON-RPC stdio server")
    return parser


def _normalize_argv(argv: Sequence[str]) -> List[str]:
    args = list(argv)
    if not args:
        return ["list"]
    if args[0] not in SUBCOMMANDS and args[0] not in {"-h", "--help"}:
        return ["find", *args]
    return args


def main(argv: Optional[Sequence[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = _build_parser()
    parsed = parser.parse_args(_normalize_argv(sys.argv[1:] if argv is None else argv))

    roots = [Path(r).expanduser() for r in getattr(parsed, "roots", [])] or None
    catalog_path = getattr(parsed, "catalog", None)
    plugins_dir = getattr(parsed, "plugins_dir", None)
    aliases_path = getattr(parsed, "aliases", None)

    if parsed.command == "mcp":
        return serve_stdio(
            roots=roots,
            catalog_path=catalog_path,
            plugins_dir=plugins_dir,
            aliases_path=aliases_path,
        )

    entries = discover_skills(roots=roots, catalog_path=catalog_path, plugins_dir=plugins_dir)
    aliases = load_aliases(aliases_path)

    if parsed.command == "list":
        counts: Dict[str, int] = {}
        for entry in entries:
            counts[entry.category] = counts.get(entry.category, 0) + 1
        if parsed.as_json:
            print(json.dumps({"total": len(entries), "categories": dict(sorted(counts.items()))}, ensure_ascii=False, indent=2))
        else:
            print(f"Total searchable skills: {len(entries)}")
            for cat, count in sorted(counts.items()):
                print(f"  - {cat}: {count}")
        return 0

    if parsed.command == "index":
        payload = [
            {
                "name": e.name,
                "category": e.category,
                "path": e.path,
                "description": e.description,
                "tags": list(e.tags),
            }
            for e in entries
        ]
        parsed.out.parent.mkdir(parents=True, exist_ok=True)
        parsed.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Indexed {len(entries)} skills -> {parsed.out}")
        return 0

    if parsed.command == "read":
        target = parsed.name.strip().lower()
        exact = [e for e in entries if e.name.lower() == target]
        if not exact:
            hits = search_skills(entries, [target], aliases=aliases, limit=1)
            exact = [hits[0][1]] if hits else []
        if not exact:
            print(f"Skill not found: {parsed.name}", file=sys.stderr)
            return 1
        print(Path(exact[0].skill_file).read_text(encoding="utf-8", errors="ignore"))
        return 0

    # parsed.command == "find"
    if not parsed.terms:
        print(f"Total searchable skills: {len(entries)}")
        return 0

    hits = search_skills(entries, parsed.terms, aliases=aliases, limit=parsed.top)
    if parsed.as_json:
        payload = [{"score": sc, **item.to_dict()} for sc, item in hits]
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    if not hits:
        print("No matching skills found.")
        return 0

    try:
        for sc, item in hits:
            print(f"[{sc:02d}] {item.name} ({item.category})")
            print(f"     Path: {item.skill_file}")
            if item.description:
                print(f"     Desc: {item.description[:140]}")
    except BrokenPipeError:
        pass
    return 0
