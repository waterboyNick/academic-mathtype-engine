import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from check_release import check_rights, load_approval, read_archive, check_metadata, digest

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
        with self.assertRaisesRegex(ValueError, "SPDX"):
            check_metadata(good.replace(b"AGPL-3.0-only", b"MIT"), record)

    def test_inventory_reads_bytes(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "test.whl"
            with ZipFile(path, "w") as z:
                z.writestr("academic_mathtype/engine.py", b"example")
            self.assertEqual(digest(read_archive(path)["academic_mathtype/engine.py"]),
                             digest(b"example"))

if __name__ == "__main__":
    unittest.main()
