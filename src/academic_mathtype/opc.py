"""Bounded, read-only inspection of transitional WordprocessingML equation parts."""

import os
import re
import struct
import time
from contextlib import contextmanager
from pathlib import Path
from zipfile import BadZipFile, ZIP_DEFLATED, ZIP_STORED, ZipFile

from lxml import etree as ET

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
V = "urn:schemas-microsoft-com:vml"
O = "urn:schemas-microsoft-com:office:office"
P = "http://schemas.openxmlformats.org/package/2006/relationships"
CT = "http://schemas.openxmlformats.org/package/2006/content-types"
OLE_TYPE = "application/vnd.openxmlformats-officedocument.oleObject"
DOCUMENT_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
PROG_ID = "Equation.DSMT4"

MAX_PACKAGE = 128 * 1024 * 1024
MAX_PART = 16 * 1024 * 1024
MAX_XML = 4 * 1024 * 1024
MAX_ENTRIES = 4096


def replace_file(source, destination):
    """Atomically install a closed staging file, tolerating short Windows sharing conflicts."""
    delays = (0.01, 0.02, 0.04, 0.08, 0.16, 0.25, 0.25, 0.25)
    for delay in delays:
        try:
            os.replace(source, destination)
            return
        except OSError as exc:
            # Win32 ACCESS_DENIED, SHARING_VIOLATION and LOCK_VIOLATION can
            # occur while another process is finishing a rename or reading the file.
            if getattr(exc, "winerror", None) not in (5, 32, 33):
                raise
            time.sleep(delay)
    os.replace(source, destination)


def tag(namespace, name):
    return f"{{{namespace}}}{name}"


def _part_name(name):
    components = name.split("/")
    if (not name or any(x in ("", ".", "..") for x in components)
            or re.search(r"[\\:%?#\x00-\x1f]", name)):
        raise ValueError(f"Invalid OPC part name: {name!r}")
    return name


@contextmanager
def open_package(path):
    """Limit the central directory before ZipFile allocates per-member metadata."""
    with Path(path).open("rb") as file:
        size = file.seek(0, 2)
        if size > MAX_PACKAGE:
            raise ValueError("DOCX exceeds the package size limit")
        file.seek(max(size - 65557, 0))
        tail = file.read()
        marker = tail.rfind(b"PK\x05\x06")
        if marker < 0 or len(tail) - marker < 22:
            raise ValueError("Missing ZIP end-of-central-directory record")
        disk, start_disk, on_disk, entries, directory_size, _, comment = struct.unpack_from(
            "<4H2IH", tail, marker + 4
        )
        zip64 = marker >= 20 and tail[marker - 20:marker - 16] == b"PK\x06\x07"
        if (zip64
                or disk or start_disk or on_disk != entries or entries > MAX_ENTRIES
                or directory_size > MAX_XML or len(tail) - marker != 22 + comment):
            raise ValueError("Unsupported or oversized DOCX ZIP directory")
        try:
            with ZipFile(file) as archive:
                items = archive.infolist()
                if len(items) != entries:
                    raise ValueError("Inconsistent ZIP directory entry count")
                names = set()
                total = 0
                for item in items:
                    name = _part_name(item.orig_filename.removesuffix("/")).casefold()
                    if name in names:
                        raise ValueError(f"Duplicate ZIP member: {item.filename!r}")
                    names.add(name)
                    if (item.flag_bits & 1 or item.compress_type not in (ZIP_STORED, ZIP_DEFLATED)
                            or item.file_size > MAX_PART):
                        raise ValueError(f"Unsupported or oversized ZIP member: {item.filename!r}")
                    total += item.file_size
                if total > MAX_PACKAGE:
                    raise ValueError("Uncompressed DOCX exceeds the size limit")
                yield archive
        except BadZipFile as exc:
            raise ValueError(f"Invalid DOCX archive: {exc}") from exc


def _read(archive, name, limit=MAX_PART):
    try:
        info = archive.getinfo(name)
    except KeyError as exc:
        raise ValueError(f"Missing package part: {name}") from exc
    if info.file_size > limit:
        raise ValueError(f"Oversized package part: {name}")
    return archive.read(info)


def _xml(archive, name, root_tag):
    parser = ET.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False)
    try:
        root = ET.fromstring(_read(archive, name, MAX_XML), parser=parser)
    except ET.XMLSyntaxError as exc:
        raise ValueError(f"Invalid XML in {name}: {exc}") from exc
    if root.getroottree().docinfo.doctype or root.tag != root_tag:
        raise ValueError(f"Unexpected XML root or DOCTYPE in {name}")
    return root


def _relationships(archive, name):
    root = _xml(archive, name, tag(P, "Relationships"))
    result = {}
    for item in root:
        rid = item.get("Id")
        if item.tag != tag(P, "Relationship") or not rid or rid in result:
            raise ValueError(f"Invalid or duplicate relationship in {name}")
        result[rid] = item
    return result


def _target(relationship, base, kind):
    if (relationship is None or relationship.get("Type") != f"{R}/{kind}"
            or relationship.get("TargetMode", "Internal") != "Internal"):
        raise ValueError(f"Expected an internal {kind} relationship")
    target = relationship.get("Target", "")
    if target.startswith("/"):
        return _part_name(target[1:])
    return _part_name(base + target)


def _content_types(archive):
    defaults, overrides = {}, {}
    for item in _xml(archive, "[Content_Types].xml", tag(CT, "Types")):
        if item.tag == tag(CT, "Default"):
            key, table = item.get("Extension", "").lower(), defaults
        elif item.tag == tag(CT, "Override"):
            key, table = item.get("PartName", ""), overrides
        else:
            raise ValueError("Unexpected OPC content-type declaration")
        if not key or key in table or not item.get("ContentType"):
            raise ValueError("Invalid or duplicate OPC content type")
        table[key] = item.get("ContentType")

    def resolve(name):
        return overrides.get("/" + name, defaults.get(name.rsplit(".", 1)[-1].lower(), ""))
    return resolve


def equation_parts(archive, expected, *, sample=False):
    """Yield the validated embedding and preview part names in document order."""
    root_rels = _relationships(archive, "_rels/.rels")
    offices = [r for r in root_rels.values() if r.get("Type") == f"{R}/officeDocument"]
    if len(offices) != 1:
        raise ValueError("Expected one main Word document relationship")
    main = _target(offices[0], "", "officeDocument")
    content_type = _content_types(archive)
    if content_type(main) != DOCUMENT_TYPE:
        raise ValueError("Expected a DOCX main document part")
    root = _xml(archive, main, tag(W, "document"))
    if not sample and next(root.iter(tag(M, "oMath"), tag(M, "oMathPara")), None) is not None:
        raise ValueError("Unexpected native Word math in equation collection")
    objects = list(root.iter(tag(O, "OLEObject")))
    if len(objects) != expected:
        raise ValueError(f"Expected {expected} embedded objects, found {len(objects)}")
    base, _, filename = main.rpartition("/")
    base = (base + "/") if base else ""
    rels = _relationships(archive, base + "_rels/" + filename + ".rels")
    object_ids, shape_ids, embeddings = set(), set(), set()
    for obj in objects:
        parent = obj.getparent()
        if (obj.get("Type") != "Embed" or obj.get("ProgID") != PROG_ID
                or parent is None or parent.tag != tag(W, "object")):
            raise ValueError("Expected an embedded Equation.DSMT4 Word object")
        shape_id, object_id = obj.get("ShapeID"), obj.get("ObjectID")
        if (not object_id or not re.fullmatch(r"_[0-9]{1,10}", object_id)
                or int(object_id[1:]) > 2147483647 or object_id in object_ids
                or not shape_id or shape_id in shape_ids):
            raise ValueError("Missing or duplicate OLE object/shape identifier")
        object_ids.add(object_id)
        shape_ids.add(shape_id)
        shapes = [s for s in parent.findall(tag(V, "shape")) if s.get("id") == shape_id]
        images = shapes[0].findall(tag(V, "imagedata")) if len(shapes) == 1 else []
        if len(images) != 1:
            raise ValueError(f"Missing or ambiguous VML preview for {shape_id}")
        embedded = _target(rels.get(obj.get(tag(R, "id"))), base, "oleObject")
        preview = _target(rels.get(images[0].get(tag(R, "id"))), base, "image")
        if embedded in embeddings or content_type(embedded) != OLE_TYPE:
            raise ValueError(f"Duplicate or incorrectly typed embedding: {embedded}")
        embeddings.add(embedded)
        media_type = content_type(preview)
        if not (media_type.startswith("image/") if sample else media_type == "image/png"):
            raise ValueError(f"Invalid preview content type: {preview}")
        yield embedded, preview


def read_sample_object(path):
    """Read a single explicitly supplied Word equation; previews are never executed."""
    with open_package(path) as archive:
        (native, preview), = equation_parts(archive, 1, sample=True)
        if not _read(archive, preview):
            raise ValueError("Empty preview in sample")
        return _read(archive, native)
