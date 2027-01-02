"""Build the offline bundle from the same public resources as the plugins."""
from pathlib import Path
import shutil
import sys

from setuptools import setup
from setuptools.command.build_py import build_py as _build_py
from setuptools.command.egg_info import egg_info as _egg_info

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))
from check_publication import read_public, resource_names, runtime_names


class BundleSkillResources(_build_py):
    def run(self):
        super().run()
        dest = Path(self.build_lib) / "design_engineering" / "_bundled"
        # Retired files from an earlier build must never leak into a new wheel.
        if dest.is_dir():
            shutil.rmtree(dest)
        for name in runtime_names(ROOT):
            data = read_public(ROOT, name)
            target = dest / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)


class PublicManifest(_egg_info):
    def find_sources(self):
        super().find_sources()
        # Filter before sdist copies SOURCES.txt, which otherwise discloses
        # filenames even when the corresponding files are left out.
        public = set(resource_names(ROOT))
        dirs = {Path(name).parts[0] for name in public if "/" in name}
        selected = []
        for file in self.filelist.files:
            name = Path(file).as_posix()
            if Path(name).parts[0] in dirs and name not in public:
                continue
            if not name.startswith(Path(self.egg_info).as_posix() + "/"):
                read_public(ROOT, name)
            selected.append(file)
        self.filelist.files = selected
        manifest = Path(self.egg_info) / "SOURCES.txt"
        self.write_file("public manifest", str(manifest),
                        "".join(Path(f).as_posix() + "\n" for f in selected))


setup(cmdclass={"build_py": BundleSkillResources, "egg_info": PublicManifest})
