"""Inventory an unpublished candidate without creating or altering release approval."""
import json
from pathlib import Path
from check_release import ROOT, SOURCE_FILES, check_archive, check_rights, load_approval, source_hashes
import tomllib

project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
assert project["version"] == "1.1.0.dev0"
try:
    check_rights(load_approval())
except ValueError as exc:
    assert "Approved file changed" in str(exc), str(exc)
else:
    raise RuntimeError("Frozen release approval unexpectedly accepted modified sources")
inventory = source_hashes(ROOT, SOURCE_FILES | {"LICENSE"})
archives = sorted((ROOT / "dist").iterdir())
assert len(archives) == 2
assert sum(path.suffix == ".whl" for path in archives) == 1
record = {"project": project["name"], "version": project["version"], "license_expression": "Apache-2.0"}
print(json.dumps({
    "status": "DEVELOPMENT_PACKAGE_CHECKED",
    "publication_approved": False,
    "desktop": "NOT_RUN",
    "source_inventory": inventory,
    "archive_inventory": {path.name: check_archive(path, record, inventory) for path in archives}
}, indent=2))
