"""Build portable and Codex marketplace ZIPs from the same Git checkout, offline."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
NAME = "design-engineering"

sys.path.insert(0, str(ROOT / "scripts"))
from check_publication import read_public, resource_names

PLUGIN_FILES = ("setup.py", "MANIFEST.in", "config.example.json",
                "requirements-optional.txt", "design_engineering/*.py")


def json_bytes(data):
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()


def plugin_files(root):
    metadata = json.loads(read_public(root, ".claude-plugin/plugin.json"))
    manifest = {"$schema": SCHEMA}
    for key in ("name", "version", "description", "author", "repository"):
        manifest[key] = metadata[key]
    if manifest["name"] != NAME:
        raise ValueError("The plugin name must match the skill directory")
    yield "plugin.json", json_bytes(manifest)

    if not (root / ".git").exists():
        raise ValueError("Build from the Design Engineering Git checkout")
    for relative in resource_names(root, PLUGIN_FILES):
        yield f"skills/{NAME}/{relative}", read_public(root, relative)


def write_zip(output, files):
    with TemporaryDirectory(dir=output.parent) as tmp:
        archive = Path(tmp) / output.name
        with ZipFile(archive, "w") as bundle:
            for name, content in files.items():
                # Fixed timestamps and permissions keep repeated builds identical.
                entry = ZipInfo(name)
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                bundle.writestr(entry, content, compress_type=ZIP_DEFLATED)
        archive.replace(output)


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    plugin = dict(plugin_files(ROOT))
    write_zip(out / f"{NAME}.zip", plugin)

    # Marketplace discovery belongs outside the portable plugin.
    marketplace = {
        "name": f"{NAME}-local",
        "plugins": [{
            "name": NAME,
            "source": {"source": "local", "path": f"./plugins/{NAME}"},
            "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
            "category": "Design",
        }],
    }
    files = {f"plugins/{NAME}/{path}": data for path, data in plugin.items()}
    files[".agents/plugins/marketplace.json"] = json_bytes(marketplace)
    write_zip(out / f"{NAME}-codex.zip", files)


if __name__ == "__main__":
    build(ROOT / "dist")
