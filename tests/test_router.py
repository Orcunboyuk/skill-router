import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from skill_router.cli import main as cli_main
from skill_router.mcp_server import handle_mcp_request
from skill_router.router import discover_skills, search_skills


def _write_skill(base: Path, rel: str, name: str, desc: str, tags: str = "") -> Path:
    d = base / rel
    d.mkdir(parents=True, exist_ok=True)
    tag_line = f"tags: [{tags}]\n" if tags else ""
    (d / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: >-\n  {desc}\n{tag_line}---\n\n# {name}\n\nBody instructions.\n",
        encoding="utf-8",
    )
    return d


class SkillRouterTests(unittest.TestCase):
    def test_discover_and_rank_skills(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "skills"
            _write_skill(
                root,
                "embedded/esp32-freertos",
                "esp32-freertos",
                "Real-time FreeRTOS task scheduling and ISR guidelines for ESP32.",
                tags="esp32, rtos",
            )
            _write_skill(
                root,
                "security/semgrep-taint",
                "semgrep-taint",
                "Static taint analysis rules using Semgrep for web APIs.",
                tags="security, semgrep",
            )

            entries = discover_skills(roots=[root])
            self.assertEqual(len(entries), 2)

            hits = search_skills(entries, ["esp32", "rtos"])
            self.assertEqual(hits[0][1].name, "esp32-freertos")

            # Alias expansion (guvenlik -> security)
            sec_hits = search_skills(entries, ["guvenlik"])
            self.assertEqual(sec_hits[0][1].name, "semgrep-taint")

    def test_disabled_plugins_scan(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plugins = Path(tmp) / "plugins"
            p = plugins / "demo-pack"
            (p / "skills" / "demo-skill").mkdir(parents=True)
            (p / "plugin.json").write_text(json.dumps({"disabled": True}), encoding="utf-8")
            (p / "skills" / "demo-skill" / "SKILL.md").write_text(
                "---\nname: demo-skill\ndescription: Demo disabled plugin skill.\n---\n",
                encoding="utf-8",
            )

            entries = discover_skills(roots=[], plugins_dir=plugins)
            self.assertEqual(len(entries), 1)
            self.assertIn("disabled", entries[0].category)

    def test_cli_index_and_find(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "skills"
            _write_skill(root, "web/react-perf", "react-perf", "React bundle and render optimization.")
            catalog = Path(tmp) / "catalog.json"

            rc = cli_main(["index", "--root", str(root), "--out", str(catalog)])
            self.assertEqual(rc, 0)
            self.assertTrue(catalog.is_file())

            rc_find = cli_main(["find", "--catalog", str(catalog), "react"])
            self.assertEqual(rc_find, 0)

    def test_mcp_initialize_list_and_call(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "skills"
            _write_skill(root, "db/postgres-tuning", "postgres-tuning", "PostgreSQL indexing and EXPLAIN tips.")

            init_resp = handle_mcp_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
            self.assertEqual(init_resp["result"]["serverInfo"]["name"], "skill-router")

            list_resp = handle_mcp_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
            names = [t["name"] for t in list_resp["result"]["tools"]]
            self.assertEqual(names, ["search_skills", "read_skill", "list_categories"])

            call_resp = handle_mcp_request(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "search_skills", "arguments": {"query": "postgres"}},
                },
                roots=[root],
            )
            payload = json.loads(call_resp["result"]["content"][0]["text"])
            self.assertEqual(payload[0]["name"], "postgres-tuning")

            read_resp = handle_mcp_request(
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {"name": "read_skill", "arguments": {"name": "postgres-tuning"}},
                },
                roots=[root],
            )
            self.assertIn("Body instructions.", read_resp["result"]["content"][0]["text"])


if __name__ == "__main__":
    unittest.main()
