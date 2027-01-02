"""Check staged files and distribution inputs for private research material."""
import argparse
import json
from pathlib import Path, PurePosixPath
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
NOTICES = ("LICENSE", "LICENSES/MIT.txt", "LICENSES/CC-BY-4.0.txt",
           "assets/integrations/SOURCES.md")
RESOURCE_GLOBS = (
    *NOTICES, "SKILL.md", "README.md", "CONTRIBUTING.md", "pyproject.toml",
    "scripts/*.py", "knowledge/*.json", "knowledge/*.md", "knowledge/cards/*.md",
    "knowledge/methods/*.json", "assets/templates/*.md", "assets/templates/*.json", "assets/templates/*.html",
    "references/*.md", "docs/*.md", "config.example.json", "requirements-optional.txt", "assets/**/*.svg", "assets/*.webp",
)
PRIVATE_FIELDS = {"evidence_quote", "evidence_excerpt", "quote_verified", "source_path",
                  "raw_text", "source_text", "full_text", "document_text"}


def check_content(name, data):
    """Reject known artifacts. Never echo source text into CI logs."""
    path = PurePosixPath(name.lower())
    if (path.name.endswith((".review.json", ".pdf", ".epub", ".docx", ".sqlite"))
            or set(path.parts) & {".local", ".design-engineering", "papers"}
            or data.lstrip().startswith(b"%PDF-")):
        raise ValueError(f"{name}: private review or source document")
    if path.suffix == ".json":
        def inspect_fields(record):
            if PRIVATE_FIELDS.intersection(key.casefold() for key in record):
                raise ValueError(f"{name}: private review fields")
            return record
        json.loads(data, object_hook=inspect_fields)
    if path.suffix == ".md" and path.parts[:2] == ("knowledge", "cards"):
        if re.search(r"^\s*(?:>|<blockquote\b|#+\s*evidence excerpt\b)",
                     data.decode("utf-8"), re.I | re.M):
            raise ValueError(f"{name}: keep quotations in the local review")


def read_public(root, name):
    path = root / name
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"{name}: expected a regular file in the checkout")
    data = path.read_bytes()
    check_content(name, data)
    return data


def tracked(root):
    paths = subprocess.check_output(["git", "ls-files", "-z"], cwd=root)
    return set(paths.decode("utf-8").rstrip("\0").split("\0")) - {""}


def resource_names(root, extra=()):
    """Use tracked files in a checkout. Source archives have no Git metadata."""
    allowed = tracked(root) if (root / ".git").exists() else None
    names = {file.relative_to(root).as_posix() for pattern in (*RESOURCE_GLOBS, *extra)
             for file in root.glob(pattern) if file.is_file()}
    if allowed is not None:
        names.intersection_update(allowed)
    required = {*NOTICES, "SKILL.md", "README.md", "pyproject.toml",
                "knowledge/catalog.json", "knowledge/sources.json", "scripts/de.py"}
    if missing := required - names:
        raise ValueError(f"Missing public resources: {sorted(missing)}")
    return sorted(names)


def runtime_names(root, extra=()):
    """Keep the same usable skill in the wheel and both plugin archives."""
    development = {
        "knowledge/README.md",
        "scripts/build_plugin.py", "scripts/check_publication.py",
        "scripts/knowledge_scale_benchmark.py", "scripts/retrieval_evaluation.py",
    }
    for name in resource_names(root, extra):
        if name in development:
            continue
        if (name in NOTICES or name in {"SKILL.md", "pyproject.toml", "config.example.json",
                                        "requirements-optional.txt"}
                or name.startswith(("scripts/", "knowledge/", "references/", "assets/templates/",
                                    "design_engineering/"))):
            yield name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staged", action="store_true", help="Check only changes in the Git index.")
    args = parser.parse_args()
    if args.staged:
        changed = subprocess.check_output(
            ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMRT", "-z"], cwd=ROOT)
        names = changed.decode("utf-8").split("\0")[:-1]
    else:
        names = sorted(tracked(ROOT))
    errors = []
    for name in names:
        try:
            if args.staged:
                # Working files may have been edited after staging.
                check_content(name, subprocess.check_output(["git", "show", ":" + name], cwd=ROOT))
            else:
                read_public(ROOT, name)
        except ValueError as exc:
            errors.append(str(exc))
    if errors:
        parser.exit(1, "\n".join(errors) + "\n")
    print(f"Publication check passed for {len(names)} files.")


if __name__ == "__main__":
    main()
