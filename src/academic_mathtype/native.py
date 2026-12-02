"""Build and inspect an embedded Equation.DSMT4 object without a binary template."""

import struct
import sys
from uuid import UUID

from .compound import read_compound, write_compound

CLSID = UUID("0002ce03-0000-0000-c000-000000000046")
NATIVE = "Equation Native"
HEADER = struct.Struct("<HIHI4I")
FULL_LINE = bytes((10, 1, 0))
DEFAULT_DEFINITIONS = bytes((18, 0, 0, 0, 0))  # EQN_PREFS, three default arrays
MAX_BODY = 1024 * 1024
MAX_DEPTH = 192


def _ansi(text):
    data = text.encode("ascii") + b"\0"
    return struct.pack("<I", len(data)) + data


def _template_slots(selector, variation):
    # Child record kinds in the supported writer dialect. Size switches may
    # appear between slots. A null LINE still occupies a slot.
    if 1 <= selector <= 5 and 0 < variation <= 3:
        return (1,) + (2,) * variation.bit_count()
    slots = {10: (1, 1), 11: (1, 1), 13: (1,), 15: (1, 1, 1, 1),
             16: (1, 1, 1, 1), 17: (1, 1, 1, 1), 22: (1, 1, 1, 1),
             27: (1, 1), 28: (1, 1), 29: (1, 1, 1), 31: (1, 2), 33: (1, 2)}
    if selector not in slots:
        raise ValueError(f"Unsupported MTEF template selector {selector}")
    return slots[selector]


def _inspect_records(data):
    """Walk record boundaries in the writer's MTEF 5 dialect, consuming all data."""
    pos = 0

    def take(size):
        nonlocal pos
        if pos + size > len(data):
            raise ValueError(f"Truncated MTEF record at byte {pos}")
        start = pos
        pos += size
        return data[start:pos]

    def objects(depth=0, parent="body", cells=None, slots=None):
        nonlocal pos
        if depth > MAX_DEPTH:
            raise ValueError("MTEF nesting limit exceeded")
        count = 0
        slot_index = 0
        while pos < len(data):
            tag = take(1)[0]
            if tag == 0:
                if (depth == 0 or (cells is not None and cells != count) or
                        (slots is not None and len(slots) != slot_index)):
                    raise ValueError(f"Unexpected MTEF END or matrix cell count at {pos-1}")
                return
            if parent == "embellishment" and tag != 6:
                raise ValueError("Expected MTEF embellishment")
            if parent == "matrix" and tag != 1:
                raise ValueError("Expected MTEF matrix cell")
            if slots is not None and tag not in (10, 11, 12, 13, 14):
                if slot_index >= len(slots) or tag != slots[slot_index]:
                    raise ValueError("Unexpected MTEF template subobject")
                slot_index += 1
            if parent in ("body", "line") and tag == 1:
                raise ValueError("Unexpected nested MTEF LINE")
            count += 1
            if tag == 1:
                options = take(1)[0]
                if options == 0:
                    objects(depth + 1, "line")
                elif options != 1:
                    raise ValueError("Unsupported MTEF LINE options")
            elif tag == 2:
                options, face = take(2)
                if options & ~7 or face == 255:
                    raise ValueError("Unsupported MTEF CHAR options or typeface")
                take(2 + int(bool(options & 4)))
                if options & 1:
                    objects(depth + 1, "embellishment")
            elif tag == 3:
                options, selector, variation, template_options = take(4)
                if options or selector > 37 or variation & 128 or template_options:
                    raise ValueError("Unsupported MTEF TMPL record")
                objects(depth + 1, "template", slots=_template_slots(selector, variation))
            elif tag == 5:
                options, valign, halign, vjust, rows, cols = take(6)
                if options or max(valign, vjust) > 4 or halign > 5 or not (rows and cols):
                    raise ValueError("Invalid MTEF MATRIX dimensions or flags")
                take((rows + 4) // 4 + (cols + 4) // 4)
                objects(depth + 1, "matrix", rows * cols)
            elif tag == 6:
                flags, embell = take(2)
                if parent != "embellishment" or flags or not 2 <= embell <= 37:
                    raise ValueError("Invalid MTEF EMBELL record")
            elif tag not in (10, 11, 12, 13, 14):
                raise ValueError(f"Unsupported MTEF record {tag} at byte {pos - 1}")
        if depth:
            raise ValueError("Missing MTEF END")

    objects()


def _header(inline):
    # Version 5, Windows target dialect, MathType product family, version 4.0
    # features. The independent writer has its own application key.
    return bytes((5, 1, 0, 4, 0)) + b"AME1\0" + bytes((int(bool(inline)),))


def _clipboard_format():
    if sys.platform == "win32":
        import ctypes
        # Register the name in the current Windows session; no clipboard
        # contents are read or modified.
        register = ctypes.WinDLL("user32", use_last_error=True).RegisterClipboardFormatW
        register.argtypes = [ctypes.c_wchar_p]
        register.restype = ctypes.c_uint
        value = register("MathType EF")
        if not value:
            raise OSError(ctypes.get_last_error(), "Cannot register MathType EF clipboard format")
        return value
    # There is no Windows clipboard registry on the other target platforms.
    return 0xC000


def pack_ole(body, *, profile=None, inline=False):
    """Package compiled expression records as native MTEF inside CFB/OLE."""
    if not isinstance(body, bytes) or len(body) > MAX_BODY:
        raise ValueError("Expected at most 1 MiB of compiled MTEF records")
    _inspect_records(body)
    definitions = DEFAULT_DEFINITIONS if profile is None else profile.definitions
    mtef = _header(inline) + definitions + FULL_LINE + body + bytes(2)
    if profile is not None:
        from .profiles import parse_prefix
        if parse_prefix(mtef) != len(_header(inline)) + len(definitions):
            raise ValueError("Invalid local MTEF definitions")
    header = HEADER.pack(HEADER.size, 0x00020000, _clipboard_format(), len(mtef), 0, 0, 0, 0)
    streams = {
        "\x01Ole": struct.pack("<5I", 0x02000001, 0, 0, 0, 0),
        "\x01CompObj": bytes(28) + _ansi("MathType Equation") + _ansi("MathType EF"),
        NATIVE: header + mtef,
    }
    return write_compound(streams, CLSID)


def read_streams(blob):
    return read_compound(blob, CLSID)


def _check_compobj(data):
    # MS-OLEDS 2.3.7 requires readers to ignore all 28 bytes of the header.
    cursor = 28

    def dword():
        nonlocal cursor
        if cursor + 4 > len(data):
            raise ValueError("Truncated OLE CompObj field")
        number, = struct.unpack_from("<I", data, cursor)
        cursor += 4
        return number

    def string(size, wide=False):
        nonlocal cursor
        if size == 0:
            return ""
        if cursor + size > len(data) or (wide and size % 2):
            raise ValueError("Invalid OLE CompObj string length")
        raw = data[cursor:cursor + size]
        cursor += size
        text = raw.decode("utf-16le" if wide else "latin1")
        if not text.endswith("\0") or "\0" in text[:-1]:
            raise ValueError("Invalid OLE CompObj string terminator")
        return text[:-1]

    string(dword())  # AnsiUserType; descriptive only
    clip_length = dword()
    if clip_length > 400 or string(clip_length) != "MathType EF":
        raise ValueError("Expected MathType EF registered clipboard format")

    if cursor == len(data):
        return
    reserved = dword()
    # MS-OLEDS 2.3.8 explicitly ignores the rest in these cases.
    if not 1 <= reserved <= 40:
        return
    string(reserved)
    if cursor == len(data) or dword() != 0x71B239F4:
        return

    string(dword(), wide=True)  # UnicodeUserType length in bytes
    clip_length = dword()  # Unicode clipboard name length in characters
    if clip_length:
        if clip_length > 400 or string(2 * clip_length, wide=True) != "MathType EF":
            raise ValueError("Unsupported OLE Unicode clipboard format")
    string(dword(), wide=True)  # Reserved2 length in bytes
    if cursor != len(data):
        raise ValueError("Unexpected data after OLE Unicode CompObj fields")


def _extract(blob):
    from .profiles import parse_prefix
    streams = read_streams(blob)
    ole = streams.get("\x01Ole", b"")
    if len(ole) != 20:
        raise ValueError("Expected an embedded OLE stream without a moniker")
    version, flags, _, reserved, moniker = struct.unpack("<5I", ole)
    # Bit 3 occurs in the controlled legacy Word sample. Do not follow links.
    if version != 0x02000001 or flags not in (0, 8, 0x1000) or reserved or moniker:
        raise ValueError("Unsupported OLE metadata or linked object")
    _check_compobj(streams.get("\x01CompObj", b""))
    native = streams.get(NATIVE, b"")
    if len(native) < HEADER.size:
        raise ValueError("Missing or truncated Equation Native stream")
    size, version, clipboard_id, length, *_ = HEADER.unpack_from(native)
    if (size, version, length) != (HEADER.size, 0x00020000, len(native) - size):
        raise ValueError("Invalid Equation Native header or declared length")
    if clipboard_id < 0xC000:
        raise ValueError("Expected a registered clipboard ID in Equation Native")
    mtef = native[size:]
    pos = parse_prefix(mtef)
    if mtef[pos:pos + 3] != FULL_LINE or not mtef.endswith(bytes(2)) or pos + 5 > len(mtef):
        raise ValueError("Missing outer MTEF FULL/LINE or END records")
    body = mtef[pos + 3:-2]
    if len(body) > MAX_BODY:
        raise ValueError("MTEF body exceeds 1 MiB")
    _inspect_records(body)
    return native, body


def read_equation(blob):
    """Return the intact, validated Equation Native stream (including its header)."""
    return _extract(blob)[0]


def read_body(blob):
    """Return the inner expression record bytes for comparison with compile_latex."""
    return _extract(blob)[1]
