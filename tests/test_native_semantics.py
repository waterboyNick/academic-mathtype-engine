"""Native semantic regression, including mutations that used to pass byte checks."""
import unittest
from academic_mathtype import compile_latex,pack_ole
from validation.semantic_audit import audit_body,audit_ole

CASES=[
    r"x_i^2", r"x^2_i", r"x_{ij}^{\mathrm{total}}",
    r"x_{y_{k}^{n}}^{z_{i_j}}", r"\mathcal{A}_i^2+\mathcal{Z}",
    r"\frac{x_i^2}{y_j^3}",r"\sqrt{x_{i_j}^2}",
    r"\sum_{i=1}^{n} x_i",r"\sum_{i\in A}q_i",r"\sum^{n}x",
    r"\prod_{j=1}^m P_j",r"\int_0^1 f(x)\,dx",
    r"\bigcap_{i\in A}B_{i_j}",r"\bigcup_{i=1}^{n}A_i",
    r"x_{\sum_{i=1}^{n} a_i}+y",r"\min_{x_i\in A} f(x)",
    r"\begin{aligned}a&=b+c\\longname&=d\\&+e\end{aligned}",
    r"\begin{aligned}a<b&=c\\p=q&\le r\end{aligned}",
    r"\begin{aligned}x={}&a+b\\&+c\end{aligned}",
    r"\begin{aligned}f(x)&=\frac{a_i}{b_j}\\g(x)&=c\end{aligned}",
    r"\binom{n}{k}",r"\begin{cases}a,&x>0\\b,&x\le0\end{cases}",
    r"\left\{x_{i_j}:i\in A\right\}",
    r"\underline{v}+\widehat{a}_j+\bar{x}",r"f'(x)+g^{\prime}",
    r"\operatorname{rank}(A)+\Pr(B\mid C)",r"\text{可行}",
    r"\mathcal{A}\setminus\mathcal{B}\subsetneq\mathcal{C}",
    r"a\,b\quad c\qquad d\ e",r"\mathbb{1}_{x>0}\Longleftrightarrow y",
]

class NativeSemanticTests(unittest.TestCase):
    def test_every_structure(self):
        for tex in CASES:
            for inline in (True,False):
                with self.subTest(tex=tex,inline=inline):
                    body=compile_latex(tex,allow_equivalent=True)
                    audit_ole(tex,pack_ole(body,inline=inline),inline)

    def test_real_slot_contract(self):
        # Canonical two-slot record, lower then upper, matched to independently
        # observed native specimens. Explicit legacy remains reproducible.
        body=compile_latex(r"x_i^2")
        self.assertEqual(body.hex(),"020083780003001d00000b01000200836900000100020088320000000a")
        historical=compile_latex(r"x_i^2",profile="legacy")
        with self.assertRaises(ValueError): audit_body(r"x_i^2",historical)
        with self.assertRaises(ValueError): pack_ole(historical)

    def test_mutated_records_rejected(self):
        a=r"x_{i_j}^2";b=compile_latex(a)
        mutations=[
            (a,b.replace(bytes((3,0,27,0,0,12)),bytes((3,0,27,0,0,11)),1)),
            (a,b.replace(bytes((0,11)),bytes((0,10)),1)),
            (r"x_i^2",compile_latex(r"x_2^i")),
            (r"x_i^{\mathrm{total}}",compile_latex(r"x_i^{\mathrm{t}}")),
            (r"\sum_{i=1}^{n}x",compile_latex(r"\sum_{n}^{i=1}x")),
            (r"\sum_{i=1}^{n}x",compile_latex(r"\sum_{i=1}^{n}x",profile="legacy")),
            (r"\mathcal{A}",compile_latex(r"\mathcal{A}").replace(bytes([65]),bytes([66]))),
        ]
        tex=CASES[16];body=compile_latex(tex)
        anchor=bytes.fromhex("02009700ef")
        self.assertEqual(body.count(anchor),3)
        mutations.extend([(tex,body.replace(anchor,b"",1)),
                          (tex,body.replace(bytes((4,0,4,1)),bytes((4,0,2,1)),1)),
                          (tex,compile_latex(r"\begin{aligned}a=&b+c\\longname&=d\\&+e\end{aligned}"))])
        for tex,broken in mutations:
            with self.subTest(tex=tex),self.assertRaises(ValueError): audit_body(tex,broken)
