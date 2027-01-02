# From feedback to an observable check

Run the commands from the skill root. Replace `de` with `python scripts/de.py` in a checkout. The browser checks use Playwright and Chromium. Use trusted local examples with synthetic data and fresh output directories. Reports and screenshots can contain page content.

## 한국어 예시

| 받은 피드백 | 확인할 질문 | 확인 방법 |
| --- | --- | --- |
| “다른 기록 보고 돌아오면 다 풀려요.” | 쓰던 메모, 선택한 조건, 읽던 위치 중 무엇이 달라졌나요? | 같은 항목으로 돌아와 이어 쓰고 저장합니다. 항목, 필터, 초점과 화면에 보이는 위치를 각각 확인합니다. |
| “로고를 누르면 무중력처럼 살짝 떠 있다가 돌아오게 해 줘.” | 누를 때 밀리는 느낌인가요, 손을 뗀 뒤에도 조금 더 움직이는 느낌인가요? | [예제](../assets/templates/motion.example.html)를 브라우저에서 열고 구를 누르거나 옆으로 끌어 보세요. Glide와 Damped를 바꿔 가며 돌아오는 도중 다시 잡아 보세요. |
| “레퍼런스처럼 화면이 아래쪽을 크게 채우면 좋겠어.” | 중요한 건 화면의 크기인가요, 아래 경계에 닿는 배치인가요? | 문구와 소재를 유지하고 같은 화면 폭에서 두 안을 비교합니다. 예제에서 Inset과 Full width를 전환하면 여백과 구의 크기가 함께 달라집니다. |

```bash
de search "목록을 나갔다 오면 쓰던 메모가 날아가요" --scope core --explain --actions --json
de search "로고를 누르면 무중력처럼 부드럽게 돌아오게" --scope core --explain --actions
de search "레퍼런스처럼 화면이 섹션 아래를 크게 채웠으면" --scope core --explain --actions
```

검색은 원문을 보존합니다. 대상과 맥락이 함께 잡히면 `interpretations`에 단서, 확인 질문, 검색어 제안을 담습니다. “좀 더 부드럽게”처럼 대상이 불분명하면 먼저 어느 화면에서 무엇을 했는지 확인하세요. 제안한 검색어로 자동 재검색하지 않습니다.

## 관련 지식 카드

| 확인하고 싶은 내용 | 자료에서 확인한 범위 |
| --- | --- |
| [손을 뗀 직후 속도와 감쇠](../knowledge/cards/K19-spring-handoff.md) · [스크롤 경계의 저항](../knowledge/cards/K20-edge-resistance.md) | Apple 시연과 Flutter 구현 문서입니다. 구현 지침은 일반 검색에서 확인하세요. |
| [차트 전환 중 대상 추적](../knowledge/cards/K21-transition-tracking.md) | 차트 전환 방식에 따라 단계를 나눴을 때 추적 오류가 줄거나 늘었습니다. |
| [주인공의 크기와 여백](../knowledge/cards/K22-subject-framing.md) · [첫 시안에 대한 고착](../knowledge/cards/K23-reference-fixation.md) | 사물 사진의 선호도 실험과 학생들의 아이디어 발상 과제입니다. UI에서 어떤 구도가 효과적인지는 별도로 확인하세요. |
| [모호한 피드백 해석](../knowledge/cards/K24-feedback-clarification.md) | 용어 선택 연구와 질의응답 데이터셋입니다. 한국어 예문은 스킬에서 제안하는 사용 방법입니다. |

## Read the result

The local rules recognize a limited set of Korean and English expressions. Check `matched_cues` against the user's intended task. If a reading fits, optionally run its `suggested_query` as a separate search. A suggested reading can be wrong. Only the original search results can support the attached [practice suggestions](provenance-and-actions.md). Source scope and verified claims remain separate.

## Return to an unfinished task

Adapt [the return scenario](../assets/templates/return-state.example.json) to your page's selectors and state lifetime. It uses an in-page return control. Test browser history, reload and account boundaries separately when applicable.

```bash
de qa my-editor.html --mode tasks --tasks my-return-scenario.json --out review-return
```

`assert_value` checks the current control value, including an unsaved textarea. Check the same item's saved result after further typing. A visible anchor alone cannot establish exact scroll restoration. Inspect the surrounding rows for lost context, duplicated information or an unknown limit displayed as “unlimited”.

## Measure one horizontal gesture

Open [the study](../assets/templates/motion.example.html) locally. Drag slowly and quickly, tap, grab again during return and try the arrow keys. Compare the two damping choices with the same framing. The plot shows the most recent two seconds of recorded movement. Its peak is distance from center.

```bash
de qa assets/templates/motion.example.html --mode motion --target '#orb' --out review-motion
de qa assets/templates/motion.example.html --mode motion --target '#orb' --width 1440 --drag-x -100 --reenter-ms 200 --observe-ms 1500 --out review-left
```

Use a unique selector for the moving element. Each run starts four fresh pages with the initial settings, combining normal and reduced motion with uninterrupted and interrupted releases. The runner drags a mouse in eight steps. It records the element's horizontal center, pointer position and event times in `motion.json`. Inspect individual samples as well as the summary.

- Compare requested pointer travel with signed `drag_px` at release. Near an edge, check how much each additional pointer step moves the subject.
- `travel_after_release_px` measures additional travel in the drag direction up to the next press or observation end. `peak_after_release_ms` measures time from release to that peak.
- `reentry_step_px` measures the change from just before the second press to the first sampled frame while held. Check that the second press actually occurred during the return.
- `end_offset_px` measures displacement from the initial position at the last frame. Review `largest_frame_gap_ms` for sampling gaps. A short window can miss later motion.

These are browser observations in CSS pixels and milliseconds. A stationary target can produce a valid zero trace. Verify task completion separately. Check native touch behavior on devices and inspect perceived quality yourself.

## Read a reference before choosing a composition

```bash
de design plan --brief assets/templates/reference-brief.example.json --out study-plan.json
# Complete the draft before checking readiness.
de design validate study-plan.json --require-ready
```

The optional `reference` names a source and identifies the content block to preserve. The CLI treats the source as a label. Open the reference yourself. In `reference_reading` separate observation (“the stage aligns with both text margins”) from inferred intent (“the interaction should dominate”) and what to preserve (“same sphere, copy and controls”).

For each direction, describe subject scale, placement, negative space, visual weight and mobile crop. In the study at 390 px, Inset leaves a visible gutter inside both text margins. Full width uses those margins as the stage edges. Compare equal-sized captures side by side. If the cause of a preference is unclear, vary one property at a time. The validator checks for complete and distinct spatial descriptions. It cannot judge resemblance or visual quality.
