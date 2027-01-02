# Contributing

Contributions should improve **design decisions, evidence quality, or observable task results**, not simply increase card count.

## Ground rules

- Keep one canonical root `SKILL.md`; do not add a per-agent copy for Codex or Claude Code.
- Before adding Knowledge, search existing cards, concepts, claims and source IDs. Explain what cannot be expressed by existing records.
- Preserve scholarly scope. A publication, verified quote, design hypothesis, and successful user task are **not** the same evidence.
- Never auto-merge sources because of an identical URL/DOI. Distinct editions and translations may be legitimate; record a reviewed equivalence when appropriate.
- Do not commit keys, private observations, third-party PDFs, copyrighted asset collections, generated caches or customer data.
- Keep new Python tools local-first; external provider calls need explicit consent and must remain optional.

## Knowledge changes

1. Run `python scripts/knowledge_health.py --json` and `python scripts/knowledge_graph.py validate`.
2. Check source scope, verification status and dependent methods using `python scripts/knowledge_graph.py impact source:<ID>`.
3. Use `scripts/knowledge_ingest.py` for source candidates. Quotes and interpretations require manual approval.
4. Use `scripts/knowledge_governance.py` for reviewed lifecycle changes, aliases or equivalence links. All changes need a reviewer and reason.
5. Add positive **and** out-of-domain/no-answer regression cases for search changes. Do not optimize solely for the benchmark examples.

## Testing

```bash
python scripts/validate_install.py --root . --smoke
python scripts/knowledge_graph.py validate
python scripts/knowledge_health.py --json
python -m unittest discover -s tests -v
python scripts/retrieval_evaluation.py --dataset tests/benchmarks/retrieval-core.json
python scripts/retrieval_evaluation.py --dataset tests/benchmarks/retrieval-typography.json --top 5
python scripts/retrieval_evaluation.py --dataset tests/benchmarks/retrieval-relevance.json
python scripts/retrieval_evaluation.py --dataset tests/benchmarks/retrieval-feedback.json
```

For changes to the search implementation also run `python scripts/knowledge_scale_benchmark.py --search-size 1000`. For visual or UX claims, include actual browser screenshots/scenario results. Record untested items as `NOT TESTED`, never as passed.

## Pull requests

Describe **problem, changes, data provenance, tests, and limitations**. Keep unrelated historical cleanup separate from new research claims. CI and a passing review do not certify real-user comprehension or the aesthetic quality of generated designs.

## Personal Knowledge and CLI contributions

- Keep one CLI entry point in `design_engineering/cli.py`; do not add new user-facing commands as unrelated script executables.
- Personal records belong to OS user, project or explicit session scope, **never** directly to core `knowledge/` files.
- An AI's text classification is a draft; approvals must be explicit. No automatic write from casual conversations or fabricated research claims.
- Include duplicate rejection, cross-project isolation, stale draft handling and agent-neutral CLI smoke tests for additions.
- Document scope, privacy and CLI examples in `references/personal-knowledge.md`.

## Controlled design evaluation

To demonstrate changes in design quality, use [Design evaluation](references/design-evaluation.md) rather than only curated retrieval scores. Keep control/skill model and tools matched, collect actual two-viewport screenshots, avoid exposing condition labels to reviewers, and disclose **all missing, negative and tied outcomes**. Do not insert mock human ratings or fake benchmark improvements into the repository. The 12 sample tasks are a development pilot, not independent evidence of success.


## Distribution and release verification

Keep one copy of the runtime scripts and Knowledge in Git. The wheel and both plugin archives select their shared files through `runtime_names` in `scripts/check_publication.py`. Keep first-party guides in `references/` and link each from `SKILL.md`. Keep development fixtures under `tests/benchmarks/`.

Run `python scripts/build_plugin.py` to build both ZIPs. See [distribution and compatibility](docs/architecture.md#distribution-and-boundaries) for the two manifests. CI installs the wheel in a separate virtual environment and runs `de check --smoke` and a Korean search outside the source tree.

## Licensing and publication checks

Submit only material you have the right to share under the [applicable license](LICENSE).
Credit contributors, keep existing notices and identify changes to adapted material.
For original Knowledge text, an example credit is “Adapted from [Design Engineering](https://github.com/ByunDoHyun06/design-engineering) by Design Engineering contributors, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes include translation and shorter examples.”

Keep original papers, downloaded HTML, screenshots, transcripts and review records outside the public tree. Write summaries independently. Include the author, title, DOI or publisher link, inspected location and limitations. Check the public wording and permissions separately from the evidence review. See [the review workflow](docs/knowledge-management.md).

Run `python scripts/check_publication.py --staged` before committing. To run this check automatically in a checkout with no existing hooks, use `git config --local core.hooksPath .githooks`. If you already have a pre-commit hook, call the check from that hook instead. The included hook uses `python3`.

CI checks tracked files after a push. The check detects common source files, private review data and excerpt markers. It cannot establish authorship, license compatibility or whether prose is an adequate paraphrase. Inspect the staged diff before publishing. A failed CI job cannot undo a public push.
