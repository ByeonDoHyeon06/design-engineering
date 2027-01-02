# K24 — Clarify an ambiguous design request before expanding search

**Knowledge type:** Empirical research and dataset description
**Source IDs:** N49, N50
**Verification level:** Selected paper sections and publisher abstract
**Verified claim IDs:** VC23, VC24

## When to retrieve
A feedback search misses the user's phrasing, or one word admits incompatible actions. “검색어를 어떻게 바꿔야 모호한 피드백을 찾을 수 있을까?”

## Findings and study scope
- [Furnas et al.](https://doi.org/10.1145/32206.32212) report that two people favored the same term with probability below 0.20 in each of five naming domains (VC23). This describes spontaneous naming in those tasks.
- [Lee et al.](https://aclanthology.org/2023.findings-emnlp.772/) present CAmbigNQ with 5,653 ambiguous questions. They separate detecting ambiguity, generating a clarification and answering with that clarification (VC24). This is a benchmark description.

## Derived design advice
Keep the original text. Identify the object, preceding action and unexpected result. Mark missing details as unknown. Compare plausible readings before searching a narrower question.

| Feedback | Distinguishing observation | Follow-up when needed |
| --- | --- | --- |
| 돌아오면 다 풀려요 | The draft, selected filters and focus can fail independently. | 쓰던 메모가 사라졌나요, 보던 항목을 다시 찾아야 했나요? |
| 너무 딱딱해요 | Check the visible copy, then the timing of any interaction. | 문장이 어색한가요, 손을 뗀 뒤 움직임이 갑자기 멈추나요? |

## Countercases
A clear request needs no extra interruption. For insufficient context keep the possibilities open. Neither source measures Korean morphology, design judgment or this search engine.

## Verification in a live design
Try the original wording, a paraphrase, a technical description and a near miss outside the UI domain. Inspect retrieved cards and abstentions separately. Test whether the change resolves the user's actual task.

## Provenance
N49 concerns vocabulary variation and N50 concerns open-domain QA. The Korean examples and search strategy are practitioner interpretations.
