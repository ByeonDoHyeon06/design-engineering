"""Check the shipped plugin without importing CLI or Knowledge from the checkout."""
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from design_engineering import __version__
from scripts.build_plugin import build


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
            self.assertEqual(manifest["$schema"], "https://agent-plugins.org/schemas/1.1.0/plugin.schema.json")
            self.assertEqual(manifest["name"], "design-engineering")
            self.assertEqual(manifest["version"], __version__)
            self.assertEqual(set(manifest), {"$schema", "name", "displayName", "version", "description", "author", "repository"})
            self.assertEqual(set(manifest["author"]), {"name"})
            entries = plugin.namelist()
            self.assertEqual([p for p in entries if p.endswith("SKILL.md")], ["skills/design-engineering/SKILL.md"])
            self.assertEqual(plugin.read("skills/design-engineering/SKILL.md"), (ROOT / "SKILL.md").read_bytes())
            for name in ("LICENSE", "LICENSES/MIT.txt", "LICENSES/CC-BY-4.0.txt",
                         "assets/integrations/SOURCES.md"):
                self.assertEqual(plugin.read("skills/design-engineering/" + name), (ROOT / name).read_bytes())
            self.assertEqual(plugin.read("assets/icon.webp"), (ROOT / "assets/design-engineering-mark.webp").read_bytes())
            hooks = json.loads(plugin.read("hooks.json"))
            self.assertEqual(hooks["$schema"], manifest["$schema"].replace("plugin.schema", "hooks.schema"))
            self.assertEqual(set(hooks["hooks"]), {"PostToolUse"})
            self.assertEqual({p for p in entries if not p.startswith("skills/design-engineering/")},
                             {"plugin.json", "hooks.json", "assets/icon.webp"})
            for name in ("setup.py", "MANIFEST.in", "README.md", "scripts/build_plugin.py",
                         "scripts/check_publication.py", "scripts/retrieval_evaluation.py",
                         "scripts/knowledge_scale_benchmark.py"):
                self.assertNotIn("skills/design-engineering/" + name, entries)
            self.assertFalse(any("/assets/readme/" in p or "/tests/" in p for p in entries))
            for p in entries:
                self.assertFalse(set(Path(p).parts) & {"..", ".cache", ".local", ".design-engineering",
                                                        ".env", "config.json", "__pycache__", ".claude-plugin"})
            marketplace = json.loads(codex.read(".agents/plugins/marketplace.json"))
            self.assertEqual(marketplace["name"], "design-engineering-local")
            item, = marketplace["plugins"]
            self.assertEqual(item["name"], manifest["name"])
            self.assertEqual(item["source"], {"source": "local", "path": "./plugins/design-engineering"})
            prefix = "plugins/design-engineering/"
            legacy = json.loads(codex.read(prefix + "plugin.json"))
            self.assertEqual(legacy.pop("$schema"), "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json")
            self.assertEqual(legacy, {k: v for k, v in manifest.items() if k not in {"$schema", "displayName"}})
            self.assertNotIn(prefix + "hooks.json", codex.namelist())
            for path in entries:
                if path.startswith("skills/"):
                    self.assertEqual(codex.read(prefix + path), plugin.read(path))

    def test_portable_hook_filters_edits_and_returns_only_diagnostics(self):
        plugin = self.base / "installed plugin"
        with ZipFile(self.archive) as archive:
            archive.extractall(plugin)
        config = json.loads((plugin / "hooks.json").read_text())
        handler, = config["hooks"]["PostToolUse"]
        self.assertEqual(handler["command"], "python3")
        args = [arg.replace("${PLUGIN_ROOT}", str(plugin)) for arg in handler["args"]]
        project = self.base / "consumer"
        project.mkdir()

        def invoke(data):
            result = subprocess.run([sys.executable, *args], cwd=plugin, capture_output=True,
                                    input=data, timeout=5, check=True)
            self.assertEqual(result.stderr, b"")
            return result.stdout

        def run(ops, name="file.modify", result=None):
            event = {"hook_event_name": "PostToolUse", "session_id": "session", "cwd": str(project),
                     "tool_use_id": "tool", "tool_name": "edit", "tool_input": {}, "tool_result": "secret",
                     "tool_profile": {"name": name, "input": {"operations": ops},
                                      "result": {} if result is None else result}}
            return invoke(json.dumps(event).encode())

        page = project / "private page.html"
        page.write_text('<a href="#secret"></a><p id="secret-id"></p><p id="secret-id"></p>')
        edit = {"kind": "edit", "path": str(page)}
        response = json.loads(run([edit, edit]))
        self.assertEqual(set(response), {"additional_context"})
        self.assertIn("DUPLICATE_ID (1)", response["additional_context"])
        self.assertIn("MISSING_ANCHOR (1)", response["additional_context"])
        self.assertNotIn("secret", str(response))
        self.assertNotIn("private", str(response))
        self.assertEqual(json.loads(run([{"kind": "move", "from": str(project / "old"), "to": str(page)}])), response)
        self.assertEqual(run([edit], result={"error": "failed"}), b"")
        self.assertEqual(run([edit], name="shell"), b"")
        self.assertEqual(invoke(b"{"), b"")
        self.assertEqual(invoke(b"{}"), b"")
        other = project / "notes.md"
        outside = self.base / "outside.html"
        for file in (other, outside):
            file.write_bytes(page.read_bytes())
        ignored = [{"kind": "delete", "path": str(page)}, {"kind": "edit", "path": str(other)},
                   {"kind": "write", "path": str(outside)}, {"kind": "write", "path": page.name}]
        if os.name != "nt":
            link = project / "link.html"
            link.symlink_to(outside)
            ignored.append({"kind": "write", "path": str(link)})
        self.assertEqual(run(ignored), b"")
        page.write_text('<a href="#x"></a><p id="x"></p>')
        self.assertEqual(run([edit]), b"")
        page.write_text('<a href="#bad"></a>' + " " * 262144)
        self.assertEqual(run([edit]), b"")

    def test_isolated_consumer_can_check_and_search(self):
        with ZipFile(self.archive) as plugin:
            plugin.extractall(self.base / "plugin")
        skill = self.base / "plugin/skills/design-engineering"
        for doc in skill.rglob("*.md"):
            for url in re.findall(r"\]\(([^)]+)\)", doc.read_text(encoding="utf-8")):
                if "://" not in url and not url.startswith("#"):
                    target = (doc.parent / url.split("#", 1)[0]).resolve()
                    self.assertTrue(target.is_relative_to(skill.resolve()) and target.is_file(), (doc, url))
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
            self.assertTrue((skill / "assets/templates" / name).is_file())
        self.assertTrue(run("eval", "tasks"))
        check = run("check", "--smoke")
        self.assertTrue(check["ok"])
        self.assertEqual(Path(check["installation"]["root"]), skill.resolve())
        self.assertFalse((skill / ".cache").exists())
        self.assertTrue((self.base / "cache/design-engineering/knowledge.sqlite").is_file())
        guide = run("search", "여러 건을 한 번에 처리했는데 일부만 실패했어요", "--scope", "core")
        self.assertEqual(guide["research"][0]["evidence_status"], "authored_guidance")
        self.assertEqual(guide["research"][0]["id"], "DOC-batch-retry")
        results = run("search", "한글 폰트 줄바꿈", "--scope", "core", "--actions")
        self.assertIn("K16", [item["id"] for item in results["research"]])
        self.assertTrue(results["practice_guidance"]["suggestions"])
        motion = run("search", "스와이프의 저항감", "--scope", "core", "--actions")
        self.assertEqual(motion["interpretations"][0]["concept"], "gesture_motion")
        self.assertEqual(motion["practice_guidance"]["suggestions"][0]["id"], "AG09")
