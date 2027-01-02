"""One-file guidance, automatic index updates and optional local retrieval."""
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from design_engineering import cli
import knowledge_embeddings
import knowledge_graph
import knowledge_health
import knowledge_index


class DocumentTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.db = self.root / "index.sqlite"
        shutil.copytree(ROOT / "knowledge", self.root / "knowledge")
        self.doc = self.root / "knowledge/cards/보류-해제.md"
        self.text = "# 보류 해제\n\n## 검색어\n- zenithpause\n\n## 내용\n해제 사유를 표시한다.\n"

    def search(self, question, **kwargs):
        return knowledge_index.search(question, root=self.root, db_path=self.db, **kwargs)

    def test_file_lifecycle_without_catalog_changes(self):
        catalog = self.root / "knowledge/catalog.json"
        original = catalog.read_bytes()
        self.assertFalse(self.search("zenithpause"))
        self.doc.write_text(self.text, encoding="utf-8")
        first = self.search("zenithpause")[0]
        self.assertEqual(first["id"], "DOC-보류-해제")
        self.assertEqual(first["evidence_status"], "authored_guidance")
        self.assertEqual(first["source_ids"], [])
        self.assertFalse(self.search("zenithpause", verified_only=True))
        graph = knowledge_graph.build(self.root)
        self.assertFalse(graph["errors"])
        self.assertIn("method:" + first["id"], {n["id"] for n in graph["nodes"]})
        self.doc.write_text(self.text.replace("zenithpause", "quartzstate"), encoding="utf-8")
        self.assertFalse(self.search("zenithpause"))
        self.assertEqual(self.search("quartzstate")[0]["path"], first["path"])
        self.doc.unlink()
        self.assertFalse(self.search("quartzstate"))
        self.assertEqual(catalog.read_bytes(), original)

    def test_invalid_and_spoofed_documents_are_reported_and_excluded(self):
        for text in ("# Broken\nzenithpause", self.text + "**Verified claim IDs:** VC01"):
            self.doc.write_text(text, encoding="utf-8")
            self.assertIn(self.doc.name, str(knowledge_health.inspect(self.root)["errors"]))
            self.assertFalse(self.search("zenithpause"))
            self.assertTrue(self.search("한글 타이포그래피"))

    @unittest.skipIf(os.name == "nt", "symlinks need Windows developer permissions")
    def test_unregistered_symlink_cannot_import_an_external_file(self):
        outside = self.root / "private.md"
        outside.write_text(self.text, encoding="utf-8")
        self.doc.symlink_to(outside)
        self.assertFalse(self.search("zenithpause"))
        self.assertTrue(knowledge_health.inspect(self.root)["errors"])

    def test_cli_local_override_and_opt_out(self):
        with patch.dict(os.environ, DE_EMBEDDING_MODEL="env-model"):
            parser = cli.parser()
            for args, expected in (([], "env-model"), (["--lexical-only"], None),
                                   (["--embedding-model", "explicit"], "explicit")):
                self.assertEqual(parser.parse_args(["search", "q", *args]).embedding_model, expected)

    def test_relative_similarity_does_not_promote_flat_scores_or_override_scope(self):
        knowledge_index.rebuild(self.db, self.root)
        with sqlite3.connect(self.db) as db:
            ids = [row[0] for row in db.execute("SELECT id FROM cards ORDER BY rowid")]
        scores = [.88] * len(ids)
        query = "메모 쓰다가 다른 탭 보고 왔더니 싹 지워졌어요"
        self.assertFalse(self.search(query, semantic_scores=scores))
        scores[ids.index("P11")] = .96
        hit = self.search(query, semantic_scores=scores)[0]
        self.assertEqual(hit["id"], "P11")
        self.assertGreater(hit["why_matched"]["semantic_boost"], 0)
        self.assertFalse(self.search(query, semantic_scores=scores, verified_only=True))
        self.assertFalse(self.search("어제 저녁 뭘 먹었지", semantic_scores=scores))
        scores[ids.index("K19")] = .959
        self.assertFalse(self.search(query, semantic_scores=scores))

    def test_cache_reuses_passages_but_never_queries(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("optional numpy dependency")
        model = self.root / "model"
        model.mkdir()
        batches = []

        def encode(texts):
            batches.append(list(texts))
            return np.ones((len(texts), 4))

        with patch.object(knowledge_embeddings, "_encoder", return_value=encode):
            def run(body):
                row = ("DOC-a", "title", None, None, None, None, body, "how to retry")
                knowledge_embeddings.similarities("private query", [row], model, self.db)
            run("# Title\n## Guidance\nFirst")
            batches.clear()
            run("# Title\n## Guidance\nFirst")
            self.assertEqual(batches, [["private query"]])
            batches.clear()
            run("# Title\n## Guidance\nSecond")
            self.assertEqual(batches, [["private query"], ["Guidance\nSecond"]])
            (model / "settings.json").write_text("{}")
            batches.clear()
            run("# Title\n## Guidance\nSecond")
            self.assertIn("title", batches[1])
            self.assertNotIn(b"private query", self.db.with_suffix(".vectors.sqlite").read_bytes())


class SemanticRegressionTests(unittest.TestCase):
    def test_korean_retrieval_and_abstention(self):
        from retrieval_evaluation import evaluate
        model = os.environ.get("DE_TEST_EMBEDDING_MODEL")
        cases = json.loads((ROOT / "tests/benchmarks/retrieval-semantic.json").read_text(encoding="utf-8"))
        report = evaluate(cases, embedding_model=model)
        self.assertEqual(report["negative_false_positive_rate"], 0)
        self.assertGreaterEqual(report["positive_hit_at_k"], 1 if model else 7/8)
