"""Local profile import and lifecycle, with independently constructed test data."""
import concurrent.futures
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from academic_mathtype.opc import replace_file
from academic_mathtype.profiles import (
    Profile, ProfileError, init_profile, load_profile, parse_prefix, profile_info,
    reset_profile,
)


def settings(font=b"Sample Font"):
    # One additional encoding, font index 1, size=12pt, spacing=50%, italic.
    encoding = bytes([19]) + b"ExampleLatin\x00"
    definition = bytes([17, 5]) + font + bytes(1)
    prefs = bytes([18, 0, 1, 0x21, 0x2F, 1, 0x45, 0x0F, 1, 1, 2])
    return encoding + definition + prefs


def header():
    return bytes([5, 1, 0, 7, 1]) + b"DSMT7\x00" + bytes([1])


class SettingsTests(unittest.TestCase):
    def test_records_stop_before_full_line(self):
        prefix = header() + settings()
        body = bytes([10, 1, 0]) + b"this part belongs to the equation"
        self.assertEqual(parse_prefix(prefix + body), len(prefix))
        self.assertEqual(Profile(prefix).definitions, settings())

    def test_invalid_or_unrecognized_settings(self):
        broken = [
            header()[:-1], header() + bytes([100, 50]),
            header() + bytes([17, 5]) + b"UndefinedEncoding\x00",
            header() + bytes([18, 0, 1, 0x51, 0x2F, 0, 0]),
            header() + bytes([18, 0, 1, 0x2A, 0xF1, 0, 0]),
            header() + bytes([18, 0, 0, 0, 1, 1, 2]),
            header() + bytes([19]) + (b"x" * 128) + bytes(1),
            header() + bytes([18, 0, 0, 0, 0]) * 2,
            header() + bytes([10, 1, 0, 2, 0]),
        ]
        for prefix in broken:
            with self.subTest(prefix=prefix), self.assertRaises(ProfileError):
                Profile(prefix)

    def test_resource_and_name_bounds(self):
        for name in ("../other", "/somewhere", "C:\\temp", "demo.json", "con", "lpt1", "", "x" * 65):
            with self.subTest(name=name), self.assertRaises(ProfileError):
                reset_profile(name)
        with self.assertRaises(ProfileError):
            Profile(header() + settings() * 250)


class AtomicReplaceTests(unittest.TestCase):
    def test_transient_windows_contention(self):
        errors = []
        for code in (5, 32, 33):
            error = PermissionError("temporary contention")
            error.winerror = code
            errors.append(error)
        with patch("academic_mathtype.opc.os.replace", side_effect=[*errors, None]) as rename, \
                patch("academic_mathtype.opc.time.sleep") as sleep:
            replace_file("staged", "out")
        self.assertEqual(rename.call_count, 4)
        self.assertEqual(sleep.call_count, 3)

    def test_persistent_contention_and_permanent_error(self):
        for code, expected_calls in ((5, 9), (2, 1)):
            error = OSError("rename failed")
            error.winerror = code
            with self.subTest(code=code), \
                    patch("academic_mathtype.opc.os.replace", side_effect=error) as rename, \
                    patch("academic_mathtype.opc.time.sleep") as sleep:
                with self.assertRaises(OSError) as raised:
                    replace_file("staged", "out")
                self.assertIs(raised.exception, error)
                self.assertEqual(rename.call_count, expected_calls)
                self.assertEqual(sleep.call_count, expected_calls - 1)


class LocalProfileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "科研配置"
        self.sample = Path(self.temp.name) / "自建样本.docx"

    def make_docx(self, path, profile, latex="x"):
        from academic_mathtype.document import build_docx

        cases = [{"id": "private-sample-title", "label": "private-sample-label", "latex": latex}]
        build_docx(cases, path, profile=profile)

    def test_build_import_use_and_reset(self):
        from academic_mathtype.native import read_equation
        from academic_mathtype.opc import read_sample_object

        self.make_docx(self.sample, Profile(header() + settings()), "z")
        with self.assertRaisesRegex(ProfileError, "Missing profile"):
            load_profile("office7", config_dir=self.root)
        profile = init_profile(self.sample, "office7", config_dir=self.root)
        self.assertEqual(profile.definitions, settings())
        info = profile_info("office7", config_dir=self.root)
        path = Path(info["path"])
        data = path.read_bytes()
        self.assertEqual(info["prefix_sha256"], hashlib.sha256(profile.prefix).hexdigest())
        for private in (b"private-sample", self.sample.name.encode(), b"PK\x03\x04"):
            self.assertNotIn(private, data)
        self.assertEqual(list(path.parent.iterdir()), [path])
        loaded = load_profile("office7", config_dir=self.root)
        output = self.sample.parent / "使用本地配置.docx"
        self.make_docx(output, loaded, "w+2")
        mtef = read_equation(read_sample_object(output))[28:]
        self.assertEqual(Profile(mtef[:parse_prefix(mtef)]).definitions, settings())
        self.assertNotEqual(read_sample_object(self.sample), read_sample_object(output))

        # The previous profile survives both an invalid sample and a failed rename.
        invalid = self.sample.parent / "invalid.docx"
        invalid.write_bytes(b"invalid")
        with self.assertRaises(ValueError):
            init_profile(invalid, "office7", config_dir=self.root)
        with patch("academic_mathtype.profiles.os.replace", side_effect=OSError("write failed")):
            with self.assertRaisesRegex(OSError, "write failed"):
                init_profile(self.sample, "office7", config_dir=self.root)
        self.assertEqual(path.read_bytes(), data)
        self.assertEqual(list(path.parent.iterdir()), [path])

        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            futures = [pool.submit(init_profile, self.sample, "office7", config_dir=self.root) for _ in range(8)]
            for result in futures:
                self.assertEqual(result.result(), loaded)
        path.write_bytes(data[:-1])
        with self.assertRaisesRegex(ProfileError, "Damaged settings"):
            load_profile("office7", config_dir=self.root)
        reset_profile("office7", config_dir=self.root)
        reset_profile("office7", config_dir=self.root)
        self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
