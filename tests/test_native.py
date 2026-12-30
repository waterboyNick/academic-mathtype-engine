"""Cross-read generated and boundary-size CFB/MTEF streams with olefile."""

from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import json
from pathlib import Path
import struct
import unittest

import olefile

from academic_mathtype.compound import MAX_FILE, read_compound, write_compound
from academic_mathtype.native import CLSID, HEADER, MAX_BODY, NATIVE, pack_ole, read_body, read_equation

CHAR_X = bytes((2, 0, 131, ord('x'), 0))


class NativeTests(unittest.TestCase):
    def cross_read(self, blob):
        with olefile.OleFileIO(BytesIO(blob), raise_defects=olefile.DEFECT_INCORRECT) as obj:
            self.assertEqual(obj.root.clsid.lower(), str(CLSID))
            self.assertFalse(obj.parsing_issues)
            return {name: obj.openstream(name).read() for name, in obj.listdir()}

    def test_frozen_expression_bytes(self):
        golden_path = Path(__file__).resolve().parents[1] / 'regression.json'
        for case in json.loads(golden_path.read_text(encoding='utf-8')):
            with self.subTest(latex=case['latex']):
                body = bytes.fromhex(case['body_hex'])
                blob = pack_ole(body, oe_profile=False)
                self.assertEqual(read_body(blob), body)
                native = self.cross_read(blob)[NATIVE]
                self.assertEqual(native, read_equation(blob))
                self.assertEqual(native[-len(body)-2:], body + bytes(2))

    def test_allocation_and_directory_order(self):
        streams = {f"test{i}": bytes([i]) * size for i, size in enumerate(
            (0, 1, 63, 64, 65, 511, 512, 513, 4095, 4096, 4097, 130000))}
        blob = write_compound(streams, CLSID)
        self.assertEqual(streams, read_compound(blob, CLSID))
        self.assertEqual(streams, self.cross_read(blob))
        self.assertGreater(struct.unpack_from("<I", blob, 44)[0], 1)

    def test_size_growth_and_inline(self):
        for count in (1, 65, 812, 1024, 28000):
            body = CHAR_X * count
            for inline in (False, True):
                blob = pack_ole(body, inline=inline)
                native = self.cross_read(blob)[NATIVE]
                self.assertEqual(read_body(blob), body)
                self.assertEqual(HEADER.unpack_from(native)[3], len(native) - HEADER.size)
                self.assertEqual(native[HEADER.size + 10], int(inline))

    def test_native_body_at_capacity(self):
        # Fill the last byte with a valid FULL size record.
        body = CHAR_X * (MAX_BODY // len(CHAR_X)) + bytes([10]) * (MAX_BODY % len(CHAR_X))
        blob = pack_ole(body)
        self.assertEqual(read_body(blob), body)
        self.assertEqual(self.cross_read(blob)[NATIVE], read_equation(blob))
        with self.assertRaisesRegex(ValueError, "1 MiB"):
            pack_ole(body + bytes([10]))

    def test_parallel_determinism(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(len(set(pool.map(pack_ole, [CHAR_X] * 32))), 1)

    def test_compobj_ansi_and_unicode_forms(self):
        streams = self.cross_read(pack_ole(CHAR_X))
        base = streams["\x01CompObj"]
        # Reserved values in CompObjHeader are arbitrary; UnicodeMarker is
        # optional. Only its recognized value introduces Unicode fields.
        ansi = bytes(range(28)) + base[28:]
        extension = struct.pack("<I", 3) + b"ID\0"
        marker = struct.pack("<I", 0x71B239F4)
        name = "Equation\0".encode("utf-16le")
        clip = "MathType EF\0".encode("utf-16le")
        fields = struct.pack("<I", len(name)) + name
        fields += struct.pack("<I", len(clip) // 2) + clip + bytes(4)
        for suffix in [b"", bytes(4), extension, extension + marker + fields]:
            streams["\x01CompObj"] = ansi + suffix
            self.assertEqual(read_body(write_compound(streams, CLSID)), CHAR_X)
        for invalid in [base[:-1], ansi + extension + marker, ansi + extension + marker + fields[:-1],
                        ansi + extension + marker + fields + b"x", ansi + b"x"]:
            streams["\x01CompObj"] = invalid
            with self.assertRaises(ValueError):
                read_equation(write_compound(streams, CLSID))

    def test_damage_is_rejected(self):
        blob = pack_ole(CHAR_X)
        corrupt = bytearray(blob)
        directory = struct.unpack_from("<I", blob, 48)[0]
        fat = struct.unpack_from("<I", blob, 76)[0]
        struct.pack_into("<I", corrupt, (fat + 1) * 512 + 4 * directory, directory)
        for damaged in [blob[:-1], bytes(corrupt), bytes(MAX_FILE + 1), bytes(len(blob))]:
            with self.assertRaises(ValueError):
                read_equation(damaged)
        for body in [bytes((2, 0, 131)), bytes((1, 0)) + CHAR_X,
                     bytes((0,)) + CHAR_X, bytes((200,)),
                     bytes((1, 0)) * 200 + CHAR_X + bytes(200),
                     bytes((5, 0, 1, 1, 1, 1, 2, 0, 0, 1, 1, 0))]:
            with self.assertRaises(ValueError):
                pack_ole(body)


if __name__ == "__main__":
    unittest.main()
