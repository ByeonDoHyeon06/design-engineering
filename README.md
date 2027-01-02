<h1 align="center">
  <picture>
    <source media="(max-width: 640px)" srcset="assets/readme/mobile/hero-system.svg" />
    <img src="assets/readme/desktop/hero-system.svg" width="100%" alt="Design Engineering" />
  </picture>
</h1>

<p align="center">
  <a href="docs/README.ko.md">한국어</a>
  &nbsp; / &nbsp;
  <a href="#getting-started">Install</a> · <a href="#worked-example">Example</a> · <a href="#documentation">Docs</a>
</p>

## Overview

**Design Engineering** is a skill for coding agents. It helps your agent find relevant research, compare layouts using your actual content, then build and check the interface in a browser.

> **Try asking**<br>
> “On mobile, the title ‘서울 Design Week’ gets cut off. Compare two ways to wrap it, implement one, and show me the result at 320 and 390 px. Keep the event name intact.”

## Getting started

Choose one method per client. Install the full skill folder for offline search. The tools require **Python 3.10+**.

<details>
<summary><img src="assets/integrations/codex.svg" width="18" height="18" alt="" /> &nbsp;<strong>Codex</strong> · Project skill</summary>

Run from your project root.

```bash
mkdir -p .agents/skills
git clone https://github.com/ByunDoHyun06/design-engineering.git .agents/skills/design-engineering
python .agents/skills/design-engineering/scripts/de.py check --smoke
```

Prefer a local marketplace? Use the Codex ZIP under **Agent Plugins** below.

</details>

<details>
<summary><img src="assets/integrations/claude.svg" width="18" height="18" alt="" /> &nbsp;<strong>Claude Code</strong> · Marketplace</summary>

Run these commands inside Claude Code.

```text
/plugin marketplace add ByunDoHyun06/design-engineering
/plugin install design-engineering@design-engineering-marketplace
```

</details>

<details>
<summary><strong>Agent Plugins</strong> · ZIP packages</summary>

Download the `design-engineering-plugins` artifact from a successful [GitHub Actions run](https://github.com/ByunDoHyun06/design-engineering/actions/workflows/validate.yml) and unpack it. To build both ZIPs yourself, run `python scripts/build_plugin.py` from a Git checkout and look in `dist/`.

**Portable plugin** · Extract `design-engineering.zip` to a dedicated directory. Load the folder containing `plugin.json` in a client that supports [Agent Plugins 1.1.0](https://agent-plugins.org/specification). Check the installation from that folder.

```bash
python skills/design-engineering/scripts/de.py check --smoke
```

On clients that enable portable hooks and have `python3` available, a successful HTML edit can trigger a local check for duplicate IDs and missing fragment targets. The hook returns counts only. It never launches a browser or sends page content over the network.

**Codex CLI** · This archive uses the 1.0.0 manifest for compatibility with Codex CLI 0.172.0. It includes the same skill without the automatic hook. Extract `design-engineering-codex.zip` into a separate folder. Keep it as your local marketplace and run these commands inside it.

```bash
codex plugin marketplace add .
codex plugin add design-engineering@design-engineering-local
```

</details>

<details>
<summary><strong>Python CLI</strong> · Local commands</summary>

From a checkout of this repository, install the CLI in your virtual environment.

```bash
python -m pip install -e .
de check --smoke
```

For a managed installation, substitute `python /path/to/design-engineering/scripts/de.py` for `de`. Run from the project you want to work on so the CLI reads its local preferences.

</details>

## Worked example

### Where should the title wrap?

Can the title break between the city and the event name? If it can, compare that break with a smaller single line. Check whether the date still stands out and the ticket link stays visible.

<picture>
  <source media="(max-width: 640px)" srcset="assets/readme/mobile/validation-study.svg" />
  <img src="assets/readme/desktop/validation-study.svg" width="100%" alt="Illustration of a clipped 서울 Design Week title and a two-line alternative with 서울 above Design Week." />
</picture>

*Layout study for an example event. Test the changes on your own page.*

**1. Look up the constraint.** With the [CLI installed](#getting-started), search for the specific typography question.

```bash
de search "How should mixed Korean and Latin headings wrap?" --actions
```

This query returns [K16 · Hangul typography](knowledge/cards/K16-hangul-typography.md). It covers punctuation and line breaks in mixed scripts. Its W3C source is a draft. The choice of where to break this title still depends on the content.

**2. Check the result.** With Playwright and Chromium installed, capture your page. Replace `index.html` with your file. After editing it, repeat the command with `--out review-after`.

```bash
de qa index.html --mode visual --out review-before
```

Open the screenshots at **320, 390 and 1440 px**. Read the full title, check the date, and reach the ticket link with the keyboard in the browser. Record any remaining issues in `critique.json`. [Visual review guide →](references/visual-critique.md)

<details>
<summary><strong>How the agent compares design options</strong></summary>

<picture>
  <source media="(max-width: 640px)" srcset="assets/readme/mobile/process-loop.svg" />
  <img src="assets/readme/desktop/process-loop.svg" width="100%" alt="Frame the task, research the question, compare options, build the interface, check it and revise." />
</picture>

Give the agent real content and a task the reader should be able to finish. Ask it to explain which alternatives it considered, what each would cost, and what it observed after making the change. [Design execution guide →](references/design-execution.md)

</details>

<details>
<summary><strong>How to save a project preference</strong></summary>

<picture>
  <source media="(max-width: 640px)" srcset="assets/readme/mobile/knowledge-context.svg" />
  <img src="assets/readme/desktop/knowledge-context.svg" width="100%" alt="Research carries source limits. Reviewed preferences apply within a user, project or session scope." />
</picture>

Core research and personal guidance are listed separately. A project preference starts as a local draft.

```bash
de add "Keep event names intact in headings" --scope project
de review --list
```

Review the draft first. If you approve it, replace `DRAFT_PATH` with the listed path and run `de review DRAFT_PATH --approve --reviewer owner`. Inspect active guidance with `de context --conflicts`. [Personal knowledge guide →](references/personal-knowledge.md)

</details>

<details>
<summary><strong>More CLI commands</strong></summary>

- `de search "mixed-script headings" --explain` shows evidence coverage and gaps in the library.
- `de provenance inspect --json` checks which installation you are using before an evaluation.
- `de knowledge list` shows approved guidance. Use `de knowledge edit` to draft a change and `de knowledge archive` to retire an entry.

</details>

## Add a document

Copy [this example](knowledge/cards/batch-retry.md) to a new file in `knowledge/cards/`. Edit the title, example queries and guidance. Run `de check`. The next search picks it up automatically. Original guidance remains separate from reviewed evidence. See [the format](docs/knowledge-management.md#add-one-document) and [optional local semantic search](docs/knowledge-management.md#optional-semantic-search).

## Documentation

| I want to… | Guides |
| --- | --- |
| Design with real copy | [Typography and writing](references/typography-writing.md) · [Design planning](references/design-execution.md) |
| Interpret feedback | [State restoration, gesture motion and art direction](references/feedback.md) · [Interactive example](assets/templates/motion.example.html) |
| Verify a change | [Visual review](references/visual-critique.md) · [Task scenarios](references/ux-validation.md) · [Blind comparisons](references/design-evaluation.md) |
| Trace a suggestion | [Sources and actions](references/provenance-and-actions.md) · [Evidence policy](knowledge/VERIFICATION-POLICY.md) |
| Manage knowledge | [CLI and preferences](references/personal-knowledge.md) · [Research library](docs/knowledge-management.md) |
| Contribute | [Architecture](docs/architecture.md) · [Contribution guide](CONTRIBUTING.md) |

## Licensing

[MIT](LICENSES/MIT.txt) covers code and executable examples. [CC BY 4.0](LICENSES/CC-BY-4.0.txt) covers original documentation, Knowledge annotations and instructional diagrams. See [license scope](LICENSE) and [logo and icon credits](assets/integrations/SOURCES.md). Cited works retain their own terms.

<p align="center">
  <img src="assets/design-engineering-mark.webp" width="46" height="46" alt="" /><br>
  <a href="#overview">Back to overview ↑</a>
</p>
