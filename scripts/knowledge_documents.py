"""Discover authored Markdown guidance alongside the reviewed catalog, without writes."""
import json
from pathlib import Path
import re
import unicodedata


def document_paths(root):
    folder = Path(root) / "knowledge/cards"
    if folder.is_symlink() or folder.parent.is_symlink():
        raise ValueError("knowledge/cards must be a directory inside the skill, not a link")
    return sorted(folder.glob("*.md"))


def _queries(text):
    section = re.search(r"^## (?:검색어|Queries)[ \t]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not section:
        return []
    return [line[2:].strip() for line in section[1].splitlines()
            if line.startswith("- ") and line[2:].strip()]


def records(root, errors=None):
    """Existing metadata wins. Extra documents can never assign evidence or source IDs."""
    root = Path(root)
    entries = json.loads((root / "knowledge/catalog.json").read_text(encoding="utf-8"))["records"]
    registered = {row["path"]: row for row in entries}
    ids = {row["id"].casefold() for row in entries}
    for path in document_paths(root):
        relative = path.relative_to(root).as_posix()
        try:
            if path.is_symlink() or not path.is_file():
                raise ValueError("expected a regular file")
            text = path.read_text(encoding="utf-8-sig")
            queries = _queries(text)
            if relative in registered:
                if queries:
                    registered[relative].setdefault("queries", []).extend(queries)
                continue
            slug = unicodedata.normalize("NFC", path.stem)
            if not re.fullmatch(r"[\w-]{1,100}", slug):
                raise ValueError("use letters, digits, hyphens or underscores for the file name")
            ident = "DOC-" + slug
            if ident.casefold() in ids:
                raise ValueError("duplicate document ID")
            heading = re.match(r"# ([^\n]+)", text)
            content = re.search(r"^## (?:내용|Guidance)[ \t]*\n(.+)", text, re.M | re.S)
            if not (heading and heading[1].strip() and queries and content and content[1].strip()):
                raise ValueError("expected # Title, ## 검색어 (Queries) with a - bullet, and ## 내용 (Guidance)")
            if re.search(r"^\*\*(?:Verified claim IDs?|Source IDs?|Verification level):", text, re.I | re.M):
                raise ValueError("use the evidence review workflow for verification metadata")
            ids.add(ident.casefold())
            entries.append({"id": ident, "path": relative, "title": heading[1].strip(),
                            "kind": "GUIDANCE", "queries": queries, "source_ids": []})
        except (ValueError, OSError) as exc:
            if errors is None:
                raise ValueError(f"{relative}: {exc}") from exc
            errors.append(f"{relative}: {exc}")
    return entries
