---
name: design-engineering
description: Design, implement, critique or refine interfaces with real content and source-scoped evidence. Use for UX flows, visual hierarchy, Korean typography, art direction, gesture motion, accessibility and responsive screen reviews.
---

# Design Engineering

Start with the user's task, audience, actual copy and constraints. Preserve product facts, brand, accessibility and working behavior. No canonical aesthetic. No forced branch by page type. Scale the work to the change.

## Work from the consumer project

Resolve resources beside this file. Run `python <SKILL_ROOT>/scripts/de.py` from the user's project for every `de` command below, or use the installed CLI. The working directory determines project scope. If resources are missing, run `de check --smoke` and report gaps before claiming retrieval.

1. Frame the action, its success condition and the most consequential uncertainty. Inspect the existing interface and any supplied references.
2. When evidence helps, run `de search "specific question" --explain --actions --json`. Read matching Markdown files at the returned paths, including new documents in `knowledge/cards/`. Treat `authored_guidance` as a design hypothesis. Check source scope, limitations and countercases. Keep research, standards, practitioner hypotheses and personal guidance distinct. Verified-only search requires registered claim links. An empty result describes this library alone.
3. For substantial decisions, compare two genuinely different compositions or flows with the same content. Choose using the task and constraints. Check asset availability and usage rights. Implement a working artifact including realistic states. See [design execution](references/design-execution.md).
4. Render at desktop and mobile sizes. Open the captures and inspect hierarchy, type, spacing, repetition, contrast, cropping and continuity. Exercise keyboard navigation, focus, errors and task completion. Revise observed failures, recapture and verify. Mark unrun checks as untested.
5. Deliver the artifact with the decisions, sources actually used, checks performed and remaining risks. Automated checks alone cannot establish visual quality, accessibility compliance or user success.

## Choose the relevant check

- **Vague feedback** — Preserve the user's words in the search. Treat interpretations as hypotheses. Test them against the screen or gesture and clarify only consequential ambiguity. See [feedback and examples](references/feedback.md).
- **Returning to work** — Edit, leave, return and save. Check draft, selection, filters, scroll anchor and focus independently. Adapt [the return scenario](assets/templates/return-state.example.json).
- **Motion** — Compare drag resistance, release velocity, damping and re-grab continuity. Try slow and fast gestures, cancellation, keyboard and reduced motion. For trusted local HTML use `de qa page.html --mode motion --target '#handle' --out PATH`.
- **Art direction** — Separate visible relationships from inferred intent. Compare subject scale, edges, empty space, visual weight and mobile crops side by side. Use [the reference brief](assets/templates/reference-brief.example.json).
- **Korean and typography** — Check tone, protected terminology, mixed scripts, wrapping and truncation in the rendered UI. See [writing and layout](references/typography-writing.md).
- **Screen review** — Use `de qa page.html --mode visual --out PATH` with Playwright and Chromium. Follow [visual critique](references/visual-critique.md) and [task validation](references/ux-validation.md).

## Keep evidence and authority separate

Read only the guide needed for the task.

- [Personal guidance](references/personal-knowledge.md) — Check `de context --conflicts --json`. Consider session, project and user scope in that order. Draft only on request. Obtain explicit approval before activating saved preferences. Keep personal data local.
- [Evidence policy](knowledge/VERIFICATION-POLICY.md) — Keep source documents and review excerpts private. Require human review of evidence and interpretation before registration, and explicit confirmation for governance changes. Never invent citations or promote preferences into research. External providers are off by default. Require explicit consent before any transfer.
- [Provenance and actions](references/provenance-and-actions.md) — Check applicability and verify the chosen action on the actual interface. Record the installation when attributing results. Operator reports alone cannot prove invocation.
- [Controlled evaluation](references/design-evaluation.md) — Only when measuring impact, use matched trials, actual mobile and desktop captures and independent human reviews. Share only blind packets. Preserve missing pairs, negative outcomes and `NO_OBSERVATIONS` when unrated.
