"""Curated retrieval and design-review regressions, not user-study outcomes."""
import contextlib
import io
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from design_engineering import cli


def search(query, *flags):
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        code = cli.main(["search", query, "--top", "3", "--json", *flags])
    assert code == 0
    return json.loads(output.getvalue())


class FeedbackTests(unittest.TestCase):
    def test_feedback_to_review_questions(self):
        for question, expected, action in [
            ("검토에서 기록 확인하고 이전으로 돌아오면 풀리고 불편하다", "P11", "AG08"),
            ("검수하다 이력 보고 오니까 아까 보던 건이랑 쓰던 게 다 사라져요", "P11", "AG08"),
            ("손 놓으면 툭 끊겨. 잠깐 미끄러지다 제자리로 왔으면 해", "K19", "AG09"),
            ("목록을 나갔다 오면 쓰던 메모가 날아가요", "P11", "AG08"),
            ("다른 기록 보고 돌아오면 다 풀려요", "P11", "AG08"),
            ("상세 화면에서 뒤로 가기 시 필터와 스크롤 위치, 입력 중인 메모 보존", "P11", "AG08"),
            ("유리 로고를 누르면 무중력에서 밀렸다가 돌아오듯 부드럽게", "K19", "AG09"),
            ("motion easing inertia spring return on pointer release", "K19", "AG09"),
            ("스와이프 끝에 고무줄처럼 저항감이 있었으면", "K20", "AG09"),
            ("레퍼런스처럼 실제 화면이 섹션 아래를 크게 채웠으면 해", "P07", "AG10"),
            ("참고 이미지의 여백과 시각적 무게를 어떻게 해석할까", "P07", "AG10"),
        ]:
            with self.subTest(question=question):
                data = search(question, "--scope", "core", "--explain", "--actions")
                self.assertEqual(data["query"], question)
                self.assertIn(expected, [r["id"] for r in data["research"]])
                self.assertEqual(data["practice_guidance"]["suggestions"][0]["id"], action)
                hint = data["interpretations"][0]
                self.assertTrue(hint["matched_cues"])
                self.assertTrue(hint["clarify"])
                self.assertTrue(hint["suggested_query"])
                self.assertEqual(data["research"], search(question, "--scope", "core")["research"])

    def test_feedback_benchmark(self):
        cases = json.loads((ROOT / "tests/benchmarks/retrieval-feedback.json").read_text(encoding="utf-8"))
        for case in cases["cases"]:
            with self.subTest(question=case["question"]):
                hits = search(case["question"], "--scope", "core")["research"]
                if case["relevant"]:
                    self.assertTrue(set(case["relevant"]) & {row["id"] for row in hits})
                else:
                    self.assertFalse(hits)

    def test_claim_scopes_and_implementation_boundaries(self):
        for query, expected in [
            ("산점도 애니메이션 추적", {"VC19": "N45"}),
            ("레퍼런스 여백과 비례", {"VC20": "N46", "VC21": "N47"}),
            ("design fixation on the first sketch", {"VC22": "N48"}),
            ("모호한 피드백 해석", {"VC23": "N49", "VC24": "N50"}),
        ]:
            with self.subTest(query=query):
                hits = search(query, "--scope", "core", "--verified-only")["research"]
                claims = [claim for hit in hits for claim in hit["verified_claims"]]
                for cid, source in expected.items():
                    claim = next(item for item in claims if item["id"] == cid)
                    self.assertEqual(claim["source_id"], source)
                    for field in ("source_supported_summary", "source_scope", "do_not_infer"):
                        self.assertTrue(claim[field])
        for query, card in [("spring animation damping ratio", "K19"),
                            ("스와이프 끝에서 고무줄처럼 저항감", "K20")]:
            with self.subTest(query=query):
                first = search(query, "--scope", "core")["research"][0]
                self.assertEqual(first["id"], card)
                self.assertFalse(first["verified_claim_ids"])
                self.assertEqual(first["kind"], "PRACTITIONER")
                self.assertFalse(search(query, "--scope", "core", "--verified-only")["research"])

    def test_abstain_or_respect_scope(self):
        for q in ("무중력에서 유리컵을 밀었다가 놓기", "이전으로 돌아오면 허리가 풀리고 편하다",
                  "좀 더 부드럽게", "레퍼런스 목록을 정리해 줘", "어제 검토 기록 확인했어요"):
            with self.subTest(q=q):
                data = search(q, "--scope", "core", "--explain", "--actions")
                self.assertFalse(data.get("interpretations"))
                self.assertFalse(data["practice_guidance"]["suggestions"])
        layout = search("버튼이 줄바꿈 때문에 아래로 밀려요", "--scope", "core", "--actions")
        self.assertFalse(layout.get("interpretations"))
        empty = search("좀 더 부드럽게", "--scope", "core", "--explain")
        self.assertIn("어떤 화면", empty["coverage"]["recommendation"])
        query = "로고를 드래그하면 관성으로 살짝 밀렸다가 돌아오게"
        scoped = search(query, "--scope", "project", "--explain", "--actions")
        self.assertFalse(scoped["research"])
        self.assertFalse(scoped.get("interpretations"))
        verified = search(query, "--scope", "core", "--verified-only", "--actions")
        self.assertFalse(verified["practice_guidance"]["suggestions"])
        self.assertTrue(all(row["verified_claim_ids"] for row in verified["research"]))

    def test_suggested_rewrite_does_not_trigger_an_unrelated_query(self):
        from design_engineering.action_guidance import suggest
        data = search("motion spring release", "--scope", "core", "--actions")
        self.assertEqual(data["practice_guidance"]["suggestions"][0]["id"], "AG09")
        self.assertEqual(suggest("annual budget", data["research"], root=ROOT)["suggestions"], [])


class MotionTests(unittest.TestCase):
    def test_reentry_and_peak_are_measured_before_the_second_release(self):
        from design_engineering.motion import summarize
        samples = [
            {"phase": event, "t": i*10, "x": x, "hit": True}
            for i, (event, x) in enumerate([
                ("pointerdown", 100), ("frame", 90), ("pointerup", 80),
                ("frame", 76), ("frame", 81), ("pointerdown", 82),
                ("frame", 85), ("pointerup", 85), ("frame", 50), ("frame", 100)
            ])
        ]
        result = summarize(samples, True, -1)
        self.assertEqual(result["travel_after_release_px"], 4)
        self.assertEqual(result["peak_after_release_ms"], 10)
        self.assertEqual(result["reentry_step_px"], 3)
        self.assertEqual(result["end_offset_px"], 0)
        with self.assertRaises(ValueError):
            summarize(samples[:6], True, -1)
        with self.assertRaises(ValueError):
            summarize(samples[:6] + samples[7:], True, -1)
        samples[5]["hit"] = False
        with self.assertRaises(ValueError):
            summarize(samples, True, -1)

    def test_missed_gesture_and_absent_observations_fail(self):
        from design_engineering.motion import summarize
        with self.assertRaises(ValueError):
            summarize([], False, 1)
        with self.assertRaises(ValueError):
            summarize([{"phase": "pointerdown", "t": 0, "hit": True},
                       {"phase": "pointerup", "t": 10, "hit": True}], False, 1)

    def test_return_template_has_explicit_value_and_focus_assertions(self):
        from ux_scenarios import validate
        spec = json.loads((ROOT / "assets/templates/return-state.example.json").read_text(encoding="utf-8"))
        self.assertEqual(validate(spec), [])
        steps = spec["scenarios"][0]["steps"]
        self.assertTrue({"assert_value", "assert_focused", "assert_in_viewport"} <=
                        {s["action"] for s in steps})
