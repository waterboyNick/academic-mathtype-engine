"""Bounded MTEF 5 settings import and private, explicitly selected local profiles."""
from __future__ import annotations

from contextlib import suppress
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import re
import stat
import sys
import tempfile


class ProfileError(ValueError):
    """The selected sample or local profile cannot supply supported settings."""


# Format v1: magic/schema, SHA-256(prefix), bounded prefix. No ZIP parts,
# equation characters, source file names or other CFB streams are retained.
_MAGIC = b"AMTPRF\x01"
_MAX_PREFIX = 8192
_DIGEST_BYTES = 32
_MAX_FILE = len(_MAGIC) + _DIGEST_BYTES + _MAX_PREFIX
_ROOT_LINE = bytes((10, 1, 0))


class _Cursor:
    def __init__(self, data: bytes):
        self.data = data
        self.pos = 0
        self.limit = min(len(data), _MAX_PREFIX)

    def byte(self) -> int:
        if self.pos >= self.limit:
            raise ProfileError("Truncated or oversized MTEF settings")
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
            raise ProfileError("Invalid or oversized MTEF name")
        value = self.data[self.pos:end]
        # Platform-local font names may contain high bytes.
        if any(c < 32 or c == 127 for c in value):
            raise ProfileError("Control character in MTEF name")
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
                raise ProfileError("Unknown MTEF dimension unit")
            digits = []
            while True:
                part = nibble()
                if part == 15:
                    break
                if part > 11 or len(digits) >= 32:
                    raise ProfileError("Invalid MTEF dimension")
                digits.append("0123456789.-"[part])
            if not re.fullmatch(r"-?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)", "".join(digits)):
                raise ProfileError("Missing or malformed MTEF dimension value")
        if low not in (None, 0):
            raise ProfileError("Invalid MTEF dimension padding")


def _layout(data: bytes) -> tuple[int, int]:
    """Return (first definition, FULL+LINE offset) at actual record boundaries."""
    cur = _Cursor(data)
    if cur.byte() != 5 or cur.byte() not in (0, 1) or cur.byte() != 0:
        raise ProfileError("Only MathType-compatible MTEF 5 profiles are supported")
    cur.byte()  # product major version
    cur.byte()  # product subversion
    if not re.fullmatch(rb"[A-Za-z0-9_.-]{1,64}", cur.string()):
        raise ProfileError("Unsupported MTEF application key")
    if cur.byte() not in (0, 1):
        raise ProfileError("Unsupported MTEF equation options")
    header_end = cur.pos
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
                raise ProfileError("MTEF font references an undefined encoding")
            cur.string()
            fonts += 1
        elif tag == 18 and not saw_prefs:  # EQN_PREFS
            if cur.byte():
                raise ProfileError("Unsupported MTEF preferences flags")
            cur.dimensions()  # size definitions
            cur.dimensions()  # spacing definitions
            for _ in range(cur.byte()):
                font = cur.uint()
                if font > fonts or (font and cur.byte() > 3):
                    raise ProfileError("Invalid MTEF style definition")
            saw_prefs = True
        else:
            raise ProfileError(f"Unsupported MTEF setup record {tag} at byte {cur.pos - 1}")
    return header_end, cur.pos


def parse_prefix(mtef: bytes) -> int:
    """Validate supported initialization records and return the FULL offset."""
    return _layout(mtef)[1]


@dataclass(frozen=True)
class Profile:
    prefix: bytes

    def __post_init__(self) -> None:
        if not isinstance(self.prefix, bytes) or len(self.prefix) > _MAX_PREFIX:
            raise ProfileError("Invalid profile settings")
        if parse_prefix(self.prefix + _ROOT_LINE) != len(self.prefix):
            raise ProfileError("Unexpected data after MTEF settings")

    @property
    def definitions(self) -> bytes:
        header_end, _ = _layout(self.prefix + _ROOT_LINE)
        return self.prefix[header_end:]


def _profile_path(name: str, config_dir: Path | str | None) -> Path:
    if not isinstance(name, str) or not re.fullmatch("[a-z0-9][a-z0-9_-]{0,63}", name):
        raise ProfileError("Profile name must use 1–64 lowercase ASCII letters, digits, '_' or '-'")
    if re.fullmatch("con|prn|aux|nul|com[0-9]|lpt[0-9]", name):
        raise ProfileError("Reserved profile name")
    if config_dir is None:
        configured = os.environ.get("ACADEMIC_MATHTYPE_CONFIG_DIR")
        if configured:
            config_dir = Path(configured)
            if not config_dir.is_absolute():
                raise ProfileError("ACADEMIC_MATHTYPE_CONFIG_DIR must be absolute")
        elif os.name == "nt":
            config_dir = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "academic-mathtype"
        elif sys.platform == "darwin":
            config_dir = Path.home() / "Library" / "Application Support" / "academic-mathtype"
        else:
            xdg = Path(os.environ.get("XDG_CONFIG_HOME", ""))
            config_dir = (xdg if xdg.is_absolute() else Path.home() / ".config") / "academic-mathtype"
    return Path(config_dir) / "profiles" / (name + ".amtprofile")


def init_profile(sample: Path | str, name: str = "default", *, config_dir=None) -> Profile:
    """Validate a local one-equation DOCX, atomically install its settings."""
    from .native import read_equation
    from .opc import read_sample_object, replace_file

    path = _profile_path(name, config_dir)
    native = read_equation(read_sample_object(sample))
    mtef = native[28:]
    profile = Profile(mtef[:parse_prefix(mtef)])
    data = _MAGIC + hashlib.sha256(profile.prefix).digest() + profile.prefix
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            tmp = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        replace_file(tmp, path)
    except BaseException:
        if tmp is not None:
            # A busy staging file must not mask the original write error.
            with suppress(OSError):
                tmp.unlink(missing_ok=True)
        raise
    return profile


def load_profile(name: str = "default", *, config_dir=None) -> Profile:
    """Check the local profile schema, checksum and MTEF records on every load."""
    path = _profile_path(name, config_dir)
    try:
        if not stat.S_ISREG(path.lstat().st_mode):
            raise ProfileError(f"Expected a regular profile file at {path}")
        with path.open("rb") as stream:
            data = stream.read(_MAX_FILE + 1)
    except FileNotFoundError as exc:
        raise ProfileError(f"Missing profile '{name}'. Initialize it with a local one-equation DOCX.") from exc
    if not data.startswith(_MAGIC) or len(data) > _MAX_FILE:
        raise ProfileError(f"Unknown profile format or excessive size: {path}")
    digest_end = len(_MAGIC) + _DIGEST_BYTES
    prefix = data[digest_end:]
    if hashlib.sha256(prefix).digest() != data[len(_MAGIC):digest_end]:
        raise ProfileError(f"Damaged settings in profile '{name}'. Initialize it again.")
    return Profile(prefix)


def profile_info(name: str = "default", *, config_dir=None) -> dict:
    profile = load_profile(name, config_dir=config_dir)
    return {
        "name": name,
        "path": str(_profile_path(name, config_dir)),
        "schema": 1,
        "mtef_version": profile.prefix[0],
        "sample_version": f"{profile.prefix[3]}.{profile.prefix[4]}",
        "sample_application": profile.prefix[5:profile.prefix.index(0, 5)].decode("ascii"),
        "settings_bytes": len(profile.definitions),
        "prefix_sha256": hashlib.sha256(profile.prefix).hexdigest(),
    }


def reset_profile(name: str = "default", *, config_dir=None) -> None:
    """Remove only the explicitly named local configuration; safe to repeat."""
    _profile_path(name, config_dir).unlink(missing_ok=True)
