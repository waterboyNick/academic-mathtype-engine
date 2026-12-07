import tarfile
import io
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from zipfile import ZipFile
from check_release import check_rights, load_approval, read_archive, check_metadata, digest, check_archive, SOURCE_FILES, runtime_digest, DESKTOP_INPUT

class ReleaseTests(unittest.TestCase):
    def test_pending_review_blocks(self):
        record = load_approval(version="1.0.0")
        record["rights"]["original_code"]["status"] = "PENDING"
        with self.assertRaisesRegex(ValueError, "Owner confirmation required"):
            check_rights(record)

    def test_missing_review_scope_blocks(self):
        record = load_approval(version="1.0.0")
        del record["rights"]["object_xml"]
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            check_rights(record)

    def test_invalid_member_path_blocks(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "test.whl"
            with ZipFile(path, "w") as z:
                z.writestr("../unsafe", "test")
            with self.assertRaisesRegex(ValueError, "Unsafe"):
                read_archive(path)

    def test_duplicate_archive_member_blocks(self):
        import warnings
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "test.whl"
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                with ZipFile(path, "w") as z:
                    z.writestr("file.py", "first")
                    z.writestr("file.py", "second")
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                read_archive(path)

    def test_metadata_must_match(self):
        record = dict(project="academic-mathtype-engine", version="1.0.0rc1",
                      license_expression="AGPL-3.0-only")
        good = b"Name: academic-mathtype-engine\nVersion: 1.0.0rc1\nLicense-Expression: AGPL-3.0-only\n"
        check_metadata(good, record)
        with self.assertRaisesRegex(ValueError, "Duplicate singleton"):
            check_metadata(good + b"License-Expression: MIT\n", record)
        with self.assertRaisesRegex(ValueError, "SPDX"):
            check_metadata(good.replace(b"AGPL-3.0-only", b"MIT"), record)

    def test_inventory_reads_bytes(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "test.whl"
            with ZipFile(path, "w") as z:
                z.writestr("academic_mathtype/engine.py", b"example")
            self.assertEqual(digest(read_archive(path)["academic_mathtype/engine.py"]),
                             digest(b"example"))

    def test_templates_in_wheel_always_block(self):
        record = load_approval(version="1.0.0")
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / f"academic_mathtype_engine-{record['version']}-py3-none-any.whl"
            for name in ("assets/native_shell.bin", "assets/object.xml", "engine.py", "profiles.py"):
                with self.subTest(name=name):
                    with ZipFile(path, "w") as z:
                        z.writestr("academic_mathtype/" + name, b"fixture")
                    with self.assertRaisesRegex(ValueError, "Unexpected package module"):
                        check_archive(path, record, {})

    def test_historical_sdist_members_block(self):
        record = load_approval(version="1.0.0")
        stem = "academic_mathtype_engine-" + record["version"]
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / (stem + ".tar.gz")
            for name in ("assets/native_shell.bin", "assets/object.xml", "regression_assets/benchmark.docx",
                         "src/academic_mathtype/engine.py", "src/academic_mathtype/profiles.py", "setup.py"):
                with self.subTest(name=name):
                    with tarfile.open(path, "w:gz") as t:
                        info = tarfile.TarInfo(stem + "/" + name)
                        t.addfile(info, io.BytesIO())
                    with self.assertRaisesRegex(ValueError, "Unapproved member"):
                        check_archive(path, record, {})

    def test_owner_and_desktop_acceptance_are_bound_to_exact_files(self):
        record = load_approval(version="1.0.0")
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            files = {}
            for name in SOURCE_FILES | {"LICENSE"}:
                (root / name).parent.mkdir(exist_ok=True, parents=True)
                (root / name).write_bytes(b"test fixture")
                files[name] = digest(b"test fixture")
            (root / DESKTOP_INPUT).parent.mkdir(parents=True)
            (root / DESKTOP_INPUT).write_bytes(b"fixture corpus")
            record.update(status="APPROVED", license_expression="Apache-2.0", reviewer="fixture",
                          reviewed_on="2000-01-01", approved_files=files)
            for key in ("distribution", "original_code"):
                record["rights"][key].update(status="CLEARED", confirmed_by="fixture", decision_ref="fixture")
            with self.assertRaisesRegex(ValueError, "license text"):
                check_rights(record, root)
            with patch("check_release.APACHE_SHA256", files["LICENSE"]):
                with self.assertRaisesRegex(ValueError, "desktop acceptance"):
                    check_rights(record, root)
                record["desktop"].update(source_files_sha256=runtime_digest(files),
                                         corpus_sha256=digest(b"fixture corpus"))
                self.assertEqual(check_rights(record, root), files)
                record["rights"]["original_code"]["status"] = "NOT_APPLICABLE"
                with self.assertRaisesRegex(ValueError, "Invalid owner"):
                    check_rights(record, root)
                record["rights"]["original_code"]["status"] = "CLEARED"
            (root / "src/academic_mathtype/native.py").write_bytes(b"changed fixture")
            with self.assertRaisesRegex(ValueError, "Approved file changed"):
                check_rights(record, root)

    def test_v110_approval_retains_candidate_and_desktop_binding(self):
        from check_release import ROOT
        record = load_approval(version="1.1.0")
        # Only the final release source can satisfy its byte-bound approval.
        with (ROOT / "pyproject.toml").open(encoding="utf-8") as stream:
            if 'version = "1.1.0"' not in stream.read():
                self.skipTest("Not the 1.1.0 release source")
        self.assertEqual(check_rights(record), record["approved_files"])
        record["desktop"]["parallel_c_ole_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "desktop acceptance"):
            check_rights(record)

if __name__ == "__main__":
    unittest.main()
