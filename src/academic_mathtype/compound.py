"""Flat, size-bounded MS-CFB version 3 storage for embedded equation streams."""

import struct
from uuid import UUID

SECTOR = 512
MINI = 64
CUTOFF = 4096
MAX_FILE = 4 * 1024 * 1024
MAX_STREAMS = 32
FREE, END, FAT_SECTOR = 0xFFFFFFFF, 0xFFFFFFFE, 0xFFFFFFFD
SIGNATURE = bytes.fromhex("D0CF11E0A1B11AE1")
HEADER = struct.Struct("<8s16s5H6x9I")
ENTRY = struct.Struct("<64sHBBIII16sIQQIQ")
EMPTY = ENTRY.pack(b"", 0, 0, 0, FREE, FREE, FREE, bytes(16), 0, 0, 0, 0, 0)


def units(size, width):
    return (size + width - 1) // width


def words(values):
    return struct.pack(f"<{len(values)}I", *values)


def _table(data):
    return struct.unpack(f"<{len(data) // 4}I", data)


def _sort_key(name):
    # This bounded profile accepts the ASCII stream identifiers used by OLE.
    return len(name), name.upper()


def _dir(name, kind, left, right, child, clsid, start, size, color=1):
    label = (name + "\0").encode("utf-16le")
    return ENTRY.pack(label, len(label), kind, color, left, right, child,
                      clsid, 0, 0, 0, start, size)


def write_compound(streams, clsid: UUID):
    """Create a v3 storage with mini and regular streams in one flat directory."""
    if not 1 <= len(streams) <= MAX_STREAMS:
        raise ValueError("CFB stream count outside supported range")
    for name, value in streams.items():
        if (not name.isascii() or not 1 <= len(name) <= 31 or
                any(c in name for c in "\0:/!\\") or not isinstance(value, bytes)):
            raise ValueError("Invalid CFB stream name or data")
    names = sorted(streams, key=_sort_key)
    if len({n.upper() for n in names}) != len(names):
        raise ValueError("Duplicate CFB stream name")
    if sum(map(len, streams.values())) > MAX_FILE:
        raise ValueError("CFB streams exceed the 4 MiB object budget")

    sectors, fat = [], []
    mini, minifat = bytearray(), []
    locations = {}

    def allocate(data):
        if not data:
            return END
        first = len(sectors)
        for offset in range(0, len(data), SECTOR):
            sectors.append(data[offset:offset + SECTOR].ljust(SECTOR, b"\0"))
            fat.append(len(sectors))
        fat[-1] = END
        return first

    for name in names:
        data = streams[name]
        if not data:
            locations[name] = END
        elif len(data) < CUTOFF:
            start = len(minifat)
            count = units(len(data), MINI)
            locations[name] = start
            mini.extend(data.ljust(count * MINI, b"\0"))
            minifat.extend(range(start + 1, start + count + 1))
            minifat[-1] = END
        else:
            locations[name] = allocate(data)

    root_start = allocate(mini)
    mf_size = units(len(minifat) * 4, SECTOR)
    minifat.extend([FREE] * (mf_size * 128 - len(minifat)))
    mf_start = allocate(words(minifat))

    # The median tree has external leaves at two consecutive depths. Color
    # the lowest internal level red to equalize root-to-leaf black heights.
    entries = [None] * (len(names) + 1)
    bottom = len(names).bit_length() - 1

    def tree(lo, hi, depth):
        if lo >= hi:
            return FREE
        mid = (lo + hi) // 2
        name = names[mid]
        entries[mid + 1] = _dir(name, 2, tree(lo, mid, depth + 1),
                                tree(mid + 1, hi, depth + 1), FREE, bytes(16),
                                locations[name], len(streams[name]),
                                int(depth == 0 or depth < bottom))
        return mid + 1

    child = tree(0, len(names), 0)
    entries[0] = _dir("Root Entry", 5, FREE, FREE, child, clsid.bytes_le,
                      root_start, len(mini))
    directory = allocate(b"".join(entries + [EMPTY] * (-len(entries) % 4)))

    # FAT sectors also occupy FAT slots. The object budget keeps all FAT IDs
    # in the header DIFAT (109 entries).
    fat_count = units(len(sectors), 127)
    fat_ids = list(range(len(sectors), len(sectors) + fat_count))
    fat.extend([FAT_SECTOR] * fat_count)
    if (len(fat) + 1) * SECTOR > MAX_FILE:
        raise ValueError("CFB storage exceeds the 4 MiB object budget")
    fat.extend([FREE] * (fat_count * 128 - len(fat)))
    header = HEADER.pack(SIGNATURE, bytes(16), 0x3E, 3, 0xFFFE, 9, 6, 0,
                         fat_count, directory, 0, CUTOFF, mf_start, mf_size, END, 0)
    difat = words(fat_ids + [FREE] * (109 - fat_count))
    return header + difat + b"".join(sectors) + words(fat)


def read_compound(blob, clsid: UUID):
    """Read reachable flat streams. Bound traversal and reject aliased sectors."""
    if not SECTOR * 2 <= len(blob) <= MAX_FILE or len(blob) % SECTOR:
        raise ValueError("Invalid or oversized CFB file")
    magic, _, _, version, order, shift, mini_shift, dirs, nf, directory, _, cutoff, mf, nm, df, nd = HEADER.unpack_from(blob)
    if (magic, version, order, shift, mini_shift, dirs, cutoff, df, nd) != (
            SIGNATURE, 3, 0xFFFE, 9, 6, 0, CUTOFF, END, 0):
        raise ValueError("Unsupported CFB geometry or external DIFAT")
    n = len(blob) // SECTOR - 1
    difat = _table(blob[76:512])
    ids = difat[:nf]
    used = set(ids)
    if (not 1 <= nf <= 109 or len(used) != nf or max(ids) >= n or
            nf * 128 < n or any(v != FREE for v in difat[nf:])):
        raise ValueError("Invalid CFB header DIFAT")

    def sector(i):
        return blob[(i + 1) * SECTOR:(i + 2) * SECTOR]

    fat = _table(b"".join(sector(i) for i in ids))[:n]
    if any(fat[i] != FAT_SECTOR for i in ids):
        raise ValueError("Invalid FAT sector marker")

    def chain(start, table, claimed, limit, expected=None):
        result = []
        while start != END:
            if start >= len(table) or start in claimed or len(result) >= limit:
                raise ValueError("Invalid, repeated or oversized CFB chain")
            claimed.add(start)
            result.append(start)
            start = table[start]
        if expected is not None and len(result) != expected:
            raise ValueError("CFB chain length disagrees with stream size")
        return result

    def regular(start, count):
        return b"".join(sector(i) for i in chain(start, fat, used, count, count))

    directory_ids = chain(directory, fat, used, units(MAX_STREAMS + 1, 4))
    records = list(ENTRY.iter_unpack(b"".join(sector(i) for i in directory_ids)))
    if not records:
        raise ValueError("Missing CFB directory")

    def record(i):
        label, length, kind, color, left, right, child, ident, _, _, _, start, size = records[i]
        if not 2 <= length <= 64 or length % 2 or label[length-2:length] != b"\0\0":
            raise ValueError("Malformed CFB directory name")
        name = label[:length-2].decode("utf-16le")
        if not name or not name.isascii() or "\0" in name or size > MAX_FILE:
            raise ValueError("Unsupported CFB name or stream size")
        return name, kind, color, left, right, child, ident, start, size

    name, kind, _, lft, rgt, child, ident, start, size = record(0)
    if (name, kind, lft, rgt, ident) != ("Root Entry", 5, FREE, FREE, clsid.bytes_le):
        raise ValueError("Unexpected CFB root or equation CLSID")
    if size % MINI:
        raise ValueError("Unaligned root mini-stream")
    mini = regular(start, units(size, SECTOR))[:size]
    minifat = _table(regular(mf, nm))[:size // MINI]
    mini_used, seen, result = set(), set(), {}

    def visit(i, lower, upper):
        if i == FREE:
            return
        if not 0 < i < len(records) or i in seen or len(seen) >= MAX_STREAMS:
            raise ValueError("Cyclic or invalid CFB directory tree")
        seen.add(i)
        name, kind, color, left, right, child, _, start, size = record(i)
        key = _sort_key(name)
        if (kind != 2 or child != FREE or color not in (0, 1) or
                (lower is not None and key <= lower) or (upper is not None and key >= upper)):
            raise ValueError("Invalid flat CFB directory entry or ordering")
        if size < CUTOFF:
            count = units(size, MINI)
            ids = chain(start, minifat, mini_used, count, count)
            data = b"".join(mini[i * MINI:(i + 1) * MINI] for i in ids)
        else:
            data = regular(start, units(size, SECTOR))
        result[name] = data[:size]
        visit(left, lower, key)
        visit(right, key, upper)

    visit(child, None, None)
    if len(seen) != sum(r[2] != 0 for r in records) - 1:
        raise ValueError("Unreachable CFB directory entry")
    return result
