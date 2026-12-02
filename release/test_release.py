import tarfile
import io
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from check_release import check_rights, load_approval, read_archive, check_metadata, digest, check_archive, SOURCE_FILES, runtime_digest, DESKTOP_INPUT

class ReleaseTests(unittest.TestCase):
    def test_pending_review_blocks(self):
        record = load_approval()
        record["rights"]["native_shell"]["status"] = "PENDING"
        with self.assertRaisesRegex(ValueError, "Rights unresolved"):
            check_rights(record)

    def test_missing_review_scope_blocks(self):
        record = load_approval()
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
        record = load_approval()
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / f"academic_mathtype_engine-{record['version']}-py3-none-any.whl"
            for name in ("assets/native_shell.bin", "assets/object.xml", "engine.py"):
                with self.subTest(name=name):
                    with ZipFile(path, "w") as z:
                        z.writestr("academic_mathtype/" + name, b"fixture")
                    with self.assertRaisesRegex(ValueError, "Unexpected package module"):
                        check_archive(path, record, {})

    def test_historical_sdist_members_block(self):
        record = load_approval()
        stem = "academic_mathtype_engine-" + record["version"]
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / (stem + ".tar.gz")
            for name in ("assets/native_shell.bin", "assets/object.xml", "regression_assets/benchmark.docx",
                         "src/academic_mathtype/engine.py", "setup.py"):
                with self.subTest(name=name):
                    with tarfile.open(path, "w:gz") as t:
                        info = tarfile.TarInfo(stem + "/" + name)
                        t.addfile(info, io.BytesIO())
                    with self.assertRaisesRegex(ValueError, "Unapproved member"):
                        check_archive(path, record, {})

    def test_owner_and_desktop_acceptance_are_bound_to_exact_files(self):
        record = load_approval()
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            files = {}
            for name in SOURCE_FILES | {"LICENSE"}:
                (root / name).parent.mkdir(exist_ok=True, parents=True)
                (root / name).write_bytes(b"test fixture")
                files[name] = digest(b"test fixture")
            (root / DESKTOP_INPUT).parent.mkdir(parents=True)
            (root / DESKTOP_INPUT).write_bytes(b"fixture corpus")
            record.update(version="1.0.0", status="APPROVED", license_expression="MIT", reviewer="fixture",
                          reviewed_on="2000-01-01", approved_files=files)
            for right in record["rights"].values():
                right.update(status="CLEARED", evidence=["fixture"])
            with self.assertRaisesRegex(ValueError, "desktop acceptance"):
                check_rights(record, root)
            record["desktop"].update(status="PASSED", evidence=["fixture"], word_version="example",
                                     mathtype_version="example", source_files_sha256=runtime_digest(files),
                                     corpus_sha256=digest(b"fixture corpus"))
            self.assertEqual(check_rights(record, root), files)
            (root / "src/academic_mathtype/native.py").write_bytes(b"changed fixture")
            with self.assertRaisesRegex(ValueError, "Approved file changed"):
                check_rights(record, root)

if __name__ == "__main__":
    unittest.main()
