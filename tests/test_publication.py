"""Exercise the publication boundary with synthetic, disposable files."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_publication import check_content, read_public, resource_names


class PublicationTests(unittest.TestCase):
    def test_private_material_is_rejected_even_after_renaming(self):
        for name, data in [
            ("docs/report.PdF", b""),
            ("papers/draft.md", b""),
            (".local/ingestion/study.html", b""),
            ("docs/report.md", b"%PDF-1.7"),
            ("knowledge/test.review.json", b"{}"),
            ("knowledge/renamed.json", b'{"items":[{"evidence_quote":"private"}]}'),
            ("knowledge/sources.json", b'{"records":[{"source_path":"private"}]}'),
            ("knowledge/cards/K01.md", b"## Evidence excerpt (page 2)"),
            ("knowledge/cards/K01.md", b"  > private"),
            ("knowledge/cards/K01.md", b"<blockquote>PRIVATE_MARKER</blockquote>"),
        ]:
            with self.subTest(name=name), self.assertRaises(ValueError) as error:
                check_content(name, data)
            self.assertNotIn("PRIVATE_MARKER", str(error.exception))

    def test_bibliographic_links_and_markdown_prompts_remain_public(self):
        check_content("knowledge/sources.json", b'{"url":"https://example.org/paper.pdf"}')
        check_content("README.md", b"> Example prompt")

    def test_resource_set_matches_public_files_in_a_checkout(self):
        names = resource_names(ROOT)
        self.assertIn("LICENSES/CC-BY-4.0.txt", names)
        self.assertIn("scripts/check_publication.py", names)
        for name in names:
            read_public(ROOT, name)

    def test_hook_reads_staged_content_before_later_worktree_edits(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            script = base / "scripts/check_publication.py"
            script.parent.mkdir()
            script.write_bytes((ROOT / "scripts/check_publication.py").read_bytes())
            subprocess.run(["git", "init", "-q"], cwd=base, check=True)
            draft = base / "notes.json"
            draft.write_text('{"evidence_quote":"PRIVATE_MARKER"}')
            subprocess.run(["git", "add", "notes.json"], cwd=base, check=True)
            draft.write_text("{}")
            result = subprocess.run([sys.executable, str(script), "--staged"], cwd=base,
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn("notes.json", result.stderr)
            self.assertNotIn("PRIVATE_MARKER", result.stderr)
