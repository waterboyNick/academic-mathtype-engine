"""Parse the supported TeX math dialect with source positions and bounded recursion."""
import re
from html.entities import name2codepoint

from .records import ACCENT_IDS, GLYPHS, GREEK_GLYPHS, STYLES, Expr, UnsupportedFormula, serialize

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


def compile_latex(s):
    """Return the MTEF object-list bytes for one supported LaTeX expression."""
    reader = _Reader(s)
    tree = reader.sequence(set(), 0)
    return serialize(tree)
