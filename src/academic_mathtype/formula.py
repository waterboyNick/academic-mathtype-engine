"""Parse the supported TeX math dialect with source positions and bounded recursion."""
import re
from html.entities import name2codepoint

from .records import (ACCENT_IDS, GLYPHS, GREEK_GLYPHS, STYLES, Expr, UnsupportedFormula,
                      serialize, serialize_extended, EXTRA, SPACE_CODES)

GREEK_NAMES = (
    "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi pi rho "
    "sigma tau upsilon phi chi psi omega Gamma Delta Theta Lambda Xi Pi Sigma Upsilon Phi Psi Omega"
).split()
COMMAND_SYMBOL = {name: chr(name2codepoint[name]) for name in GREEK_NAMES}
COMMAND_SYMBOL.update({
    "vartheta": "ϑ", "phi": "ϕ", "varphi": "φ", "varsigma": "ς", "varpi": "ϖ",
    "pm": "±", "times": "×", "div": "÷", "le": "≤", "leq": "≤", "ge": "≥",
    "geq": "≥", "ne": "≠", "neq": "≠", "approx": "≈", "in": "∈", "notin": "∉",
    "partial": "∂", "nabla": "∇", "infty": "∞", "to": "→", "rightarrow": "→",
    "leftarrow": "←", "leftrightarrow": "↔", "cup": "∪", "cap": "∩", "subset": "⊂",
    "subseteq": "⊆", "cdot": "⋅", "parallel": "∥", "forall": "∀", "exists": "∃",
    "{": "{", "}": "}", "|": "‖",
    # The historical epsilon already uses U+03B5; preserve its bytes.
    "varepsilon": "ε", "prime": "′", "%": "%",
})
FUNCTIONS = frozenset("arg cos cosh cot coth csc det dim exp gcd ln log max min mod sec sin sinh tan tanh".split())
SPACING = frozenset([",", ";", "!", " ", "enspace", "quad", "qquad"])
ACCENTS = set(ACCENT_IDS) | {"widehat", "overline", "overrightarrow", "vec"}
MATRIX_FENCES = {"matrix": ("", ""), "pmatrix": ("(", ")"), "bmatrix": ("[", "]"),
                 "cases": (r"\{", "."), "vmatrix": ("|", "|"), "Vmatrix": (r"\|", r"\|")}
DELIMITERS = {
    "(": ("round", "("), ")": ("round", ")"), "[": ("square", "["), "]": ("square", "]"),
    r"\{": ("brace", "{"), r"\}": ("brace", "}"), "|": ("absolute", "|"),
    r"\|": ("norm", "‖"), r"\lVert": ("norm", "‖"), r"\rVert": ("norm", "‖"), ".": ("", "")
}
TERM_END = frozenset(r"+ - = < > , ; \le \leq \ge \geq \ne \neq \approx ≤ ≥ ≠ ≈".split())
LEXEME = re.compile(r"\\[A-Za-z]+|\\[^\n\r]|[^\s]")
MAX_TOKENS = 700


class _Reader:
    def __init__(self, source):
        if not isinstance(source, str) or len(source) > 16384:
            raise UnsupportedFormula("Expected a formula of at most 16384 characters")
        if any(ord(char) < 32 and char not in "\r\n\t" for char in source):
            raise UnsupportedFormula("Control character in formula")
        self.tokens = list(LEXEME.finditer(source))
        if not 1 <= len(self.tokens) <= MAX_TOKENS:
            raise UnsupportedFormula(f"Expected 1 to {MAX_TOKENS} tokens")
        self.position = 0
        self.end = len(source)
        self.source = source

    def error(self, message):
        index = self.tokens[self.position].start() if self.position < len(self.tokens) else self.end
        return UnsupportedFormula(f"{message} at character {index + 1}")

    def look(self, offset=0):
        index = self.position + offset
        return self.tokens[index][0] if index < len(self.tokens) else None

    def consume(self, expected=None):
        actual = self.look()
        if actual is None or (expected is not None and actual != expected):
            raise self.error(f"Expected {expected or 'an operand'}, found {actual or 'end of input'}")
        self.position += 1
        return actual

    def braced(self, depth):
        self.consume("{")
        item = self.sequence({"}"}, depth + 1)
        self.consume("}")
        return item

    def indices(self, depth):
        indices = {}
        while self.look() in {"^", "_"}:
            marker = self.consume()
            if marker in indices:
                raise self.error("Repeated script marker " + marker)
            indices[marker] = self.atom(depth + 1)
        return indices.get("_"), indices.get("^")

    def sequence(self, stops, depth):
        if depth > 64:
            raise self.error("Formula nesting exceeds 64 levels")
        items = []
        while (token := self.look()) is not None and token not in stops:
            if token in {r"\int", r"\sum", r"\prod"}:
                name = self.consume()[1:]
                lower, upper = self.indices(depth)
                operand = self.sequence(stops | TERM_END, depth + 1)
                if not operand.children:
                    raise self.error(f"Missing operand for {name}; brace signed operands")
                item = Expr("operator", name, (lower, upper, operand))
            elif token == r"\lim" or (token in {r"\min", r"\max"} and self.look(1) == "_"):
                name = self.consume()[1:]
                lower, upper = self.indices(depth)
                if lower is None or upper is not None:
                    raise self.error(f"{name} requires one lower limit")
                item = Expr("limit", name, (lower,))
            else:
                item = self.atom(depth)
                lower, upper = self.indices(depth)
                if lower is not None or upper is not None:
                    item = Expr("scripts", children=(item, lower, upper))
            items.append(item)
        return Expr("list", children=tuple(items))

    def fence(self, left, inner, right):
        if left not in DELIMITERS or right not in DELIMITERS:
            raise self.error("Unsupported delimiter")
        a, lchar = DELIMITERS[left]
        b, rchar = DELIMITERS[right]
        if (a and b and a != b) or not (a or b):
            raise self.error("Unsupported delimiter pair")
        return Expr("fence", a or b, (lchar, inner, rchar))

    def environment_name(self):
        self.consume("{")
        name = []
        while self.look() != "}":
            name.append(self.consume())
        self.consume("}")
        return "".join(name)

    def matrix(self, depth):
        env = self.environment_name()
        if env not in MATRIX_FENCES:
            raise self.error(f"Unsupported environment {env}")
        rows, row = [], []
        while True:
            row.append(self.sequence({"&", r"\\", r"\end"}, depth + 1))
            if len(row) > 12 or len(rows) >= 12:
                raise self.error("Matrix exceeds 12 by 12")
            separator = self.consume()
            if separator == "&":
                continue
            if rows and len(rows[0]) != len(row):
                raise self.error("Unequal matrix row lengths")
            rows.append(tuple(row))
            row = []
            if separator == r"\end":
                break
        if self.environment_name() != env:
            raise self.error("Mismatched environment name")
        table = Expr("matrix", env, tuple(rows))
        left, right = MATRIX_FENCES[env]
        return self.fence(left, table, right) if left else table

    def atom(self, depth):
        if self.look() == "{":
            return self.braced(depth)
        token = self.consume()
        if not token.startswith("\\"):
            if (token in GLYPHS or token in GREEK_GLYPHS or
                    token.isascii() and (token.isalnum() or token in "-()[]|.,:;/!")):
                return Expr("letter", token)
            raise self.error(f"Unexpected character {token!r}")
        name = token[1:]
        if name in COMMAND_SYMBOL:
            return Expr("letter", COMMAND_SYMBOL[name])
        if name in FUNCTIONS:
            return Expr("function", name)
        if name in SPACING:
            return Expr("list")
        if name in {"frac", "dfrac", "tfrac"}:
            return Expr("fraction", children=(self.braced(depth), self.braced(depth)))
        if name == "sqrt":
            return Expr("sqrt", children=(self.braced(depth),))
        if name in STYLES or name in ACCENTS:
            return Expr("style" if name in STYLES else "accent", name, (self.braced(depth),))
        if name == "left":
            left = self.consume()
            content = self.sequence({r"\right"}, depth + 1)
            self.consume(r"\right")
            return self.fence(left, content, self.consume())
        if name == "begin":
            return self.matrix(depth)
        raise self.error(f"Unsupported command {token!r}")


def _compile_legacy(s):
    """Return the MTEF object-list bytes for one supported LaTeX expression."""
    reader = _Reader(s)
    tree = reader.sequence(set(), 0)
    return serialize(tree)


# Extended grammar integrated into the canonical compiler.
class _ExtendedReader(_Reader):
    def __init__(self, source):
        super().__init__(source)
        self.aligned_spans = []

    def arg(self, depth):
        return self.braced(depth) if self.look()=='{' else self.atom(depth+1)
    def sequence(self, stops, depth):
        if depth>64: raise self.error('Formula nesting exceeds 64 levels')
        items=[]
        while (token:=self.look()) is not None and token not in stops:
            if token==r'\displaystyle':
                self.consume()
                continue
            if token in {r'\sum',r'\prod',r'\int',r'\bigcup',r'\bigcap'}:
                name=self.consume()[1:]
                lower,upper=self.indices(depth)
                operand=self.sequence(stops|TERM_END,depth+1)
                if not operand.children:raise self.error('Missing operand for '+name)
                item=Expr('operator',name,(lower,upper,operand))
            elif token==r'\lim' or (token in {r'\min',r'\max'} and self.look(1)=='_'):
                name=self.consume()[1:]
                lower,upper=self.indices(depth)
                if lower is None or upper is not None:raise self.error('Invalid lower limit')
                item=Expr('limit',name,(lower,))
            else:
                item=self.atom(depth)
                # MathType's native prime CHAR carries a raised glyph; a distinct
                # standalone prime corresponds to the original MathType7 draft.
                lower,upper=self.indices(depth)
                if lower is not None or upper is not None:item=Expr('scripts',children=(item,lower,upper))
            items.append(item)
        return Expr('list',children=tuple(items))
    def matrix(self,depth):
        begin = self.tokens[self.position-1].start()
        env=self.environment_name()
        begin_end=self.tokens[self.position-1].end()
        if env not in MATRIX_FENCES and env not in ('aligned','gathered'):
            raise self.error('Unsupported environment '+env)
        rows=[];row=[];spans=[];amps=[];row_start=begin_end
        while True:
            row.append(self.sequence({'&',r"\\",r'\end'},depth+1))
            if len(row)>12 or len(rows)>=12:raise self.error('Matrix exceeds 12 by 12')
            sep=self.consume()
            token=self.tokens[self.position-1]
            if sep=='&':
                amps.append((token.start(),token.end()))
                continue
            if rows and len(rows[0])!=len(row):raise self.error('Unequal matrix row lengths')
            rows.append(tuple(row));row=[]
            spans.append((row_start,token.start(),tuple(amps)))
            amps=[];row_start=token.end()
            if sep==r'\end':
                end_start=token.start()
                break
        if self.environment_name()!=env:raise self.error('Mismatched environment name')
        if env=='aligned':
            if len(rows[0])!=2:raise self.error('Expected two aligned columns')
            self.aligned_spans.append((begin,begin_end,end_start,self.tokens[self.position-1].end(),tuple(spans),tuple(rows)))
            return Expr('matrix','aligned',tuple(rows))
        if env=='gathered':
            if len(rows[0])!=1:raise self.error('Expected one gathered column')
            return Expr('matrix','gathered',tuple(rows))
        table=Expr('matrix',env,tuple(rows));left,right=MATRIX_FENCES[env]
        return self.fence(left,table,right) if left else table
    def atom(self,depth):
        if depth>64: raise self.error('Formula nesting exceeds 64 levels')
        token=self.look()
        if not token:raise self.error('Missing operand')
        if token==r'\begin':
            self.consume();return self.matrix(depth)
        if token in {r'\mathcal',r'\mathbb'}:
            name=self.consume()[1:];v=self.arg(depth)
            while v.operator=='list' and len(v.children)==1:v=v.children[0]
            if v.operator!='letter':raise self.error('Expected one alphabet glyph')
            if name=='mathcal' and v.value in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':return Expr('scriptglyph',v.value)
            if name=='mathbb' and v.value=='1':return Expr('letterbold','1')
            raise self.error('Unsupported extended alphabet glyph')
        if token in (r'\operatorname',r'\text'):
            name=self.consume()[1:];self.consume('{');chars=[]
            text_start=self.tokens[self.position-1].end()
            while self.look()!='}':
                c=self.consume()
                if not(c.isascii() and c.isalnum() or name=='text' and '\u4e00'<=c<='\u9fff'):
                    raise self.error('Unsupported operator or text character')
                chars.append(c)
            if self.look()!='}' or not chars:raise self.error('Empty operator or text')
            if any(c.isspace() for c in self.source[text_start:self.tokens[self.position].start()]):
                raise self.error('Spaces in literal operator or CJK text are not verified')
            self.consume('}')
            return Expr('function' if name=='operatorname' else 'cjktext',''.join(chars))
        if token[1:] in SPACING and token.startswith('\\'):
            self.consume()
            if token[1:] not in SPACE_CODES:raise self.error('Unverified spacing command '+token)
            return Expr('space',token[1:])
        if token==r'\Pr':
            self.consume();return Expr('function','Pr')
        if token and token[1:] in EXTRA and token.startswith('\\'):
            self.consume();return Expr('extra',token[1:])
        if token in ("'","*"):
            self.consume();return Expr('letter','′') if token=="'" else Expr('extra','asterisk')
        if token in (r'\frac',r'\dfrac',r'\tfrac',r'\binom'):
            name=self.consume()[1:];a,b=self.arg(depth),self.arg(depth)
            return Expr('fraction',children=(a,b)) if name!='binom' else Expr('fence','round',('(',Expr('matrix','binom',((a,),(b,))),')'))
        if token[1:] in STYLES or token[1:] in ACCENT_IDS or token in (r'\widehat',r'\overline',r'\overrightarrow',r'\vec',r'\underline'):
            name=self.consume()[1:]
            return Expr('style' if name in STYLES else 'accent',name,(self.arg(depth),))
        return super().atom(depth)


def display_tex(tex):
    """Normalize the two explicitly authorized equivalent notations for previews."""
    return re.sub(r'\\mathbb\s*(?:\{1\}|1)', r'\\mathbf{1}', tex).replace(
        r'\Longleftrightarrow', r'\Leftrightarrow')


def _empty_cell(node):
    """A continuation has no visible left-hand expression (including {} or spaces)."""
    return node.operator == "space" or (
        node.operator == "list" and all(_empty_cell(c) for c in node.children))


def _row_groups(rows, alignment):
    """Partition independent rows and their contiguous continuation lines.

    A nonempty left cell starts a new equation. An empty left cell resumes
    the preceding equation at the explicit TeX anchor. This conservative rule
    avoids guessing equivalence of different left-hand expressions. A caller
    can explicitly request the original relational behavior.
    """
    if alignment == "relational":
        return [(0, len(rows), True)]
    groups = []
    start = 0
    for i in range(1, len(rows)):
        if not _empty_cell(rows[i][0]):
            groups.append((start, i, i-start > 1 or _empty_cell(rows[start][0])))
            start = i
    groups.append((start, len(rows), len(rows)-start > 1 or _empty_cell(rows[start][0])))
    return groups


def _layout_tree(node, alignment):
    def descend(x):
        if isinstance(x, Expr):
            return _layout_tree(x, alignment)
        if isinstance(x, tuple):
            return tuple(descend(t) for t in x)
        return x
    children = tuple(descend(c) for c in node.children)
    if node.operator != "matrix" or node.value != "aligned":
        return Expr(node.operator, node.value, children)
    groups = _row_groups(children, alignment)
    if len(groups)==1 and groups[0][2]:
        return Expr("matrix","aligned",children)
    rows = []
    for start, end, anchored in groups:
        if anchored:
            row = Expr("matrix","aligned",children[start:end])
        else:
            left,right = children[start]
            row = Expr("list",children=left.children + right.children)
        rows.append((row,))
    return Expr("matrix","gathered",tuple(rows))


def layout_tex(tex, *, alignment="auto"):
    """Return preview TeX with the same row groups as the native compiler.

    Only alignment delimiters are changed; literal math tokens and order are
    preserved. No TeX execution, source regex splitting, or guessing of nested
    matrix/cases delimiters is involved. Use alignment="relational" to retain
    every explicit & anchor.
    """
    if alignment not in ("auto","relational"):
        raise ValueError("alignment must be auto or relational")
    tex = display_tex(tex)
    reader = _ExtendedReader(tex)
    reader.sequence(set(),0)
    edits = []
    for begin,begin_end,end_start,end,spans,rows in reader.aligned_spans:
        groups = _row_groups(rows, alignment)
        if len(groups)==1 and groups[0][2]:
            continue
        edits.extend([(begin,begin_end,r"\begin{gathered}"),
                      (end_start,end,r"\end{gathered}")])
        for start,stop,anchored in groups:
            if anchored:
                edits.extend([(spans[start][0],spans[start][0],r"\begin{aligned}"),
                              (spans[stop-1][1],spans[stop-1][1],r"\end{aligned}")])
            else:
                edits.extend((a,b," ") for a,b in spans[start][2])
    # Right-to-left edits retain exact source offsets, including nested groups.
    for a,b,replacement in sorted(edits, key=lambda e:(e[0],e[1]),reverse=True):
        tex=tex[:a]+replacement+tex[b:]
    return tex


def compile_latex(s, *, profile="oe", allow_equivalent=False, alignment="auto"):
    """Compile standard MathType 7 records (OE font assignments) by default.

    profile="legacy" is the immutable 1.1.0 dialect for exact historical
    reproduction. Unverified equivalents require explicit authorization.
    """
    if alignment not in ("auto","relational"):
        raise ValueError("alignment must be auto or relational")
    if profile not in ("oe", "legacy"):
        raise ValueError("profile must be oe or legacy")
    if profile == "legacy":
        if allow_equivalent:
            raise ValueError("Equivalence permission requires the standard profile")
        return _compile_legacy(s)
    if not isinstance(s, str):
        raise UnsupportedFormula("Expected a LaTeX string")
    if display_tex(s) != s and not allow_equivalent:
        raise UnsupportedFormula("Unsupported exact glyph; explicit equivalence permission required")
    reader = _ExtendedReader(s)
    ast = reader.sequence(set(), 0)
    if reader.look() is not None:
        raise reader.error("Trailing input")
    body = serialize_extended(_layout_tree(ast, alignment))
    # Fixed font-style indices: Euclid Math One = -1, Euclid Math Two = -2.
    uses_one = bool(re.search(r'\\(?:mathcal|setminus)\b',s))
    uses_two = r'\subsetneq' in s
    if uses_one or uses_two:
        body = bytes((8,6,0)) + (bytes((8,7,0)) if uses_two else b"") + body
    return body
