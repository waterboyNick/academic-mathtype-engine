"""Independent record-to-semantic-tree audit for the canonical writer.

The CFB reader is olefile, not the engine's CFB writer. This decoder never
calls compile_latex, serialize, or the writer's template-slot validator.
It compares decoded slot contents, not merely record counts or body hashes.
The source tree comes from the supported TeX grammar; this is not a
general-purpose MathType or TeX parser.
"""
from io import BytesIO
import struct

import olefile

from academic_mathtype.formula import _ExtendedReader, display_tex
from academic_mathtype.prefix import parse_prefix

# Native font positions and MTCode values independently cross-checked against
# MathType 7 specimens / MTCode tables; no dependency on records.py.
SCRIPT = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", (
    0xF100,0x212C,0xF102,0xF103,0x2130,0x2131,0xF106,0x210B,0x2110,
    0xF109,0xF10A,0x2112,0x2133,0xF10D,0xF10E,0xF10F,0xF110,0x211B,
    0xF112,0xF113,0xF114,0xF115,0xF116,0xF117,0xF118,0xF119)))
SPACE = {" ":0xEF04, "quad":0xEF05, "qquad":0xEF06, ",":0xEF07}
EXTRA = {"ldots":("…",6), "ell":("ℓ",11), "mid":("∣",12),
         "varnothing":("∅",6), "setminus":("∖",-1), "Leftrightarrow":("⇔",6),
         "Longleftrightarrow":("⇔",6), "subsetneq":("⊊",-2), "asterisk":("*",2)}
OPERATORS = {15:"∫",16:"∑",17:"∏",19:"∪",20:"∩"}
OPERATORS_SRC = {"int":15,"sum":16,"prod":17,"bigcup":19,"bigcap":20}
FENCES = {"round":1,"brace":2,"square":3,"absolute":4,"norm":5}
ACCENT = {"dot":2,"ddot":3,"hat":9,"widehat":9,"bar":17,"underline":29,
          "overline":17,"vec":31,"overrightarrow":31}
STYLE = {"mathbf":7,"mathit":3,"mathrm":2}
SYMBOLS = set("−±×÷≤≥≠≈∈∉∂∇∞→←↔∑∏∫∪∩⊂⊆⋅·‖∀∃′+=<>")
GREEK = set("ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩαβγδεζηθικλμνξοπρστυφχψωϕϑϖς")
# Adobe Symbol glyph positions are distinct from Unicode code points.
# Validate both so a matching MTCode cannot mask a wrong font position.
SYMBOL_POS = dict(zip("−±×÷≤≥≠≈∈∉∂∇∞→←↔∑∏∫∪∩⊂⊆⋅∀∃′…∅⇔",
    (45,177,180,184,163,179,185,187,206,207,182,209,165,174,172,171,229,213,242,200,199,204,205,215,34,36,162,188,198,219)))
SYMBOL_POS.update({c:ord(c) for c in "+=<>"})
GREEK_POS = dict(zip("ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ","ABGDEZHQIKLMNXOPRSTUFCYW"))
GREEK_POS.update({c.lower():b.lower() for c,b in tuple(GREEK_POS.items())})
GREEK_POS.update({"ϕ":"j","ϑ":"J","ϖ":"v","ς":"V"})
MARK = ("anchor",)

def fail(condition, message):
    if not condition:
        raise ValueError(message)

def char(c, face, accents=()):
    return ("char",c,face,tuple(accents))

def expected_letter(c, style, comma):
    if c=="-": c="−"
    if c in GREEK: face=5 if c.isupper() else 4
    elif c=="∥": face=11
    elif c in SYMBOLS: face=6
    elif c==",": face=comma
    elif c in "()[]{}.:;%": face=2
    elif c.isdigit(): face=7 if style==7 else 8
    elif not c.isalpha(): face=3
    else: face=style
    return char(c,face)

def expected(n, style=3, comma=2, alignment="auto"):
    if n is None: return None
    op,val,ch=n.operator,n.value,n.children
    def ex(v): return expected(v,style,comma,alignment)
    if op=="list":
        result=[]
        for x in ch: result.extend(ex(x))
        # Native prime embellishment and standalone prime are normalized below.
        return normalize(tuple(result))
    if op=="letter": return (expected_letter(val,style,comma),)
    if op=="scriptglyph": return (char(val,-1),)
    if op=="letterbold": return (char(val,7),)
    if op=="extra":
        c,f=EXTRA[val]; return (char(c,f),)
    if op=="space": return (("space",SPACE[val]),)
    if op=="function": return tuple(("funcstart",c) if i==0 else char(c,2) for i,c in enumerate(val))
    if op=="cjktext": return tuple(char(c,12) for c in val)
    if op=="style": return expected(ch[0],STYLE[val],comma,alignment)
    if op=="scripts":
        base,low,up=ch
        sel=29 if low is not None and up is not None else 28 if up is not None else 27
        return ex(base)+(("scripts",sel,ex(low),ex(up)),)
    if op=="operator":
        low,up,operand=ch
        return (("big",OPERATORS_SRC[val],ex(operand),ex(low),ex(up)),)
    if op=="limit":
        return (("limit",val,ex(ch[0])),)
    if op=="fraction": return (("fraction",ex(ch[0]),ex(ch[1])),)
    if op=="sqrt": return (("root",ex(ch[0])),)
    if op=="fence":
        left,inner,right=ch
        return (("fence",FENCES[val],left,ex(inner),right),)
    if op=="matrix":
        if val=="aligned":
            cells=tuple((ex(left),ex(right)) for left,right in ch)
            if alignment=="relational":
                return (("aligned",cells),)
            # Independent grouping oracle: operate on decoded semantic cells,
            # not on the writer's AST layout helpers.
            batches=[]
            for cell in cells:
                continuation=all(x[0]=="space" for x in cell[0])
                if not continuation or not batches:
                    batches.append([cell])
                else:
                    batches[-1].append(cell)
            centered=[]
            for batch in batches:
                if len(batch)>1 or all(x[0]=="space" for x in batch[0][0]):
                    item=(("aligned",tuple(batch)),)
                    if len(batches)==1:
                        return item
                    centered.append(item)
                else:
                    left,right=batch[0]
                    centered.append(normalize(left+right))
            return (("center",tuple(centered)),)
        if val in ("binom","gathered"): return (("center",tuple(ex(row[0]) for row in ch)),)
        return (("matrix",len(ch),len(ch[0]),tuple(expected(cell,style,3 if val=="cases" else comma,alignment) or () for row in ch for cell in row)),)
    if op=="accent":
        inner=ex(ch[0]); a=ACCENT[val]
        if len(inner)==1 and inner[0][0]=="char" and inner[0][1].isascii() and inner[0][1].isalpha() and val not in ("vec","overrightarrow","overline"):
            _,c,f,acc=inner[0]
            return (char(c,f,acc+(a,)),)
        return (("accent",a,inner),)
    raise ValueError(f"Unrecognized source node: {op}")

def normalize(items):
    # A prime stored as an embellishment is equivalent to the adjacent
    # standalone prime. Normalize the latter when it follows a Latin letter.
    out=[]
    for x in items:
        if x==char("′",6) and out and out[-1][0]=="char" and out[-1][1].isascii() and out[-1][1].isalpha():
            _,c,f,a=out[-1]; out[-1]=char(c,f,a+(5,))
        else: out.append(x)
    return tuple(out)

class Decoder:
    def __init__(self,data):
        self.data=data
        self.pos=0
    def take(self,n):
        fail(self.pos+n<=len(self.data),"Truncated record")
        value=self.data[self.pos:self.pos+n];self.pos+=n
        return value
    def byte(self): return self.take(1)[0]
    def records(self, terminated=True):
        out=[]
        while self.pos<len(self.data):
            typ=self.byte()
            if typ==0:
                fail(terminated,"Unexpected END at root")
                return tuple(out)
            if typ==1:
                opt=self.byte();fail(opt in (0,1),"Bad LINE")
                out.append(("line",None if opt==1 else self.records()))
            elif typ==2:
                opt,face=self.byte(),self.byte()-128
                fail(not opt&~7,"Unsupported CHAR flag")
                code=int.from_bytes(self.take(2),"little")
                glyph=self.byte() if opt&4 else None
                accents=()
                if opt&1:
                    acc=self.records();fail(all(x[0]=="emb" for x in acc),"Invalid embellishment list")
                    accents=tuple(x[1] for x in acc)
                fail(code!=0xFFFD,"Replacement character")
                if face==23:
                    fail(code==0xEF00 and glyph is None and not accents,"Bad alignment marker")
                    node=MARK
                elif face==24:
                    fail(code in SPACE.values() and glyph is None and not accents,"Unknown explicit space")
                    node=("space",code)
                elif face==-1 and code!=0x2216:
                    fail(glyph is not None and SCRIPT.get(chr(glyph))==code,"Script glyph mapping mismatch")
                    node=char(chr(glyph),face,accents)
                elif face==-1:
                    fail(glyph==0x82,"Set minus font position mismatch")
                    node=char(chr(code),face,accents)
                elif face==-2:
                    fail(code==0x228A and glyph==0xD6,"Euclid Math Two mapping mismatch")
                    node=char(chr(code),face,accents)
                else:
                    fail(not 0xE000<=code<=0xF8FF,"Unexpected private code")
                    c=chr(code)
                    if face in (4,5):
                        fail(c in GREEK_POS and glyph==ord(GREEK_POS[c]),"Wrong Greek font position")
                    elif face==6:
                        fail(glyph==SYMBOL_POS.get(c),"Wrong Symbol font position")
                    elif face==11 and c in ("ℓ","∩","∪"):
                        fail(glyph=={"ℓ":0x6C,"∩":0x49,"∪":0x55}[c],"Wrong MT Extra glyph position")
                    node=char(c,face,accents)
                if opt&2:
                    fail(face==2 and node[0]=="char" and not accents,"Invalid function-start marker")
                    node=("funcstart",node[1])
                out.append(node)
            elif typ==3:
                opt,selector,variation,flags=self.take(4)
                fail(opt==flags==0,"Unsupported template flag")
                out.append(("template",selector,variation,self.records()))
            elif typ==4:
                opt,h,v=self.take(3);fail(opt==0,"Unsupported PILE flag")
                out.append(("pile",h,v,self.records()))
            elif typ==5:
                opt,v,h,align,r,c=self.take(6)
                fail(opt==0 and v==1 and h==1 and align==1 and r*c>0,"Bad MATRIX alignment")
                fail(not any(self.take((r+4)//4+(c+4)//4)),"Unexpected matrix partition")
                out.append(("matrix",r,c,self.records()))
            elif typ==6:
                fail(self.byte()==0,"Unsupported embellishment flag")
                out.append(("emb",self.byte()))
            elif typ==8:
                font,style=self.take(2);fail(font in (6,7) and style==0,"Bad font style")
                out.append(("font",font))
            elif 10<=typ<=14: out.append(("size",typ))
            else: raise ValueError(f"Unknown record {typ} at {self.pos-1}")
        fail(not terminated,"Missing END")
        return tuple(out)

def decode_sequence(raw,size=10):
    out=[];i=0
    def decode_line(item,level=size):
        fail(item[0]=="line","Expected LINE slot")
        return None if item[1] is None else decode_sequence(item[1],level)
    while i<len(raw):
        item=raw[i];i+=1;typ=item[0]
        if typ in ("char","anchor","space","funcstart"):
            out.append(item);continue
        if typ=="pile":
            _,h,v,rows=item
            fail(v==1 and len(rows)>0,"Bad PILE alignment")
            decoded=[decode_line(row) for row in rows]
            fail(all(row is not None for row in decoded),"Null PILE row")
            if h==4:
                cells=[]
                for row in decoded:
                    fail(row.count(MARK)==1,"Each aligned row must have exactly one explicit anchor")
                    j=row.index(MARK);cells.append((row[:j],row[j+1:]))
                out.append(("aligned",tuple(cells)))
            elif h==2:
                fail(all(MARK not in x for x in decoded),"Unexpected direct marker in centered PILE")
                out.append(("center",tuple(decoded)))
            else:raise ValueError("Unexpected PILE alignment")
            continue
        if typ=="matrix":
            _,r,c,ls=item;fail(len(ls)==r*c,"Wrong MATRIX cell count")
            out.append(("matrix",r,c,tuple(decode_line(l) or () for l in ls)));continue
        fail(typ=="template",f"Unexpected record in expression: {typ}")
        _,sel,var,slots=item
        sub=11 if size==10 else 12
        sym=13 if size==10 else 14
        def restore():
            nonlocal i
            fail(i<len(raw) and raw[i]==("size",size),"Missing restoration to parent size")
            i+=1
        if sel in (27,28,29):
            fail(var==0 and len(slots)==3 and slots[0]==("size",sub),"Wrong script slot count / nested size")
            low,up=(decode_line(s,sub) for s in slots[1:])
            fail((low is not None,up is not None)=={27:(True,False),28:(False,True),29:(True,True)}[sel],"Wrong lower/upper slot")
            out.append(("scripts",sel,low,up));restore()
        elif sel in OPERATORS:
            fail(len(slots)==6 and slots[1]==("size",sub) and slots[4]==("size",sym),"Wrong big-operator slots or size")
            operand=decode_line(slots[0])
            low,up=decode_line(slots[2],sub),decode_line(slots[3],sub)
            fail(slots[5]==char(OPERATORS[sel],11 if sel in (19,20) else 6),"Wrong big-operator symbol or non-native slot")
            expected_var=(1 if sel==15 else 64) | (0x20 if up is not None else 0) | (0x10 if low is not None else 0)
            fail(var==expected_var and operand is not None,"Wrong big-operator variation or missing operand")
            out.append(("big",sel,operand,low,up));restore()
        elif sel==23:
            fail(var==0x10 and len(slots)==4 and slots[1]==("size",sub) and slots[3]==("line",None),"Wrong tmLIM slots")
            letters=decode_line(slots[0]);lower=decode_line(slots[2],sub)
            fail(lower is not None and letters and letters[0][0]=="funcstart" and all(x[0]=="char" and x[2]==2 for x in letters[1:]),"Invalid limit name")
            out.append(("limit","".join(x[1] for x in letters),lower));restore()
        elif sel==11:
            fail(var==0 and len(slots)==2,"Wrong fraction slots")
            out.append(("fraction",*map(decode_line,slots)))
        elif sel==10:
            fail(var==0 and len(slots)==3 and slots[1]==("size",sub) and slots[2]==("line",None),"Wrong radical slots")
            out.append(("root",decode_line(slots[0])));restore()
        elif 1<=sel<=5:
            fail(1<=var<=3 and len(slots)==1+var.bit_count(),"Wrong fence slots")
            marks=list(slots[1:]);fail(all(m[0]=="char" and m[2]==22 for m in marks),"Wrong fence mark")
            left=marks.pop(0)[1] if var&1 else ""
            right=marks.pop(0)[1] if var&2 else ""
            out.append(("fence",sel,left,decode_line(slots[0]),right))
        elif sel in (13,31,33):
            a={13:17,31:31,33:9}[sel]
            fail(len(slots)==(1 if sel==13 else 2),"Wrong accent slots")
            out.append(("accent",a,decode_line(slots[0])))
        else:raise ValueError(f"Unknown template {sel}")
    return normalize(tuple(out))

def audit_body(source,body,*,alignment="auto"):
    reader=_ExtendedReader(display_tex(source))
    tree=reader.sequence(set(),0)
    exp=expected(tree,alignment=alignment)
    parser=Decoder(body);raw=parser.records(terminated=False)
    fonts=[]
    while raw and raw[0][0]=="font":fonts.append(raw[0][1]);raw=raw[1:]
    fail(fonts in ([],[6],[6,7]),"Unexpected custom style definitions")
    actual=decode_sequence(raw)
    if actual!=exp:
        raise ValueError(f"Semantic tree mismatch\nEXPECTED {exp!r}\nACTUAL {actual!r}")
    return actual

def audit_ole(source,blob,inline,*,alignment="auto"):
    with olefile.OleFileIO(BytesIO(blob),raise_defects=olefile.DEFECT_INCORRECT) as obj:
        fail(obj.root.clsid.lower()=="0002ce03-0000-0000-c000-000000000046","Wrong native OLE CLSID")
        fail(not obj.parsing_issues,"Compound file parsing issues")
        stream=obj.openstream("Equation Native").read()
    header_size,version,clip,length=struct.unpack_from("<HIHI",stream)
    fail(header_size==28 and version==0x20000 and clip>=0xC000 and length==len(stream)-28,"Wrong Equation Native header")
    mtef=stream[header_size:]
    root=parse_prefix(mtef)
    fail(mtef[10]==int(inline) and mtef[root:root+3]==bytes((10,1,0)) and mtef.endswith(bytes(2)),"Wrong equation mode/root")
    for font in (b"Times New Roman",b"Symbol",b"MT Extra",b"Courier New","宋体".encode("gbk")):
        fail(font+b"\0" in mtef[:root],"Missing OE font definition")
    body=mtef[root+3:-2]
    if body.startswith(bytes((8,6,0))):
        fail(b"Euclid Math One\0" in mtef[:root],"Missing script font")
    if body.startswith(bytes((8,6,0,8,7,0))):
        fail(b"Euclid Math Two\0" in mtef[:root],"Missing set-symbol font")
    return audit_body(source,body,alignment=alignment)
