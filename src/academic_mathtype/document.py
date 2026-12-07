"""Build native equation collections with OPC parts and independently drawn previews."""

from io import BytesIO
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from threading import RLock

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from docx.shared import Mm, Pt
from lxml import etree as ET
from PIL import Image, ImageChops

from .formula import COMMAND_SYMBOL, LEXEME, UnsupportedFormula, compile_latex
from .native import pack_ole, read_equation
from .opc import MAX_PACKAGE, O, OLE_TYPE, PROG_ID, R, V, W, equation_parts, open_package, replace_file, tag

_RENDER_LOCK = RLock()
_MAX_PIXELS = 16_000_000
_MAX_CASES = 1000
_GLYPH_TEX = {symbol: "\\" + command + " " for command, symbol in COMMAND_SYMBOL.items()
              if not symbol.isascii() and command.isalpha()}
_GLYPH_TEX.update({"−": "-", "∑": r"\sum ", "∏": r"\prod ", "∫": r"\int ",
                   "ο": "o", "∥": r"\parallel ", "‖": r"\|", "·": r"\cdot ",
                   # Keep the historical Unicode epsilon preview mapping.
                   "ε": r"\epsilon "})
_GLYPH_TEX.update({a: r"\mathrm{" + b + "}" for a, b in zip("ΑΒΕΖΗΙΚΜΝΟΡΤΧ", "ABEZHIKMNOPTX")})


def _render_source(source, *, mathtext=False):
    # Re-emit only tokens consumed by the math grammar. Whitespace around TeX
    # control words ends the word; literal input is never inserted into a TeX file.
    pieces = []
    for match in LEXEME.finditer(source):
        token = match[0]
        if token == "%":
            raise UnsupportedFormula("Unescaped percent in preview")
        if token in {"∑", "∏", "∫"}:
            # A literal Unicode operator is a CHAR in MTEF. Group the text-size
            # glyph so TeX does not assign large-operator limits to its scripts.
            pieces.append(token if mathtext else r"{\textstyle" + _GLYPH_TEX[token] + "}")
        elif token in (r"\lVert", r"\rVert"):
            pieces.append(r"\|")
        elif mathtext and token in (r"\mod", r"\tfrac"):
            pieces.append(r"\operatorname{mod}" if token == r"\mod" else r"\frac ")
        elif token in _GLYPH_TEX:
            pieces.append(_GLYPH_TEX[token])
        elif token.startswith("\\") and token[1:].isalpha():
            pieces.append(token + " ")
        else:
            pieces.append(token)
    text = "".join(pieces)
    if "^^" in text or any(c in text for c in "$#~"):
        raise UnsupportedFormula("Unsupported TeX special character in preview")
    return text


def _check_pixels(image):
    if image.width * image.height > _MAX_PIXELS:
        raise ValueError("Preview exceeds the 16-megapixel limit")


def _preview(source, inline):
    use_tex = bool(shutil.which("latex") and shutil.which("dvipng"))
    text = _render_source(source, mathtext=not use_tex)
    if use_tex:
        mode = r"\textstyle " if inline else r"\displaystyle "
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "preview.tex").write_text(
                "\\documentclass[12pt]{article}\n\\usepackage{amsmath,amssymb}\n"
                "\\pagestyle{empty}\n\\begin{document}\n\\noindent\\hbox{$" + mode + text
                + "$}\n\\end{document}\n", encoding="ascii",
            )
            commands = [
                ["latex", "-no-shell-escape", "-interaction=batchmode", "-halt-on-error", "preview.tex"],
                ["dvipng", "-D", "360", "-T", "tight", "-bg", "White", "-o", "preview.png", "preview.dvi"],
            ]
            for command in commands:
                result = subprocess.run(command, cwd=tmp, stdin=subprocess.DEVNULL,
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                        timeout=20, env={**os.environ, "openin_any": "p", "openout_any": "p"})
                if result.returncode:
                    raise UnsupportedFormula(f"{command[0]} failed to render preview (exit {result.returncode})")
            with Image.open(directory / "preview.png") as rendered:
                _check_pixels(rendered)
                image = rendered.convert("RGB")
    else:
        from matplotlib.font_manager import FontProperties
        from matplotlib.mathtext import math_to_image
        import matplotlib
        output = BytesIO()
        try:
            with _RENDER_LOCK, matplotlib.rc_context({"mathtext.fontset": "stix", "text.usetex": False}):
                math_to_image(f"${text}$", output, prop=FontProperties(size=13),
                              dpi=360, format="png", color="black")
        except (ValueError, RuntimeError) as exc:
            raise UnsupportedFormula("Mathtext rejected the preview; install latex, amsmath, "
                                     "amssymb and dvipng for the full preview dialect") from exc
        output.seek(0)
        with Image.open(output) as rendered:
            _check_pixels(rendered)
            rgba = rendered.convert("RGBA")
            image = Image.new("RGB", rgba.size, "white")
            image.paste(rgba, mask=rgba.getchannel("A"))
    box = ImageChops.difference(image, Image.new("RGB", image.size, "white")).getbbox()
    if box is None:
        raise UnsupportedFormula("Formula produced a blank preview")
    image = image.crop(box)
    preview = Image.new("RGB", (image.width + 8, image.height + 8), "white")
    preview.paste(image, (4, 4))
    output = BytesIO()
    preview.save(output, format="PNG")
    return output.getvalue(), preview.size


def _append_equation(run, index, embedded, preview, size, inline):
    # Each OLE part is separately editable even when two equations have the same source.
    part = run.part
    base = f"/word/embeddings/formula{index}.bin"
    native_id = part.relate_to(Part(PackURI(base), OLE_TYPE, embedded, part.package), RT.OLE_OBJECT)
    image_id = part.relate_to(
        Part(PackURI(f"/word/media/formula{index}.png"), "image/png", preview, part.package), RT.IMAGE
    )
    # Rasterization at 360 dpi gives five pixels per typographic point.
    width, height = (pixels / 5 for pixels in size)
    scale = min(1, 440 / width, (17 if inline else 85) / height)
    width, height = width * scale, height * scale
    obj = ET.SubElement(run._r, tag(W, "object"), {
        tag(W, "dxaOrig"): str(max(1, round(20 * width))),
        tag(W, "dyaOrig"): str(max(1, round(20 * height))),
    }, nsmap={"v": V, "o": O})
    sid = f"_x0000_i{1024 + index}"
    # A self-contained rectangular VML picture frame (VML imagedata, §14.1.2.11).
    shape = ET.SubElement(obj, tag(V, "shape"), id=sid, coordsize="100,100",
                          path="m0,0 l100,0,100,100,0,100 x e", filled="f", stroked="f",
                          style=f"width:{width:.2f}pt;height:{height:.2f}pt")
    shape.set(tag(O, "ole"), "")
    ET.SubElement(shape, tag(V, "imagedata"), {tag(R, "id"): image_id, tag(O, "title"): ""})
    ET.SubElement(obj, tag(O, "OLEObject"), {
        "Type": "Embed", "ProgID": PROG_ID, "ShapeID": sid,
        "ObjectID": f"_{index}", "DrawAspect": "Content", tag(R, "id"): native_id,
    })


def validate_docx(path, expected):
    """Verify the bounded ZIP/OPC graph, CFB native streams and decoded PNGs."""
    if type(expected) is not int or not 1 <= expected <= _MAX_CASES:
        raise ValueError(f"Expected count must be between 1 and {_MAX_CASES}")
    with open_package(path) as archive:
        bad_part = archive.testzip()
        if bad_part is not None:
            raise ValueError(f"DOCX CRC check failed for {bad_part}")
        for embedded, preview in equation_parts(archive, expected):
            try:
                read_equation(archive.read(embedded))
                png = archive.read(preview)
                with Image.open(BytesIO(png), formats=["PNG"]) as image:
                    _check_pixels(image)
                    image.verify()
                with Image.open(BytesIO(png), formats=["PNG"]) as image:
                    image.load()
            except (OSError, ValueError, SyntaxError) as exc:
                raise ValueError(f"Invalid equation parts {embedded}, {preview}: {exc}") from exc
    return True


def build_docx(cases, out, title="MathType equation collection", per_page=5):
    """Compile a collection atomically. Return its path after structural validation."""
    if type(per_page) is not int or per_page <= 0:
        raise ValueError("per_page must be a positive integer")
    if not isinstance(cases, (list, tuple)) or not 1 <= len(cases) <= _MAX_CASES:
        raise ValueError(f"Supply 1 to {_MAX_CASES} equation cases")
    if not isinstance(title, str) or len(title) > 512:
        raise ValueError("Title must be a string of at most 512 characters")
    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Mm(210), Mm(297)
    section.left_margin = section.right_margin = Mm(22)
    section.top_margin = section.bottom_margin = Mm(18)
    seen = set()
    size_total = 0
    for index, case in enumerate(cases, 1):
        if not isinstance(case, dict) or any(not isinstance(case.get(key), str)
                or not case[key].strip() for key in ("id", "label", "latex")):
            raise ValueError(f"Case {index} requires nonempty id, label, and latex strings")
        case_id = case["id"]
        if len(case_id) > 256 or len(case["label"]) > 2048:
            raise ValueError(f"Case {index}: oversized id or label")
        inline = case.get("inline", False)
        if case_id in seen or not isinstance(inline, bool):
            raise ValueError(f"Case {index}: duplicate id or invalid inline flag ({case_id})")
        seen.add(case_id)
        try:
            body = compile_latex(case["latex"])
            embedded = pack_ole(body, inline=inline)
            preview, size = _preview(case["latex"], inline)
        except (UnsupportedFormula, subprocess.TimeoutExpired) as exc:
            raise UnsupportedFormula(f"Case {case_id}: {exc}") from exc
        size_total += len(embedded) + len(preview)
        if size_total > MAX_PACKAGE:
            raise ValueError("Generated equation collection exceeds package size limit")
        if (index - 1) % per_page == 0:
            if index > 1:
                doc.add_page_break()
            doc.add_heading(title if index == 1 else f"{title} (continued)", level=1)
        label = doc.add_paragraph()
        label.paragraph_format.keep_with_next = True
        label.add_run(f"{case_id}  |  {case['label']}").bold = True
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.space_after = Pt(8)
        if inline:
            paragraph.add_run("In-line equation: ")
        else:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _append_equation(paragraph.add_run(), index, embedded, preview, size, inline)
        if inline:
            paragraph.add_run(" within normal body text.")
    out = Path(out)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        staged = Path(tmp) / "collection.docx"
        doc.save(staged)
        validate_docx(staged, len(cases))
        replace_file(staged, out)
    return out
