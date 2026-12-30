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
    SUB2 = 12
    SYMBOL = 13
    SUBSYMBOL = 14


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


def character(text, face, glyph=None, accent=None, function_start=False):
    options = (4 if glyph is not None else 0) | (1 if accent else 0) | (2 if function_start else 0)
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


# Verified against MathType 7 native alphabet samples (26 letters) and
# the original Ocean Engineering manuscript (script N, W and set-minus).
# MTCode has non-contiguous legacy values for script letters with Unicode
# Letterlike Symbols equivalents.  The font position is the actual ASCII letter.
SCRIPT_CODES = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", (
    0xF100,0x212C,0xF102,0xF103,0x2130,0x2131,0xF106,0x210B,0x2110,
    0xF109,0xF10A,0x2112,0x2133,0xF10D,0xF10E,0xF10F,0xF110,0x211B,
    0xF112,0xF113,0xF114,0xF115,0xF116,0xF117,0xF118,0xF119)))
EXTRA = {
 'ldots': ('…',6,0xBC), 'ell': ('ℓ',11,0x6C), 'mid': ('∣',12,None),
 'varnothing': ('∅',6,0xC6), 'setminus': ('∖',-1,0x82),
 'Longleftrightarrow': ('⇔',6,0xDB), 'Leftrightarrow': ('⇔',6,0xDB), 'subsetneq': ('⊊',-2,0xD6),
}
# Explicit TeX spacing represented by native MTCode space records.
SPACE_CODES = { ' ':0xEF04, 'quad':0xEF05, 'qquad':0xEF06, ',':0xEF07 }
EXTRA['asterisk']=('*',2,None)
def serialize_extended(n,style=3,comma=2,size=Size.FULL):
    op,val,ch=n.operator,n.value,n.children
    def w(v):return serialize_extended(v,style,comma,size)
    def arg(v):return slot(None if v is None else w(v))
    script_size=Size.SUBSCRIPT if size==Size.FULL else Size.SUB2
    sub=bytes([script_size])
    large=bytes([Size.SYMBOL if size==Size.FULL else Size.SUBSYMBOL])
    def script(v):return slot(None if v is None else serialize_extended(v,style,comma,script_size))
    def restored(data):return data+bytes([size])
    if op=='list':
        out=[];i=0
        while i<len(ch):
            x=ch[i]
            if (i+1<len(ch) and x.operator=='letter' and x.value.isascii() and x.value.isalpha()
                and ch[i+1].operator=='letter' and ch[i+1].value=='′'):
                out.append(character(x.value,style,accent=5));i+=2;continue
            out.append(w(x));i+=1
        return b''.join(out)
    if op=='scriptglyph':return character(chr(SCRIPT_CODES[val]),-1,ord(val))
    if op=='letterbold':return character(val,7)
    if op=='space':return character(chr(SPACE_CODES[val]),24)
    if op=='extra':
        c,f,g=EXTRA[val];return character(c,f,g)
    if op=='cjktext':return b''.join(character(c,12) for c in val)
    if op=='letter':
        if style==7 and val.isascii() and val.isdigit():return character(val,7)
        return symbol(val,style,comma)
    if op=='style':return serialize_extended(ch[0],STYLES[val],comma,size)
    if op=='function':return b''.join(character(c,2,function_start=i==0) for i,c in enumerate(val))
    if op=='fraction':return template(11,0,*map(arg,ch))
    if op=='sqrt':return restored(template(10,0,arg(ch[0]),sub,slot(None)))
    if op=='scripts':
        base,low,up=ch;both=low is not None and up is not None
        sel=29 if both else 27 if up is None else 28
        # tmSUB, tmSUP and tmSUBSUP all have exactly two slots, lower
        # then upper; the combined template has no leading null slot.
        return w(base)+restored(template(sel,0,sub,script(low),script(up)))
    if op=='fence':
        left,inner,right=ch;variation=int(bool(left))+2*int(bool(right))
        return template(FENCES[val],variation,arg(inner),*[character(mark,22) for mark in (left,right) if mark])
    if op=='matrix' and val=='aligned':
        # MTEF PILE, relational horizontal alignment. MTCode EF00 with
        # fnMARKER (23) has zero printed width and overrides auto alignment.
        anchor=character(chr(0xEF00),23)
        return bytes([4,0,4,1])+b''.join(slot(w(left)+anchor+w(right)) for left,right in ch)+bytes(1)
    if op=='matrix' and val=='gathered':
        # Native centered PILE; nested anchored derivations remain editable.
        return bytes([4,0,2,1])+b''.join(slot(w(row[0])) for row in ch)+bytes(1)
    if op=='matrix' and val=='binom':
        return bytes([4,0,2,1])+b''.join(slot(w(row[0])) for row in ch)+b'\x00'
    if op=='matrix':
        rows,cols=len(ch),len(ch[0]);halign=1
        hdr=bytes([5,0,1,halign,1,rows,cols])+bytes((rows+4)//4+(cols+4)//4)
        return hdr+b''.join(slot(serialize_extended(cell,style,3 if val=='cases' else comma,size) or None) for row in ch for cell in row)+bytes(1)
    if op=='accent':
        inner=ch[0]
        while inner.operator=='list' and len(inner.children)==1:inner=inner.children[0]
        if val in ('underline','widehat',*ACCENT_IDS) and inner.operator=='letter' and inner.value.isascii() and inner.value.isalpha():
            return character(inner.value,style,accent=29 if val=='underline' else 9 if val=='widehat' else ACCENT_IDS[val])
        content=arg(ch[0])
        if val in ('widehat','hat'):return template(33,0,content,character('\u0302',22))
        if val in ('overline','bar'):return template(13,0,content)
        if val in ('vec','overrightarrow'):return template(31,2,content,character('\u20d7',22))
        raise UnsupportedFormula('Unsupported extended accent target '+val)
    if op=='limit':
        # Native tmLIM has a base LINE followed by lower and upper limits,
        # as observed in MathType 7 max/min specimens.
        return restored(template(23,0x10,slot(w(Expr('function',val))),sub,script(ch[0]),slot(None)))
    if op=='operator':
        low,up,operand=ch
        sel,variation,c={'int':(15,1,'∫'),'sum':(16,64,'∑'),'prod':(17,64,'∏'),'bigcup':(19,64,'∪'),'bigcap':(20,64,'∩')}[val]
        if up is not None:variation|=0x20
        if low is not None:variation|=0x10
        sign=character(c,11,0x55 if val=='bigcup' else 0x49) if val in ('bigcup','bigcap') else symbol(c,style,comma)
        return restored(template(sel,variation,arg(operand),sub,script(low),script(up),large,sign))
    raise UnsupportedFormula('Unsupported compatibility AST '+op)

