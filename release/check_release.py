"""Fail-closed release checks; a recorded review is not legal clearance by itself."""
import argparse
from email.parser import BytesParser
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent.parent
REQUIRED_RIGHTS = {"original_code", "docx_equation", "latextomathtype",
                   "native_shell", "object_xml", "dependencies", "distribution"}
PACKAGE_FILES = {"__init__.py", "__main__.py", "cli.py", "engine.py",
                 "assets/native_shell.bin", "assets/object.xml"}
WHEEL_META = {"METADATA", "WHEEL", "RECORD", "entry_points.txt", "top_level.txt"}
EGG_META = {"PKG-INFO", "SOURCES.txt", "dependency_links.txt", "entry_points.txt",
            "requires.txt", "top_level.txt"}
SOURCE_FILES = PACKAGE_FILES | {"README.md", "README.zh-CN.md",
    "THIRD_PARTY_NOTICES.md", "LICENSE_STATUS.md", "CHANGELOG.md",
    "pyproject.toml", "MANIFEST.in"}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def safe_name(name):
    p = PurePosixPath(name)
    require(not p.is_absolute() and ".." not in p.parts and "\\" not in name
            and p.as_posix() == name, f"Unsafe archive path: {name}")
    return p

def load_approval(root=ROOT):
    return json.loads((root / "release/APPROVAL.json").read_text(encoding="utf-8"))

def check_rights(record, root=ROOT):
    require(record.get("schema_version") == 1, "Unknown approval schema")
    require(record.get("project") == "academic-mathtype-engine", "Unexpected project")
    rights = record.get("rights", {})
    require(set(rights) == REQUIRED_RIGHTS, "Incomplete rights register")
    pending = [k for k, v in rights.items()
               if v.get("status") != "CLEARED" or not v.get("evidence")
               or not all(isinstance(x, str) and x.strip() for x in v["evidence"])]
    require(not pending, "Rights unresolved: " + ", ".join(sorted(pending)))
    require(record.get("status") == "APPROVED", "Release not approved")
    require(record.get("reviewer") and record.get("reviewed_on")
            and record.get("license_expression"), "Missing owner review/license")
    files = record.get("approved_files", {})
    require(SOURCE_FILES <= set(files), "Incomplete approved source file inventory")
    require(any(Path(n).name.startswith("LICENSE") and n != "LICENSE_STATUS.md"
                for n in files), "Missing license text")
    for name, sha in files.items():
        safe_name(name)
        require(re.fullmatch(r"[a-f0-9]{64}", sha), "Invalid digest: " + name)
        path = root / name
        require(path.is_file() and path.resolve().is_relative_to(root.resolve())
                and digest(path.read_bytes()) == sha, "Approved file changed: " + name)
    return files

def read_archive(path):
    files = {}
    def add(name, data):
        safe_name(name)
        require(name not in files, "Duplicate member: " + name)
        files[name] = data
    if path.suffix == ".whl":
        with ZipFile(path) as z:
            for info in z.infolist():
                if not info.is_dir():
                    require((info.external_attr >> 16) & 0o170000 != 0o120000,
                            "Symlink in wheel")
                    add(info.filename, z.read(info))
    else:
        with tarfile.open(path, "r:gz") as t:
            for member in t:
                if member.isdir():
                    continue
                require(member.isfile(), "Nonregular sdist member")
                add(member.name, t.extractfile(member).read())
    return files

def check_metadata(data, record):
    msg = BytesParser().parsebytes(data)
    require(msg.get("Name") == record["project"], "Wrong package name")
    require(msg.get("Version") == record["version"], "Wrong package version")
    require(msg.get("License-Expression") == record["license_expression"],
            "Missing or mismatched SPDX license expression")

def check_archive(path, record, approved):
    files = read_archive(path)
    seen = set()
    metadata = 0
    stem = "academic_mathtype_engine-" + record["version"]
    for name, data in files.items():
        parts = safe_name(name).parts
        head, tail = parts[0], "/".join(parts[1:])
        if path.suffix == ".whl":
            if head == "academic_mathtype":
                source = tail
                require(source in PACKAGE_FILES, "Unexpected package module: " + name)
            elif head == stem + ".dist-info":
                if tail == "METADATA":
                    check_metadata(data, record)
                    metadata += 1
                    continue
                if tail in WHEEL_META:
                    continue
                require(tail.startswith("licenses/"), "Unexpected wheel metadata: " + name)
                source = tail[len("licenses/"):]
            else:
                raise ValueError("Unexpected wheel path: " + name)
        else:
            require(head == stem, "Unexpected sdist root: " + head)
            if tail == "PKG-INFO":
                check_metadata(data, record)
                metadata += 1
                continue
            if tail == "setup.cfg" and tail not in approved:
                # Setuptools-generated configuration only: disallow arbitrary sections.
                require(data.strip() in {b"[egg_info]\ntag_build =\ntag_date = 0",
                        b"[egg_info]\ntag_build = \ntag_date = 0"},
                        "Unexpected generated setup.cfg")
                continue
            if tail.startswith("academic_mathtype_engine.egg-info/"):
                require(tail.split("/", 1)[1] in EGG_META, "Unexpected egg metadata")
                continue
            source = tail
        require(source in approved, "Unapproved member: " + name)
        require(digest(data) == approved[source], "Member bytes differ: " + name)
        seen.add(source)
    mandatory = PACKAGE_FILES if path.suffix == ".whl" else SOURCE_FILES
    require(mandatory <= seen and metadata == 1, "Missing required payload or metadata")
    require(any(Path(n).name.startswith("LICENSE") and n != "LICENSE_STATUS.md"
                for n in seen), "License absent from archive")
    return {name: digest(data) for name, data in sorted(files.items())}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["rights", "inventory", "verify"])
    parser.add_argument("--dist", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    try:
        record = load_approval()
        if args.command == "rights":
            check_rights(record)
            print("Recorded rights review and approved source hashes match.")
            return 0
        paths = sorted(args.dist.glob("*"))
        require(len(paths) == 2 and sum(p.suffix == ".whl" for p in paths) == 1
                and sum(p.name.endswith(".tar.gz") for p in paths) == 1,
                "Expected exactly one wheel and one sdist")
        approved = check_rights(record) if args.command == "verify" else None
        report = {}
        for path in paths:
            members = (check_archive(path, record, approved) if approved is not None
                       else {k: digest(v) for k, v in sorted(read_archive(path).items())})
            report[path.name] = {"sha256": digest(path.read_bytes()), "members": members}
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print("RELEASE BLOCKED: " + str(exc), file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
