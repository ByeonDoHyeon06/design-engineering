# Architecture

Design Engineering is an **offline-first skill package**, not a website generator, cloud service or trained model. A single root `SKILL.md` drives the same workflow in Codex and Claude Code. Python tools supplement (but do not replace) an agent's judgment and actual browser inspection.

## Source-of-truth map

| Data | Canonical file | Responsibility |
| --- | --- | --- |
| Single-file guidance | `knowledge/cards/*.md` outside the reviewed catalog | Filename ID, title, example queries and guidance |
| Design operation cards | `knowledge/cards/*.md` | Task cues, decision moves, limitations |
| Card discovery metadata | `knowledge/catalog.json` | Stable card IDs, relevant queries, source references |
| Bilingual concepts | `knowledge/concepts.json` | Query expansions and concept-to-card links |
| Bibliography and access review | `knowledge/sources.json` | Source identity and inspected scope |
| Reviewed statements | `knowledge/claims.json` | Atomic verified-claim IDs, limitations and citation scope |
| Governance | `knowledge/governance.json` | Lifecycle overrides, aliases, reviewed equivalences, relations |
| Practitioner records | `knowledge/methods/designer-methods.json` | Documented designer approaches (not style cloning) |

Only the files above are editable source data. The typed graph is a **deterministic, read-only projection** over these records, materialized through `scripts/knowledge_graph.py`. Its exported JSON and the SQLite search index under `.cache/` are disposable outputs; neither should be manually maintained.

## Knowledge graph

```text
Source ── supports ◄── Claim
   ▲                    ▲
   │ cites              │ supported_by
   │                    │
  Method ◄── retrieves ─ Concept
   ▲
   └── observed_method ─ Observation

Practitioner records are represented as separate Practice nodes.
```

Typed graph IDs use `source:N39`, `claim:VC14`, `concept:hangul_typography`, `method:K16` and `practice:rams`. Historical record IDs remain stable. A graph node's `active` lifecycle state means **available for current retrieval**; it says nothing about scientific strength.

Source withdrawal/supersession warnings identify still-active dependent methods and claims. Known aliases and equal-work relationships require human approval, and recorded equivalence does not silently delete either source.

## Retrieval architecture

```text
Question
  → bilingual cue analysis (query_understanding.py)
  → offline concept expansion
  → SQLite FTS5 + character n-gram matching (+ optional local embeddings)
  → applicability/noise gate
  → lifecycle and provenance filtering
  → ranked method cards and explicit evidence metadata
```

`knowledge_index.py` owns the SQLite index; document paths and file metadata, catalog, claims, source records and governance contribute to its signature for rebuilds. The query-relative cutoff limits weak tails; `--relative-cutoff 0` is the broad-recall diagnostic mode. `--verified-only` requires an explicit claim ID linked to a reverified source, never a file-name prefix. The index does **not** prove whether a generated UI follows that claim.

## Validation architecture

- `validate_install.py` checks the whole package and exercises real indexing and search.
- `knowledge_health.py` checks IDs, references, possible duplicate URLs and missing dependencies; warnings are reviewed, not automatically fixed.
- `knowledge_graph.py validate` blocks invalid typed links and supersession cycles; `impact` reports transitive dependencies.
- `retrieval_evaluation.py` checks curated positives and out-of-domain/no-answer cases.
- `visual_critique.py` captures screenshots and requires explicit after-evidence for proposed fixes.
- `ux_scenarios.py` tests observable browser states; it is not human usability testing.

The scripts share a root directory convention. Avoid importing project files from the consumer application as if they were plugin resources.

## Distribution and boundaries

The checkout keeps one `SKILL.md` for direct installation. Task guides in `references/` and examples in `assets/templates/` are loaded as needed. The CLI resolves cards and practitioner records under `knowledge/`. Retrieval fixtures live in `tests/benchmarks/`. The design evaluation task catalog ships with the templates because `de eval tasks` uses it.

Run `python scripts/build_plugin.py` from a clean checkout. The builder reads tracked files from the working tree. The wheel and both ZIPs share the `runtime_names` selection in `scripts/check_publication.py`. README artwork, contributor documentation, packaging scripts and regression fixtures stay out of the runtime.

- `dist/design-engineering.zip` targets [Agent Plugins 1.1.0](https://agent-plugins.org/specification). Its root contains `plugin.json`, `hooks.json`, `assets/icon.webp` and `skills/design-engineering/`. Clients may ignore WebP icons or disable hooks.
- `dist/design-engineering-codex.zip` wraps the same skill in a local marketplace with a 1.0.0 manifest. Codex CLI 0.172.0 rejects the 1.1.0 manifest. The compatibility package omits the hook and portable icon.
- The optional `PostToolUse` handler requires `python3` on PATH. It accepts successful `file.modify` operations only. It checks local UTF-8 HTML files written, edited or moved under the event's working directory. Shell commands and failed operations produce no findings. Input is limited to 1 MiB, the first 64 operations and eight files up to 256 KiB each. It reports only counts of duplicate IDs and unresolved fragments, which need confirmation on dynamic pages. Run `python scripts/static_page_audit.py page.html` for details.
- Managed plugin and wheel installs use the user cache for the SQLite index. `DE_CACHE_HOME` takes precedence. The consumer's working directory still determines project scope.
- Claude Code reads `.claude-plugin/plugin.json` and the root skill.
- Codex can use the full repository installed under `.agents/skills/design-engineering`.
- `agents/openai.yaml` provides Codex-facing metadata; it does not contain a second instruction source.
- Gemini and local embeddings are optional and disabled unless explicitly configured.
- No proprietary user screenshots, research PDFs, client documents or browser state are shipped in the public Knowledge library.

The project intentionally avoids mandatory network access, a hosted vector database and an aesthetic score. Research, implementation hypotheses and observed task success remain separate forms of evidence.

## Unified CLI and scoped personal Knowledge

`design_engineering/cli.py` is the public entry point, exposed by `pyproject.toml` (`de`/`design-engineering`) and the portable launcher `scripts/de.py`. Existing scripts stay modular behind it. Read-only core evidence retrieval and local preferences are **never combined into one evidence confidence grade**.

Personal data is held separately by `design_engineering/local_knowledge.py` at user, project or explicit session scope. Draft → reviewer approval → local JSON applies a scope-bound checksum guard, source-file fingerprint and exact-duplicate check. These are workflow safeguards, not authenticated multi-user database transactions. See [Personal Knowledge](../references/personal-knowledge.md).

## Paired design evaluation

`design_engineering/evaluation.py` supports balanced A/B assignment, private arm mapping, local blind packets, separate mobile/desktop PNG captures and human-authored reviews through the existing `de eval` CLI namespace. It does **not** execute agents or infer design scores. A report without actual judgments explicitly has no observations. The curated task briefs live at `assets/templates/design-tasks.json`; evaluation runs stay outside version control. See [Design evaluation](../references/design-evaluation.md) for the protocol and confounders.

## Read-only Knowledge intelligence

`design_engineering/knowledge_intelligence.py` provides explainable **registered coverage**, explicit-governance review queues and tentative local preference conflict flags. Existing `knowledge_index.py` remains the only scientific retrieval engine and already reports `why_matched` with provenance; the new diagnostics do not rank subjective knowledge as scientific certainty. All results are read-only and bounded to the installed library; no automatic external research, generated paper claims or destructive conflict resolution occurs.

## Complete wheel distribution

The project root remains the **single canonical** copy of `knowledge/`, `scripts/`, `assets/`, and other resources in source control. `setup.py` copies these source assets into the build-only `design_engineering/_bundled/` directory when creating a Python wheel. `resource_root()` selects a full source checkout or the installed resource bundle; a wheel installed outside the repo must support `de check --smoke`. The SQLite index for wheels lives in the user's OS cache (or `DE_CACHE_HOME`), **never in read-only site-packages**.

The bundler does not ship private `.local/` user data, source-control metadata or generated SQLite files. This does not make local preferences encrypted or make an installed wheel into a Claude plugin; agents still use the full repository plugin.

## Skill provenance and research-to-action hypotheses

`design_engineering/provenance.py` inspects the actual installed `SKILL.md`, Git remote/commit, tracked-tree cleanliness and installation integrity, while preserving the distinction between source verification and **operator-reported execution**. An optional manifest is kept under the A/B study's `private/` mapping only; anonymous reviewers do not receive it. The associated guide is [Source attribution & Knowledge-to-Action](../references/provenance-and-actions.md).

`design_engineering/action_guidance.py` maps already-retrieved Knowledge cards to conditional practitioner hypotheses in `knowledge/methods/action-guidance.json`. No source claims are rewritten. Candidates require matching query cues **and** linked retrieved cards and are returned only by opt-in `de search --actions`. Implementation choices remain unvalidated until rendered and checked.
