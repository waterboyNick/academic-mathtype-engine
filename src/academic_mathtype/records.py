"""Serialize the supported expression tree as MTEF 5 records.

Selectors, option bits and style numbers are fields of WIRIS MTEF 5.
Slot placement and size transitions are checked against the frozen source/body pairs.
"""
from dataclasses import dataclass
from enum import IntEnum
import struct


class UnsupportedFormula(ValueError):
    """The input lies outside the supported equation grammar."""


@dataclass(frozen=True)
class Expr:
    operator: str
    value: str = ""
    children: tuple = ()


class Size(IntEnum):
    FULL = 10
    SUBSCRIPT = 11
    SYMBOL = 13


# Unicode characters and their optional 8-bit Adobe Symbol glyph positions.
# None uses the MTCode alone when the typeface has no matching legacy byte.
GLYPHS = {
    "−": 45, "±": 177, "×": 180, "÷": 184, "≤": 163, "≥": 179, "≠": 185,
    "≈": 187, "∈": 206, "∉": 207, "∂": 182, "∇": 209, "∞": 165,
    "→": 174, "←": 172, "↔": 171, "∑": 229, "∏": 213, "∫": 242,
    "∪": 200, "∩": 199, "⊂": 204, "⊆": 205, "⋅": 215, "·": None, "∥": None, "‖": None,
    "∀": 34, "∃": 36, "′": 162, **{c: ord(c) for c in "+=<>"}
}
GREEK_GLYPHS = dict(zip("ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ", "ABGDEZHQIKLMNXOPRSTUFCYW"))
GREEK_GLYPHS.update({letter.lower(): glyph.lower() for letter, glyph in GREEK_GLYPHS.items()})
GREEK_GLYPHS.update({"ϕ": "j", "ϑ": "J", "ϖ": "v", "ς": "V"})


def character(text, face, glyph=None, accent=None):
    options = (4 if glyph is not None else 0) | (1 if accent else 0)
    data = struct.pack("<BBBH", 2, options, 128 + face, ord(text))
    if glyph is not None:
        data += bytes([glyph])
    if accent:
        data += bytes([6, 0, accent, 0])
    return data


def symbol(text, style, comma_style):
    if text == "-":
        text = "−"
    if text in GREEK_GLYPHS:
        return character(text, 5 if text.isupper() else 4, ord(GREEK_GLYPHS[text]))
    # Standalone U+2225: the maintainer confirmed Extra Math (face 11)
    # renders in the native editor; Symbol face 6 produced a missing glyph.
    # U+2016 and template fence marks are deliberately unchanged.
    if text == "∥":
        return character(text, 11)
    if text in GLYPHS:
        return character(text, 6, GLYPHS[text])
    if text == ",":
        style = comma_style
    elif text in "()[]{}.:;%":
        style = 2
    elif text.isdigit():
        style = 8
    elif not text.isalpha():
        style = 3
    return character(text, style)


def slot(contents):
    if contents is None:
        return bytes((1, 1))
    return bytes((1, 0)) + contents + bytes(1)


def template(selector, variation, *records, restore=False):
    result = bytes((3, 0, selector, variation, 0)) + b"".join(records) + bytes(1)
    return result + bytes([Size.FULL]) if restore else result


FENCES = {"round": 1, "brace": 2, "square": 3, "absolute": 4, "norm": 5}
STYLES = {"mathbf": 7, "mathit": 3, "mathrm": 2}
ACCENT_IDS = {"dot": 2, "ddot": 3, "hat": 9, "bar": 17}


def serialize(node, style=3, comma_style=2):
    op, value, children = node.operator, node.value, node.children

    def write(expr):
        return serialize(expr, style, comma_style)

    def argument(expr):
        return slot(None if expr is None else write(expr))

    sub_size = bytes([Size.SUBSCRIPT])
    large_symbol = bytes([Size.SYMBOL])
    if op == "list":
        return b"".join(map(write, children))
    if op == "letter":
        return symbol(value, style, comma_style)
    if op == "function":
        return b"".join(character(letter, 2) for letter in value)
    if op == "style":
        return serialize(children[0], STYLES[value], comma_style)
    if op == "fraction":
        return template(11, 0, *map(argument, children))
    if op == "sqrt":
        return template(10, 0, argument(children[0]), sub_size, slot(None), restore=True)
    if op == "scripts":
        base, lower, upper = children
        both = lower is not None and upper is not None
        selector = 29 if both else (27 if upper is None else 28)
        slots = ([slot(None)] if both else []) + [argument(lower), argument(upper)]
        return write(base) + template(selector, 0, sub_size, *slots, restore=True)
    if op == "fence":
        left, inner, right = children
        variation = int(bool(left)) + 2 * int(bool(right))
        marks = [character(mark, 22) for mark in (left, right) if mark]
        return template(FENCES[value], variation, argument(inner), *marks)
    if op == "matrix":
        rows, cols = len(children), len(children[0])
        # Each row/column boundary has a two-bit partition-line field.
        header = bytes([5, 0, 1, 1, 1, rows, cols]) + bytes((rows+4)//4 + (cols+4)//4)
        cells = (serialize(cell, style, 3 if value == "cases" else comma_style)
                 for row in children for cell in row)
        return header + b"".join(slot(cell or None) for cell in cells) + bytes(1)
    if op == "accent":
        inner = children[0]
        while inner.operator == "list" and len(inner.children) == 1:
            inner = inner.children[0]
        if (value in ACCENT_IDS and inner.operator == "letter" and
                inner.value.isascii() and inner.value.isalpha()):
            return character(inner.value, style, accent=ACCENT_IDS[value])
        content = argument(children[0])
        if value in {"widehat", "hat"}:
            return template(33, 0, content, character("\u0302", 22))
        if value in {"overline", "bar"}:
            return template(13, 0, content)
        if value in {"vec", "overrightarrow"}:
            return template(31, 2, content, character("\u20d7", 22))
        raise UnsupportedFormula(f"{value} requires a single Latin letter")
    if op == "limit":
        name = write(Expr("function", value))
        return template(22, 0x50, slot(None), sub_size, argument(children[0]),
                        slot(None), large_symbol, slot(name), restore=True)
    if op == "operator":
        lower, upper, operand = children
        selector, variation, sign = {"int": (15, 1, "∫"), "sum": (16, 64, "∑"),
                                    "prod": (17, 64, "∏")}[value]
        if upper is not None:
            variation |= 0x30
        elif lower is not None:
            variation |= 0x10
        return template(selector, variation, argument(operand), sub_size,
                        argument(lower), argument(upper), large_symbol,
                        slot(symbol(sign, style, comma_style)), restore=True)
    raise ValueError(f"Unknown expression node {op}")
