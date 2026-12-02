"""Read-only setup validation and atomic file replacement."""
import unittest
from unittest.mock import patch

from academic_mathtype.opc import replace_file
from academic_mathtype.prefix import parse_prefix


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

    def test_invalid_or_unrecognized_settings(self):
        broken = [
            header()[:-1], header() + bytes([100, 50]),
            header() + bytes([17, 5]) + b"UndefinedEncoding\x00",
            header() + bytes([18, 0, 1, 0x51, 0x2F, 0, 0]),
            header() + bytes([18, 0, 1, 0x2A, 0xF1, 0, 0]),
            header() + bytes([18, 0, 0, 0, 1, 1, 2]),
            header() + bytes([19]) + (b"x" * 128) + bytes(1),
            header() + bytes([18, 0, 0, 0, 0]) * 2,
        ]
        for prefix in broken:
            with self.subTest(prefix=prefix), self.assertRaises(ValueError):
                parse_prefix(prefix + bytes([10, 1, 0]))

    def test_setup_outside_byte_budget(self):
        with self.assertRaises(ValueError):
            parse_prefix(header() + (bytes([19]) + b"Encoding" + bytes(1)) * 1000)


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
