"""Create a root-overlay source ZIP; exclude local attempts, builds and secrets."""
import hashlib
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ALLOWED_DIRS = {"inkui", "content", "examples", "schemas", "docs", "tests", "tools", "scripts", ".github"}
ALLOWED_ROOT = {"README.md", "AGENTS.md", "NOTICE.md", "CHANGELOG.md", "pyproject.toml", ".gitignore", ".gitattributes", "START-INKUI.bat"}


def package():
    target = ROOT / "dist/Inkuisite_0.1.0.zip"
    target.parent.mkdir(exist_ok=True)
    paths = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        rel = path.relative_to(ROOT)
        if "__pycache__" in rel.parts or path.suffix in {".pyc", ".sqlite3"}:
            continue
        if (len(rel.parts) == 1 and rel.name in ALLOWED_ROOT) or (len(rel.parts) > 1 and rel.parts[0] in ALLOWED_DIRS):
            paths.append((path, rel.as_posix()))
    manifest = []
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path, rel in paths:
            raw = path.read_bytes()
            # Fixed archive timestamps make package bytes reproducible.
            entry = zipfile.ZipInfo(rel, (2026, 10, 9, 20, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, raw)
            manifest.append(hashlib.sha256(raw).hexdigest() + "  " + rel)
        entry = zipfile.ZipInfo("MANIFEST.sha256", (2026, 10, 9, 20, 0, 0))
        entry.compress_type = zipfile.ZIP_DEFLATED
        archive.writestr(entry, "\n".join(manifest) + "\n")
    with zipfile.ZipFile(target) as archive:
        assert archive.testzip() is None
        assert len(archive.namelist()) == len(paths) + 1
    print(f"{target}\n{len(paths) + 1} fichiers · {target.stat().st_size} octets · ZIP vérifié")
    return target


if __name__ == "__main__":
    package()
