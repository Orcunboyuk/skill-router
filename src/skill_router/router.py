"""Core indexing and search engine for SKILL.md libraries."""

from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

DEFAULT_ALIASES: Dict[str, List[str]] = {
    "pinout": ["pin", "pinout", "gpio", "board"],
    "pcb": ["kicad", "pcb", "circuit", "hardware", "routing"],
    "circuit": ["kicad", "pcb", "circuit", "hardware"],
    "security": ["security", "audit", "semgrep", "taint", "vuln"],
    "auth": ["auth", "jwt", "oauth", "security", "audit"],
    "jwt": ["auth", "jwt", "security", "token"],
    "db": ["postgres", "supabase", "sql", "database", "mysql"],
    "database": ["postgres", "supabase", "sql", "database", "mysql"],
    "sql": ["postgres", "supabase", "sql", "database", "mysql"],
    "ui": ["design", "react", "web", "ui", "frontend"],
    "ux": ["design", "react", "web", "ui", "frontend"],
    "frontend": ["react", "nextjs", "web", "ui", "css"],
    "embedded": ["embedded", "kicad", "stm32", "esp32", "hardware", "rtos"],
    "hardware": ["embedded", "kicad", "stm32", "esp32", "hardware"],
    "testing": ["test", "pytest", "unittest", "tdd", "fuzzing"],
    "ci": ["github", "actions", "workflow", "ci", "devops"],
    "seo": ["seo", "geo", "search", "meta", "sitemap"],
    "bundle": ["vite", "webpack", "optimize", "build"],
    # Common Turkish technical aliases
    "guvenlik": ["security", "audit", "semgrep", "taint", "vuln"],
    "güvenlik": ["security", "audit", "semgrep", "taint", "vuln"],
    "devre": ["kicad", "pcb", "circuit", "hardware"],
    "donanim": ["embedded", "kicad", "stm32", "esp32", "hardware"],
    "donanım": ["embedded", "kicad", "stm32", "esp32", "hardware"],
    "veritabani": ["postgres", "supabase", "sql", "database", "mysql"],
    "veritabanı": ["postgres", "supabase", "sql", "database", "mysql"],
    "belge": ["docx", "pdf", "markdown"],
}

DEFAULT_SEARCH_CANDIDATES = [
    ".agents/skills",
    ".claude/skills",
    ".cursor/skills",
    ".codex/skills",
    "skills",
    "skills-library",
]


@dataclass
class SkillEntry:
    name: str
    category: str
    path: str
    description: str = ""
    tags: Tuple[str, ...] = ()

    @property
    def skill_file(self) -> str:
        p = Path(self.path)
        return str(p if p.name == "SKILL.md" else p / "SKILL.md")

    def to_dict(self) -> dict:
        d = asdict(self)
        d["skill_file"] = self.skill_file
        return d


def parse_skill_frontmatter(skill_md: Path) -> Tuple[Optional[str], str, Tuple[str, ...]]:
    """Extract name, description, and optional tags from SKILL.md YAML frontmatter."""
    try:
        raw = skill_md.read_text(encoding="utf-8", errors="ignore")[:4000]
    except OSError:
        return None, "", ()

    fm_match = re.match(r"^---\s*\n(.*?)\n---", raw, re.S)
    if not fm_match:
        return None, "", ()

    fm = fm_match.group(1)

    name: Optional[str] = None
    name_match = re.search(r"^name:\s*[\"']?([^\n\"']+)[\"']?\s*$", fm, re.M)
    if name_match:
        name = name_match.group(1).strip()

    desc = ""
    desc_match = re.search(
        r"^description:\s*(?:[>|][-+]?\s*\n)?(.*?)(?=\n[a-zA-Z0-9_-]+:\s|\Z)",
        fm,
        re.M | re.S,
    )
    if desc_match:
        lines = [ln.strip().strip("\"'") for ln in desc_match.group(1).splitlines()]
        desc = " ".join(ln for ln in lines if ln and ln not in {">-", ">", "|-", "|"})

    tags: Tuple[str, ...] = ()
    tags_match = re.search(r"^tags:\s*\[([^\]]+)\]", fm, re.M)
    if tags_match:
        tags = tuple(t.strip().strip("\"'").lower() for t in tags_match.group(1).split(",") if t.strip())

    return name, desc, tags


def scan_skills_dir(root_dir: Path, category_prefix: str = "") -> List[SkillEntry]:
    """Recursively discover all SKILL.md files under root_dir."""
    entries: List[SkillEntry] = []
    if not root_dir.is_dir():
        return entries

    for current, dirnames, filenames in os.walk(root_dir):
        dirnames[:] = sorted(
            d for d in dirnames if not d.startswith(".") and d not in {"node_modules", "__pycache__", ".git"}
        )
        if "SKILL.md" not in filenames:
            continue

        skill_dir = Path(current)
        skill_md = skill_dir / "SKILL.md"
        fm_name, desc, tags = parse_skill_frontmatter(skill_md)
        name = fm_name or skill_dir.name

        try:
            rel_parts = skill_dir.relative_to(root_dir).parts
        except ValueError:
            rel_parts = ()

        if len(rel_parts) > 1:
            cat = "/".join(rel_parts[:-1])
        else:
            cat = root_dir.name

        if category_prefix:
            cat = f"{category_prefix}:{cat}"

        entries.append(
            SkillEntry(
                name=name,
                category=cat,
                path=str(skill_dir),
                description=desc,
                tags=tags,
            )
        )
    return entries


def scan_disabled_plugins(plugins_dir: Path) -> List[SkillEntry]:
    """Scan plugin directories containing plugin.json (with disabled=true) and skills/*/SKILL.md."""
    items: List[SkillEntry] = []
    if not plugins_dir.is_dir():
        return items

    for pdir in sorted(plugins_dir.iterdir()):
        if not pdir.is_dir():
            continue
        pj = pdir / "plugin.json"
        if not pj.is_file():
            continue
        try:
            meta = json.loads(pj.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not meta.get("disabled"):
            continue

        sdir = pdir / "skills"
        if not sdir.is_dir():
            continue

        for sk_dir in sorted(sdir.iterdir()):
            md = sk_dir / "SKILL.md"
            if not md.is_file():
                continue
            fm_name, desc, tags = parse_skill_frontmatter(md)
            items.append(
                SkillEntry(
                    name=fm_name or sk_dir.name,
                    category=f"plugin:{pdir.name} (disabled)",
                    path=str(sk_dir),
                    description=desc,
                    tags=tags,
                )
            )
    return items


def load_catalog_file(catalog_path: Path) -> List[SkillEntry]:
    """Load prebuilt JSON catalog of skill entries."""
    if not catalog_path.is_file():
        return []
    raw = json.loads(catalog_path.read_text(encoding="utf-8"))
    out: List[SkillEntry] = []
    for item in raw:
        out.append(
            SkillEntry(
                name=item["name"],
                category=item.get("category", "catalog"),
                path=item["path"],
                description=item.get("description", ""),
                tags=tuple(item.get("tags", ())),
            )
        )
    return out


def default_skill_roots(cwd: Optional[Path] = None) -> List[Path]:
    """Resolve skill roots from SKILL_ROUTER_DIRS env var or common workspace/home conventions."""
    env_dirs = os.environ.get("SKILL_ROUTER_DIRS", "").strip()
    roots: List[Path] = []
    if env_dirs:
        for chunk in env_dirs.split(os.pathsep):
            p = Path(chunk).expanduser()
            if p.is_dir():
                roots.append(p)

    base = cwd or Path.cwd()
    home = Path.home()
    candidates = [base / rel for rel in DEFAULT_SEARCH_CANDIDATES] + [
        home / ".claude" / "skills",
        home / ".cursor" / "skills",
        home / ".codex" / "skills",
        home / ".agents" / "skills",
    ]
    seen = {r.resolve() for r in roots}
    for cand in candidates:
        if cand.is_dir():
            resolved = cand.resolve()
            if resolved not in seen:
                seen.add(resolved)
                roots.append(cand)
    return roots


def discover_skills(
    roots: Optional[Sequence[Path]] = None,
    catalog_path: Optional[Path] = None,
    plugins_dir: Optional[Path] = None,
) -> List[SkillEntry]:
    """Collect skills from explicit roots, optional catalog.json, and optional plugins dir."""
    entries: List[SkillEntry] = []
    seen_paths = set()

    if catalog_path:
        for entry in load_catalog_file(catalog_path):
            key = os.path.normcase(os.path.abspath(entry.skill_file))
            if key not in seen_paths:
                seen_paths.add(key)
                entries.append(entry)

    target_roots = list(roots) if roots else default_skill_roots()
    for root in target_roots:
        for entry in scan_skills_dir(root):
            key = os.path.normcase(os.path.abspath(entry.skill_file))
            if key not in seen_paths:
                seen_paths.add(key)
                entries.append(entry)

    if plugins_dir:
        for entry in scan_disabled_plugins(plugins_dir):
            key = os.path.normcase(os.path.abspath(entry.skill_file))
            if key not in seen_paths:
                seen_paths.add(key)
                entries.append(entry)

    return entries


def load_aliases(aliases_path: Optional[Path] = None) -> Dict[str, List[str]]:
    merged = {k: list(v) for k, v in DEFAULT_ALIASES.items()}
    if aliases_path and aliases_path.is_file():
        custom = json.loads(aliases_path.read_text(encoding="utf-8"))
        for k, vals in custom.items():
            merged[k.lower().strip()] = [str(v).lower().strip() for v in vals]
    return merged


def expand_terms(
    raw_terms: Iterable[str],
    aliases: Optional[Dict[str, List[str]]] = None,
) -> List[Tuple[str, float]]:
    alias_map = aliases if aliases is not None else DEFAULT_ALIASES
    out: List[Tuple[str, float]] = []
    seen: Dict[str, float] = {}
    for raw in raw_terms:
        for token in re.split(r"[\s,]+", raw.strip()):
            tl = token.lower()
            if not tl:
                continue
            seen[tl] = max(seen.get(tl, 0.0), 1.0)
            for alt in alias_map.get(tl, []):
                if alt and alt != tl:
                    seen[alt] = max(seen.get(alt, 0.0), 0.5)
    for term, weight in seen.items():
        out.append((term, weight))
    return out


def search_skills(
    entries: Sequence[SkillEntry],
    raw_terms: Sequence[str],
    aliases: Optional[Dict[str, List[str]]] = None,
    limit: int = 10,
) -> List[Tuple[int, SkillEntry]]:
    """Score and rank skill entries against query terms."""
    terms = expand_terms(raw_terms, aliases=aliases)
    if not terms:
        return []

    scored: List[Tuple[float, SkillEntry]] = []
    for item in entries:
        hay_name = item.name.lower()
        hay_cat = item.category.lower()
        hay_desc = item.description.lower()
        hay_tags = " ".join(item.tags).lower()

        score = 0.0
        matched_distinct = set()

        for term, weight in terms:
            hit = False
            if term == hay_name:
                score += 20.0 * weight
                hit = True
            elif term in hay_name:
                score += 10.0 * weight
                hit = True

            if term in hay_tags:
                score += 6.0 * weight
                hit = True

            if term in hay_cat:
                score += 4.0 * weight
                hit = True

            if term in hay_desc:
                score += 3.0 * weight
                hit = True

            if hit:
                matched_distinct.add(term)

        if score > 0:
            score += (len(matched_distinct) - 1) * 4.0
            scored.append((score, item))

    scored.sort(key=lambda x: (-x[0], x[1].name.lower()))
    return [(int(sc), item) for sc, item in scored[:limit]]
