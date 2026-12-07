"""Audit both distributions locally. Public release also requires owner evidence."""
import argparse
import base64
import csv
from datetime import date
from email.parser import BytesParser
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parent.parent
# Only the three physically excluded categories can be inapplicable.
EXCLUDED = {"native_shell", "object_xml", "local_profile"}
REVIEWED = {"upstream_expression", "format_and_dependencies"}
OWNER_DECISIONS = {"original_code", "distribution"}
APACHE_SHA256 = "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"
PACKAGE_FILES = {f"src/academic_mathtype/{name}.py" for name in (
    "__init__", "__main__", "cli", "formula", "records", "compound", "native",
    "document", "opc", "prefix",
)}
DESKTOP_INPUT = "validation/independent.json"
NOTICES = {"THIRD_PARTY_NOTICES.md", "LICENSE_STATUS.md"}
SOURCE_FILES = PACKAGE_FILES | NOTICES | {
    "README.md", "README.zh-CN.md", "CHANGELOG.md", "pyproject.toml", "MANIFEST.in",
}
WHEEL_META = {"METADATA", "WHEEL", "RECORD", "entry_points.txt", "top_level.txt"}
EGG_META = {"PKG-INFO", "SOURCES.txt", "dependency_links.txt", "entry_points.txt",
            "requires.txt", "top_level.txt"}
CLI_SPEC = "[console_scripts]\nacademic-mathtype = academic_mathtype.cli:main"
MAX_MEMBERS = 200
MAX_BYTES = 16 * 1024 * 1024


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def safe_name(name):
    p = PurePosixPath(name)
    require(name and not p.is_absolute() and ".." not in p.parts and "\\" not in name
            and ":" not in name and p.as_posix() == name, f"Unsafe archive path: {name}")
    return p


def load_approval(root=ROOT, version=None):
    if version is None:
        try:
            import tomllib
        except ImportError:
            import tomli as tomllib
        with (root / "pyproject.toml").open("rb") as stream:
            version = tomllib.load(stream)["project"]["version"]
    filename = {"1.0.0": "APPROVAL.json", "1.1.0.dev0": "APPROVAL.json",
                "1.1.0": "APPROVAL_1_1_0.json"}.get(version)
    require(filename is not None, "No approval record for version " + str(version))
    return json.loads((root / "release" / filename).read_text(encoding="utf-8"))


def source_hashes(root, names):
    output = {}
    for name in sorted(names):
        path = root / name
        require(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root.resolve()),
                "Missing or redirected source file: " + name)
        output[name] = digest(path.read_bytes())
    return output


def runtime_digest(files):
    rows = [f"{files[name]}  {name}\n" for name in sorted(PACKAGE_FILES)]
    return digest("".join(rows).encode("ascii"))


def has_evidence(item):
    refs = item.get("evidence")
    return isinstance(refs, list) and bool(refs) and all(isinstance(ref, str) and ref.strip() for ref in refs)


def check_scope(record):
    require((record.get("schema_version"), record.get("version")) in {(3, "1.0.0"), (4, "1.1.0")},
            "Unknown approval schema/version")
    require(record.get("project") == "academic-mathtype-engine", "Unexpected project")
    rights = record.get("rights", {})
    require(set(rights) == EXCLUDED | REVIEWED | OWNER_DECISIONS, "Incomplete rights register")
    for key, item in rights.items():
        require(item.get("scope") and item.get("conclusion") and has_evidence(item),
                "Missing review evidence: " + key)
        if key in EXCLUDED:
            require(item.get("status") == "NOT_APPLICABLE", "Exclusion not substantiated: " + key)
        elif key in REVIEWED:
            require(item.get("status") == "REVIEWED", "Missing technical review: " + key)
        else:
            require(item.get("status") in ("PENDING", "CLEARED"), "Invalid owner decision: " + key)


def check_desktop(record, files, root):
    desktop = record.get("desktop", {})
    if record["version"] == "1.1.0":
        require(desktop.get("status") == "MAINTAINER_REPORTED_NOTATION_AND_PARALLEL_DISPLAY"
                and desktop.get("feedback") and has_evidence(desktop)
                and desktop.get("source_files_sha256") == runtime_digest(files)
                and desktop.get("corpus_sha256") == digest((root / "validation/v110_notation.json").read_bytes())
                and desktop.get("corpus_sha256") == "60e529c87dfc41c95175e6ed092bc643b138b97db73dc8488c2cd78bf75f5cd1"
                and desktop.get("legacy_corpus_sha256") == digest((root / DESKTOP_INPUT).read_bytes())
                and desktop.get("legacy_corpus_sha256") == "4c6f98138729ee79134eea53e48f0ad12ec879c0deeb59a73dec64fabbcd06fc"
                and desktop.get("accepted_14_docx_sha256") == "c5879206a358debfccb0d1b40e76caae1a4697c2358fdf3ffd777b977c82f4f2"
                and desktop.get("parallel_probe_sha256") == "8cdd4d9e76f439f93efc29ed7b58d10c57feb1955a76818664499eba4ea1d7e4"
                and desktop.get("parallel_c_ole_sha256") == "399a33abedec2a13f4ad54ff54e20e9ac21598c260c0daf8cfa2632b94ef5d9e"
                and desktop.get("legacy_parts_sha256") == "e85cc8f60ccfebf943f10f90f4782908d4067a36eeae33efb2b22eb23f042d26"
                and desktop.get("notation_14_parts_sha256") == "b10af037ffc85b1f5c8c6d8bfd71727dd22451aac15d6f4495032ba47c99c531"
                and desktop.get("notation_17_parts_sha256") == "06a8e2899bfd9f6dcd5a2111ca68bbedf03363591f714e47ea57d2218a2cf14a",
                "Missing desktop acceptance or equivalence for 1.1.0")
        # Only a version constant may differ from the tested candidate runtime.
        candidate = dict(files)
        init = "src/academic_mathtype/__init__.py"
        data = (root / init).read_bytes()
        require(data.count(b'__version__ = "1.1.0"') == 1, "Unexpected 1.1.0 version constant")
        candidate[init] = digest(data.replace(b'__version__ = "1.1.0"', b'__version__ = "1.1.0.dev0"'))
        require(runtime_digest(candidate) == desktop.get("candidate_runtime_sha256")
                == "8df275b54f5bc1a70f5356c6913111b3d72b674c51f02f823b4643f7dd3c4b01",
                "Release runtime differs from tested candidate")
        return
    require(desktop.get("status") == "MAINTAINER_REPORTED_WORD_ACCEPTANCE"
            and desktop.get("feedback") and has_evidence(desktop)
            and desktop.get("accepted_docx_sha256") ==
            "bec9b50ad1aea5a47e3f7f7e120654d9b98d0117003a456085c84b9800ef9d3b"
            and desktop.get("sorted_part_digest") ==
            "e85cc8f60ccfebf943f10f90f4782908d4067a36eeae33efb2b22eb23f042d26"
            and desktop.get("source_files_sha256") == runtime_digest(files)
            and desktop.get("corpus_sha256") == digest((root / DESKTOP_INPUT).read_bytes()),
            "Missing desktop acceptance or equivalence for this runtime/corpus")


def check_v110_outputs(record, legacy_docx, notation_docx):
    """Rebuild evidence using the release wheel; no approval is synthesized."""
    require(record["version"] == "1.1.0", "Only the 1.1.0 evidence format is supported")
    desktop = record["desktop"]
    def inventory(path):
        with ZipFile(path) as archive:
            names = archive.namelist()
            require(len(names) == len(set(names)), "Duplicate OPC parts")
            return {name: digest(archive.read(name)) for name in names}
    def fingerprint(parts):
        return digest("".join(f"{parts[name]}  {name}\n" for name in sorted(parts)).encode("ascii"))
    legacy = inventory(legacy_docx)
    notation = inventory(notation_docx)
    parts = {name: value for name, value in notation.items()
             if name.startswith(("word/embeddings/", "word/media/"))}
    expected = {f"word/embeddings/formula{i}.bin" for i in range(1, 18)} | {
        f"word/media/formula{i}.png" for i in range(1, 18)}
    require(len(legacy) == 227 and fingerprint(legacy) == desktop["legacy_parts_sha256"],
            "Legacy accepted document changed")
    require(set(parts) == expected and fingerprint(parts) == desktop["notation_17_parts_sha256"],
            "Notation candidate object or preview differs")
    fourteen = {name: value for name, value in parts.items()
                if int(name.split("formula")[1].split(".")[0]) <= 14}
    require(fingerprint(fourteen) == desktop["notation_14_parts_sha256"],
            "Previously accepted 14 equation parts differ")
    require(parts["word/embeddings/formula15.bin"] == desktop["parallel_c_ole_sha256"],
            "Native parallel object differs from accepted C")
    return {"legacy_parts": 227, "notation_objects": 17, "accepted_14_parts": 28,
            "parallel_c_equal": True, "desktop_edit_save": "NOT_SEPARATELY_REPORTED"}


def check_rights(record, root=ROOT):
    check_scope(record)
    for key in sorted(OWNER_DECISIONS):
        item = record["rights"][key]
        require(item["status"] == "CLEARED" and item.get("confirmed_by") and item.get("decision_ref"),
                "Owner confirmation required: " + key)
    require(record.get("status") == "APPROVED" and record.get("reviewer") and record.get("reviewed_on"),
            "Missing final owner approval")
    date.fromisoformat(record["reviewed_on"])
    require(record.get("license_expression") == "Apache-2.0", "Missing approved Apache-2.0 selection")
    files = record.get("approved_files", {})
    require(set(files) == SOURCE_FILES | {"LICENSE"}, "Incomplete or unexpected approved source inventory")
    require(files == source_hashes(root, files), "Approved file changed")
    require(files["LICENSE"] == APACHE_SHA256, "Apache license text mismatch")
    check_desktop(record, files, root)
    return files


def read_archive(path):
    files = {}
    names = set()
    total = 0

    def account(name, size):
        nonlocal total
        safe_name(name)
        require(name not in names, "Duplicate member: " + name)
        names.add(name)
        total += size
        require(len(names) <= MAX_MEMBERS and total <= MAX_BYTES, "Archive exceeds candidate size limit")

    if path.suffix == ".whl":
        with ZipFile(path) as z:
            for info in z.infolist():
                account(info.filename.rstrip("/") if info.is_dir() else info.filename, info.file_size)
                if not info.is_dir():
                    require((info.external_attr >> 16) & 0o170000 in (0, 0o100000), "Nonregular wheel member")
                    files[info.filename] = z.read(info)
    else:
        with tarfile.open(path, "r:gz") as t:
            for member in t:
                account(member.name, member.size)
                if member.isdir():
                    continue
                require(member.isfile(), "Nonregular sdist member")
                files[member.name] = t.extractfile(member).read()
    return files


def check_metadata(data, record):
    msg = BytesParser().parsebytes(data)
    singleton = {"Name", "Version", "Metadata-Version", "Summary", "License-Expression",
                 "Requires-Python", "Description-Content-Type"}
    require(all(len(msg.get_all(key, [])) <= 1 for key in singleton), "Duplicate singleton metadata")
    require(msg.get("Name") == record["project"], "Wrong package name")
    require(msg.get("Version") == record["version"], "Wrong package version")
    require(msg.get("License-Expression") == record["license_expression"], "Missing or mismatched SPDX license expression")
    return msg


def check_project_metadata(msg):
    from packaging.requirements import Requirement
    try:
        import tomllib
    except ImportError:  # Python 3.10 CI installs the test extra.
        import tomli as tomllib
    with (ROOT / "pyproject.toml").open("rb") as config:
        project = tomllib.load(config)["project"]
    known = {"Metadata-Version", "Name", "Version", "Summary", "Project-URL", "Classifier",
             "Requires-Python", "Description-Content-Type", "License-File", "License-Expression",
             "Requires-Dist", "Provides-Extra", "Dynamic"}
    require(set(msg.keys()) <= known and msg.get("Summary") == project["description"],
            "Unreviewed metadata field or project summary")
    require(set(msg.get_all("Classifier", [])) == set(project["classifiers"]), "Unexpected classifiers")
    urls = {f"{label}, {url}" for label, url in project["urls"].items()}
    require(set(msg.get_all("Project-URL", [])) == urls, "Unexpected project URLs")
    require(msg.get("Description-Content-Type") == "text/markdown", "Unexpected README format")
    require(msg.get("Metadata-Version") == "2.4" and set(msg.get_all("Dynamic", [])) <= {"license-file"},
            "Metadata schema or dynamic fields changed")
    expected = {Requirement(spec) for spec in project["dependencies"]}
    extras = project.get("optional-dependencies", {})
    for extra, requirements in extras.items():
        for spec in requirements:
            requirement = Requirement(spec)
            condition = f' and extra == "{extra}"' if requirement.marker else f'; extra == "{extra}"'
            expected.add(Requirement(spec + condition))
    require({Requirement(spec) for spec in msg.get_all("Requires-Dist", [])} == expected,
            "Unexpected runtime or optional dependencies")
    require(set(msg.get_all("Provides-Extra", [])) == set(extras), "Unexpected optional extras")
    require(msg.get("Requires-Python") == project["requires-python"], "Unexpected Python requirement")


def check_egg_dependencies(data, msg):
    from packaging.requirements import Requirement
    requires = set()
    markers = []
    for line in data.decode().splitlines():
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            extra, _, condition = line[1:-1].partition(":")
            markers = [condition] if condition else []
            if extra:
                require(extra in msg.get_all("Provides-Extra", []), "Unexpected sdist extra")
                markers.append(f'extra == "{extra}"')
        else:
            requires.add(Requirement(line + ("; " + " and ".join(markers) if markers else "")))
    require(requires == {Requirement(spec) for spec in msg.get_all("Requires-Dist", [])},
            "Unexpected sdist requirements")


def check_wheel_record(files, path):
    listed = set()
    for row in csv.reader(io.StringIO(files[path].decode("utf-8"))):
        require(len(row) == 3, "Invalid RECORD row")
        name, sha, size = row
        require(name in files and name not in listed, "Unexpected RECORD entry: " + name)
        listed.add(name)
        if name == path:
            require(not sha and not size, "Invalid RECORD self-reference")
        else:
            encoded = base64.urlsafe_b64encode(hashlib.sha256(files[name]).digest()).decode().rstrip("=")
            require(sha == "sha256=" + encoded and size == str(len(files[name])), "Invalid RECORD digest: " + name)
    require(listed == set(files), "Incomplete wheel RECORD")


def check_archive(path, record, approved):
    files = read_archive(path)
    seen = set()
    meta = set()
    stem = "academic_mathtype_engine-" + record["version"]
    wheel = path.suffix == ".whl"
    licenses = NOTICES | ({"LICENSE"} if "LICENSE" in approved else set())
    expected_name = stem + ("-py3-none-any.whl" if wheel else ".tar.gz")
    require(path.name == expected_name, "Unexpected distribution filename: " + path.name)
    for name, data in files.items():
        parts = safe_name(name).parts
        head, tail = parts[0], "/".join(parts[1:])
        if wheel and head == "academic_mathtype":
            source = "src/" + name
            require(source in PACKAGE_FILES, "Unexpected package module: " + name)
        elif wheel and head == stem + ".dist-info" and tail.startswith("licenses/"):
            source = tail.removeprefix("licenses/")
            require(source in licenses, "Unexpected license file: " + name)
        elif wheel and head == stem + ".dist-info" and tail in WHEEL_META:
            meta.add(tail)
            continue
        elif not wheel and head == stem:
            if tail == "PKG-INFO":
                meta.add(tail)
                continue
            if tail == "setup.cfg":
                require(data.strip() in {b"[egg_info]\ntag_build =\ntag_date = 0", b"[egg_info]\ntag_build = \ntag_date = 0"},
                        "Unexpected generated setup.cfg")
                continue
            if tail.startswith("src/academic_mathtype_engine.egg-info/"):
                leaf = tail.removeprefix("src/academic_mathtype_engine.egg-info/")
                require(leaf in EGG_META, "Unexpected egg metadata: " + name)
                if leaf == "PKG-INFO":
                    require(data == files.get(stem + "/PKG-INFO"), "Inconsistent PKG-INFO")
                continue
            source = tail
        else:
            raise ValueError("Unexpected archive path: " + name)
        require(source in approved, "Unapproved member: " + name)
        require(digest(data) == approved[source], "Member bytes differ: " + name)
        seen.add(source)
    mandatory = (PACKAGE_FILES | licenses) if wheel else set(approved)
    require(mandatory == seen, "Missing required payload: " + ", ".join(sorted(mandatory - seen)))
    require(meta == (WHEEL_META if wheel else {"PKG-INFO"}), "Missing generated metadata")
    prefix = stem + ".dist-info/"
    metadata_bytes = files[prefix + "METADATA" if wheel else stem + "/PKG-INFO"]
    msg = check_metadata(metadata_bytes, record)
    require(digest(metadata_bytes.partition(b"\n\n")[2]) == approved["README.md"],
            "Distribution description differs from the reviewed README")
    require(set(msg.get_all("License-File", [])) == licenses, "Unexpected metadata License-File list")
    check_project_metadata(msg)
    if wheel:
        require(files[prefix + "entry_points.txt"].decode().strip() == CLI_SPEC, "Unexpected console entry point")
        require(files[prefix + "top_level.txt"].strip() == b"academic_mathtype", "Unexpected import name")
        wheel_info = BytesParser().parsebytes(files[prefix + "WHEEL"])
        require(wheel_info.get("Wheel-Version") == "1.0" and wheel_info.get("Root-Is-Purelib") == "true"
                and wheel_info.get_all("Tag") == ["py3-none-any"], "Unexpected wheel format or platform")
        check_wheel_record(files, prefix + "RECORD")
    else:
        egg = "src/academic_mathtype_engine.egg-info/"
        egg_prefix = stem + "/" + egg
        require(all(egg_prefix + leaf in files for leaf in EGG_META), "Missing sdist egg metadata")
        sources = set(files[egg_prefix + "SOURCES.txt"].decode().splitlines())
        require(sources == set(approved) | {egg + leaf for leaf in EGG_META}, "Unexpected sdist SOURCES.txt")
        require(not files[egg_prefix + "dependency_links.txt"].strip(), "Unexpected sdist dependency link")
        require(files[egg_prefix + "entry_points.txt"].decode().strip() == CLI_SPEC,
                "Unexpected sdist entry point")
        require(files[egg_prefix + "top_level.txt"].strip() == b"academic_mathtype", "Unexpected sdist import name")
        check_egg_dependencies(files[egg_prefix + "requires.txt"], msg)
    return {name: digest(data) for name, data in sorted(files.items())}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["rights", "inventory", "verify", "source-digests", "desktop-equivalence"])
    parser.add_argument("--dist", type=Path, default=ROOT / "dist")
    parser.add_argument("--legacy-docx", type=Path)
    parser.add_argument("--notation-docx", type=Path)
    args = parser.parse_args()
    try:
        record = load_approval()
        if args.command == "desktop-equivalence":
            check_rights(record)
            require(args.legacy_docx is not None and args.notation_docx is not None,
                    "Provide both generated documents")
            print(json.dumps(check_v110_outputs(record, args.legacy_docx, args.notation_docx), indent=2))
            return 0
        if args.command == "rights":
            check_rights(record)
            print("Recorded owner review, desktop acceptance and approved source bytes match.")
            return 0
        if args.command == "verify":
            approved = check_rights(record)
        else:
            names = SOURCE_FILES | ({"LICENSE"} if (ROOT / "LICENSE").is_file() else set())
            approved = source_hashes(ROOT, names)
        check_scope(record)
        if args.command == "inventory":
            check_desktop(record, approved, ROOT)
        if args.command == "source-digests":
            print(json.dumps({"files": approved, "runtime_sha256": runtime_digest(approved),
                              "corpus_sha256": source_hashes(ROOT, [DESKTOP_INPUT])[DESKTOP_INPUT]}, indent=2))
            return 0
        paths = sorted(args.dist.iterdir())
        require(len(paths) == 2 and sum(p.suffix == ".whl" for p in paths) == 1
                and sum(p.name.endswith(".tar.gz") for p in paths) == 1, "Expected exactly one wheel and one sdist")
        report = {}
        for path in paths:
            report[path.name] = {"sha256": digest(path.read_bytes()), "members": check_archive(path, record, approved)}
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0
    except (ValueError, OSError, KeyError, TypeError, tarfile.TarError, BadZipFile) as exc:
        print("RELEASE BLOCKED: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
