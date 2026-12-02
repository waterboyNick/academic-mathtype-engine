"""Validate MTEF 5 setup records before examining the equation body."""
import re

_MAX_PREFIX = 8192
_ROOT_LINE = bytes((10, 1, 0))


class _Cursor:
    def __init__(self, data: bytes):
        self.data = data
        self.pos = 0
        self.limit = min(len(data), _MAX_PREFIX)

    def byte(self) -> int:
        if self.pos >= self.limit:
            raise ValueError("Truncated or oversized MTEF settings")
        value = self.data[self.pos]
        self.pos += 1
        return value

    def uint(self) -> int:
        value = self.byte()
        if value == 255:
            value = self.byte() + (self.byte() << 8)
        return value

    def string(self) -> bytes:
        end = self.data.find(b"\x00", self.pos, min(self.limit, self.pos + 128))
        if end <= self.pos:
            raise ValueError("Invalid or oversized MTEF name")
        value = self.data[self.pos:end]
        # Platform-local font names may contain high bytes.
        if any(c < 32 or c == 127 for c in value):
            raise ValueError("Control character in MTEF name")
        self.pos = end + 1
        return value

    def dimensions(self) -> None:
        count = self.byte()
        low = None

        def nibble() -> int:
            nonlocal low
            if low is None:
                pair = self.byte()
                low = pair & 15
                return pair >> 4
            value, low = low, None
            return value

        for _ in range(count):
            if nibble() > 4:
                raise ValueError("Unknown MTEF dimension unit")
            digits = []
            while True:
                part = nibble()
                if part == 15:
                    break
                if part > 11 or len(digits) >= 32:
                    raise ValueError("Invalid MTEF dimension")
                digits.append("0123456789.-"[part])
            if not re.fullmatch(r"-?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)", "".join(digits)):
                raise ValueError("Missing or malformed MTEF dimension value")
        if low not in (None, 0):
            raise ValueError("Invalid MTEF dimension padding")


def parse_prefix(data: bytes) -> int:
    """Return the FULL offset after the validated header and definition records."""
    cur = _Cursor(data)
    if cur.byte() != 5 or cur.byte() not in (0, 1) or cur.byte() != 0:
        raise ValueError("Unsupported MTEF 5 equation header")
    cur.byte()  # product major version
    cur.byte()  # product subversion
    if not re.fullmatch(rb"[A-Za-z0-9_.-]{1,64}", cur.string()):
        raise ValueError("Unsupported MTEF application key")
    if cur.byte() not in (0, 1):
        raise ValueError("Unsupported MTEF equation options")
    encodings = 4  # predefined MTCode, Unknown, Symbol, MTExtra
    fonts = 0
    saw_prefs = False
    while not data.startswith(_ROOT_LINE, cur.pos):
        tag = cur.byte()
        if tag == 19 and not saw_prefs:  # ENCODING_DEF
            cur.string()
            encodings += 1
        elif tag == 17 and not saw_prefs:  # FONT_DEF
            if not 1 <= cur.uint() <= encodings:
                raise ValueError("MTEF font references an undefined encoding")
            cur.string()
            fonts += 1
        elif tag == 18 and not saw_prefs:  # EQN_PREFS
            if cur.byte():
                raise ValueError("Unsupported MTEF preferences flags")
            cur.dimensions()  # size definitions
            cur.dimensions()  # spacing definitions
            for _ in range(cur.byte()):
                font = cur.uint()
                if font > fonts or (font and cur.byte() > 3):
                    raise ValueError("Invalid MTEF style definition")
            saw_prefs = True
        else:
            raise ValueError(f"Unsupported MTEF setup record {tag} at byte {cur.pos - 1}")
    return cur.pos
