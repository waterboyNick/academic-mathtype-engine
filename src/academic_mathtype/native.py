"""Build and inspect an embedded Equation.DSMT4 object without a binary template."""

import struct
import sys
from uuid import UUID

from .compound import read_compound, write_compound
from .prefix import parse_prefix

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


def _template_slots(selector, variation, *, historical=False):
    # Child record kinds in the supported writer dialect. Size switches may
    # appear between slots. A null LINE still occupies a slot.
    if 1 <= selector <= 5 and 0 < variation <= 3:
        return (1,) + (2,) * variation.bit_count()
    slots = {10: (1, 1), 11: (1, 1), 13: (1,), 15: (1, 1, 1, 1),
             16: (1, 1, 1, 1), 17: (1, 1, 1, 1), 19: (1, 1, 1, 2), 20: (1, 1, 1, 2), 22: (1, 1, 1, 1),
             27: (1, 1), 28: (1, 1), 29: (1, 1, 1), 31: (1, 2), 33: (1, 2)}
    if not historical:
        # Standard native MTEF: the big operator sign is a direct CHAR and
        # all script templates have two slots. Legacy data is read separately.
        slots.update({15: (1,1,1,2), 16: (1,1,1,2), 17: (1,1,1,2), 23: (1,1,1), 29: (1,1)})
    if selector not in slots:
        raise ValueError(f"Unsupported MTEF template selector {selector}")
    return slots[selector]


def _inspect_records(data, *, oe_fonts=False, historical=False):
    """Walk record boundaries in the writer's MTEF 5 dialect, consuming all data."""
    pos = 0
    custom_styles = []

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
            if parent in ("matrix", "pile") and tag != 1:
                raise ValueError("Expected MTEF matrix cell")
            if slots is not None and tag not in (10, 11, 12, 13, 14):
                if slot_index >= len(slots) or tag != slots[slot_index]:
                    raise ValueError("Unexpected MTEF template subobject")
                slot_index += 1
            if parent in ("body", "line") and tag == 1:
                raise ValueError("Unexpected nested MTEF LINE")
            count += 1
            if tag == 8:
                # This restricted profile defines only Euclid Math One/Two,
                # in order, at the root before any references.
                font, style = take(2)
                if not oe_fonts or parent != "body" or count != len(custom_styles)+1 or style or font != 6+len(custom_styles) or font>7:
                    raise ValueError("Invalid native font-style definition")
                custom_styles.append(font)
            elif tag == 1:
                options = take(1)[0]
                if options == 0:
                    objects(depth + 1, "line")
                elif options != 1:
                    raise ValueError("Unsupported MTEF LINE options")
            elif tag == 2:
                options, face = take(2)
                if options & ~7 or face == 255:
                    raise ValueError("Unsupported MTEF CHAR options or typeface")
                raw = take(2 + int(bool(options & 4)))
                code = int.from_bytes(raw[:2], "little")
                if code == 0xFFFD:
                    raise ValueError("Replacement character in native equation")
                if face < 128 and (not oe_fonts or not 1 <= 128-face <= len(custom_styles)):
                    raise ValueError("Undefined custom font style")
                if options & 1:
                    objects(depth + 1, "embellishment")
            elif tag == 3:
                options, selector, variation, template_options = take(4)
                if options or selector > 37 or variation & 128 or template_options:
                    raise ValueError("Unsupported MTEF TMPL record")
                objects(depth + 1, "template", slots=_template_slots(selector, variation, historical=historical))
            elif tag == 4:
                options, halign, valign = take(3)
                if not oe_fonts or options or not 0 <= halign <= 5 or not 0 <= valign <= 4:
                    raise ValueError("Unsupported MTEF PILE")
                objects(depth + 1, "pile")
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


def oe_definitions(body):
    """Explicit standard MathType fonts preserving OE style assignments.
    Only the extra fonts indicated by native FONT_STYLE_DEF records are added.
    Size and spacing arrays use documented defaults.
    """
    def enc(name): return bytes((19,)) + name.encode("ascii") + b"\0"
    def font(code, name): return bytes((17,code)) + name + b"\0"
    defs = (enc("WinAllBasicCodePages") + font(5,b"Times New Roman") +
            font(3,b"Symbol") + font(5,b"Courier New") + font(4,b"MT Extra") +
            enc("WinAllCodePages") + font(6,"宋体".encode("gbk")))
    if body.startswith(bytes((8,6,0))):
        defs += enc("EuclidMath1") + font(7,b"Euclid Math One")
        if body[3:6] == bytes((8,7,0)):
            defs += enc("EuclidMath2") + font(8,b"Euclid Math Two")
    styles = ((1,0),(1,0),(1,2),(2,2),(2,0),(2,0),
              (1,1),(1,0),(3,0),(1,0),(4,0),(5,0))
    return defs + bytes((18,0,0,0,len(styles))) + b"".join(bytes(p) for p in styles)


def pack_ole(body, *, inline=False, oe_profile=True):
    """Package compiled expression records as native MTEF inside CFB/OLE."""
    if not isinstance(body, bytes) or len(body) > MAX_BODY:
        raise ValueError("Expected at most 1 MiB of compiled MTEF records")
    _inspect_records(body, oe_fonts=oe_profile, historical=not oe_profile)
    mtef = _header(inline) + (oe_definitions(body) if oe_profile else DEFAULT_DEFINITIONS) + FULL_LINE + body + bytes(2)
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
    explicit = mtef[:pos]
    has_oe_fonts=b"Times New Roman\0" in explicit and b"MT Extra\0" in explicit
    try:
        _inspect_records(body, oe_fonts=has_oe_fonts)
    except ValueError:
        # Existing documents can still be opened for migration, but new
        # standard objects are always validated against the corrected schema.
        _inspect_records(body, oe_fonts=has_oe_fonts, historical=True)
    if body.startswith(bytes((8,6,0))) and b"Euclid Math One\0" not in explicit:
        raise ValueError("Missing Euclid Math One definition")
    if body.startswith(bytes((8,6,0,8,7,0))) and b"Euclid Math Two\0" not in explicit:
        raise ValueError("Missing Euclid Math Two definition")
    return native, body


def read_equation(blob):
    """Return the intact, validated Equation Native stream (including its header)."""
    return _extract(blob)[0]


def read_body(blob):
    """Return the inner expression record bytes for comparison with compile_latex."""
    return _extract(blob)[1]
