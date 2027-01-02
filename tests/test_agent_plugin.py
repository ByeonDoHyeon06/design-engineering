"""Check the shipped plugin without importing CLI or Knowledge from the checkout."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from design_engineering import __version__
from tools.build_plugin import build


class AgentPluginTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        build(self.base)
        self.archive = self.base / "design-engineering.zip"

    def test_portable_manifest_and_codex_marketplace(self):
        with ZipFile(self.archive) as plugin, ZipFile(self.base / "design-engineering-codex.zip") as codex:
            manifest = json.loads(plugin.read("plugin.json"))
            self.assertEqual(manifest["$schema"], "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json")
            self.assertEqual(manifest["name"], "design-engineering")
            self.assertEqual(manifest["version"], __version__)
            self.assertEqual(set(manifest), {"$schema", "name", "version", "description", "author", "repository"})
            self.assertEqual(set(manifest["author"]), {"name"})
            entries = plugin.namelist()
            self.assertEqual([p for p in entries if p.endswith("SKILL.md")], ["skills/design-engineering/SKILL.md"])
            self.assertEqual(plugin.read("skills/design-engineering/SKILL.md"), (ROOT / "SKILL.md").read_bytes())
            for name in ("LICENSE", "LICENSES/MIT.txt", "LICENSES/CC-BY-4.0.txt",
                         "assets/integrations/SOURCES.md"):
                self.assertEqual(plugin.read("skills/design-engineering/" + name), (ROOT / name).read_bytes())
            for asset in (ROOT / "assets/readme").rglob("*.svg"):
                entry = "skills/design-engineering/" + asset.relative_to(ROOT).as_posix()
                self.assertEqual(plugin.read(entry), asset.read_bytes())
            self.assertTrue(all(p == "plugin.json" or p.startswith("skills/design-engineering/") for p in entries))
            for p in entries:
                self.assertFalse(set(Path(p).parts) & {"..", ".cache", ".local", ".design-engineering",
                                                        ".env", "config.json", "__pycache__", ".claude-plugin"})
            marketplace = json.loads(codex.read(".agents/plugins/marketplace.json"))
            self.assertEqual(marketplace["name"], "design-engineering-local")
            item, = marketplace["plugins"]
            self.assertEqual(item["name"], manifest["name"])
            self.assertEqual(item["source"], {"source": "local", "path": "./plugins/design-engineering"})
            for path in entries:
                self.assertEqual(codex.read("plugins/design-engineering/" + path), plugin.read(path))

    def test_isolated_consumer_can_check_and_search(self):
        with ZipFile(self.archive) as plugin:
            plugin.extractall(self.base / "plugin")
        skill = self.base / "plugin/skills/design-engineering"
        consumer = self.base / "consumer project"
        consumer.mkdir()
        env = dict(os.environ, XDG_CACHE_HOME=str(self.base / "cache"), PYTHONUTF8="1")
        env.pop("DE_CACHE_HOME", None)

        def run(*args):
            output = subprocess.check_output(
                [sys.executable, "-I", "-X", "utf8", str(skill / "scripts/de.py"), *args, "--json"],
                cwd=consumer, env=env, timeout=90,
            )
            return json.loads(output)

        for name in ("motion.example.html", "reference-brief.example.json", "return-state.example.json"):
            self.assertTrue((skill / "templates" / name).is_file())
        check = run("check", "--smoke")
        self.assertTrue(check["ok"])
        self.assertEqual(Path(check["installation"]["root"]), skill.resolve())
        self.assertFalse((skill / ".cache").exists())
        self.assertTrue((self.base / "cache/design-engineering/knowledge.sqlite").is_file())
        results = run("search", "한글 폰트 줄바꿈", "--scope", "core", "--actions")
        self.assertIn("K16", [item["id"] for item in results["research"]])
        self.assertTrue(results["practice_guidance"]["suggestions"])
        motion = run("search", "스와이프의 저항감", "--scope", "core", "--actions")
        self.assertEqual(motion["interpretations"][0]["concept"], "gesture_motion")
        self.assertEqual(motion["practice_guidance"]["suggestions"][0]["id"], "AG09")
