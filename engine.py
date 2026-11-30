"""Experimental MathType 7 DOCX writer. Strict, deliberately limited LaTeX dialect.
Derived from V3–V9 native test payloads; no MathType installation needed at generation.
Source reference: https://github.com/loveTimish/latextomathtype (MTEF record conventions).
The embedded OLE shell preserves metadata of a native MathType sample supplied by the user.
"""
from pathlib import Path
from dataclasses import dataclass
from io import BytesIO
from copy import deepcopy
import math, struct, re, json, tempfile, subprocess, shutil, hashlib
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree as E
from PIL import Image, ImageChops
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ASSETS=Path(__file__).parent/'assets'
END=0xfffffffe; FREE=0xffffffff
class UnsupportedFormula(ValueError): pass
@dataclass(frozen=True)
class Node:
    kind: str
    args: tuple = ()
def N(k,*a): return Node(k,a)
def seq(a): return N('seq',*a)
# These mappings are deliberately explicit. Never accept an arbitrary unknown symbol.
GREEK=dict(zip('αβγδεζηθικλμνξοπρστυφχψω','abgdezhqiklmnxoprstufcyw'))
GREEK.update(dict(zip('ΓΔΘΛΞΠΣΥΦΨΩ','GDQLXPSUFCW')))
GREEK.update({'ϑ':'J','ϕ':'j','ς':'V','ϖ':'v'})
GREEK_COMMANDS=dict(zip('alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi pi rho sigma tau upsilon phi chi psi omega Gamma Delta Theta Lambda Xi Pi Sigma Upsilon Phi Psi Omega vartheta varphi varsigma varpi'.split(),'α β γ δ ε ζ η θ ι κ λ μ ν ξ π ρ σ τ υ φ χ ψ ω Γ Δ Θ Λ Ξ Π Σ Υ Φ Ψ Ω ϑ ϕ ς ϖ'.split()))
SYMBOLS={'+':0x2b,'=':0x3d,'−':0x2d,'<':0x3c,'>':0x3e,'±':0xb1,'×':0xb4,'÷':0xb8,'≤':0xa3,'≥':0xb3,'≠':0xb9,'≈':0xbb,'∈':0xce,'∉':0xcf,'∂':0xb6,'∇':0xd1,'∞':0xa5,'→':0xae,'←':0xac,'↔':0xab,'∑':0xe5,'∏':0xd5,'∫':0xf2,'∪':0xc8,'∩':0xc7,'⊂':0xcc,'⊆':0xcd,'·':0xd7,'∥':0xbd,'∀':0x22,'∃':0x24}
COMMANDS={**GREEK_COMMANDS,**dict(zip('pm times div le leq ge geq ne neq approx in notin partial nabla infty to rightarrow leftarrow leftrightarrow cup cap subset subseteq cdot parallel forall exists'.split(),'± × ÷ ≤ ≤ ≥ ≥ ≠ ≠ ≈ ∈ ∉ ∂ ∇ ∞ → → ← ↔ ∪ ∩ ⊂ ⊆ · ∥ ∀ ∃'.split()))}
FUNCTIONS=set('sin cos tan cot sec csc ln log exp max min arg det dim mod gcd'.split())
# Validated families; some individual symbols/novel combinations remain candidates.
ACCENTS={'hat':9,'bar':17,'dot':2,'ddot':3}
DELIMS={'(':('(',1),')':(')',1),'[':('[',3),']':(']',3),'\\{':('{',2),'\\}':('}',2),'|':('|',4),'\\|':('‖',5),'\\lVert':('‖',5),'\\rVert':('‖',5),'.':('',None)}
TOKEN=re.compile(r'\\[A-Za-z]+|\\[^\n]|[^\s]')
class Parser:
    def __init__(self,s):
        if not isinstance(s,str) or not s.strip(): raise UnsupportedFormula('Empty formula')
        self.ts=TOKEN.findall(s);self.i=0
        if len(self.ts)>700:raise UnsupportedFormula('Formula too long for V10 prototype')
    def peek(self):return self.ts[self.i] if self.i<len(self.ts) else None
    def pop(self):
        t=self.peek()
        if t is None:raise UnsupportedFormula('Unexpected end of formula')
        self.i+=1;return t
    def expect(self,t):
        x=self.pop()
        if x!=t:raise UnsupportedFormula(f'Expected {t}, got {x}')
    def group(self):
        if self.peek()=='{':
            self.pop(); x=self.expr({'}'});self.expect('}');return x
        return self.atom()
    def req_group(self):
        self.expect('{');x=self.expr({'}'});self.expect('}');return x
    def envname(self):
        self.expect('{');v=[]
        while self.peek()!='}':v.append(self.pop())
        self.expect('}');return ''.join(v)
    def scripts(self):
        low=up=None
        while self.peek() in ('_','^'):
            t=self.pop();a=self.group()
            if t=='_':
                if low is not None:raise UnsupportedFormula('Duplicate subscript')
                low=a
            else:
                if up is not None:raise UnsupportedFormula('Duplicate superscript')
                up=a
        return low,up
    def atom(self):
        t=self.pop()
        if t=='{':
            x=self.expr({'}'});self.expect('}');return x
        if t in ('\\frac','\\dfrac','\\tfrac'):return N('frac',self.req_group(),self.req_group())
        if t=='\\sqrt':
            if self.peek()=='[':raise UnsupportedFormula('Indexed root not yet validated')
            return N('root',self.req_group())
        if t in ('\\mathbf','\\mathrm','\\mathit'):return N('style',{'\\mathbf':7,'\\mathrm':2,'\\mathit':3}[t],self.req_group())
        if t[1:] in ACCENTS or t in ('\\widehat','\\overline','\\vec','\\overrightarrow'):
            return N('accent',t[1:],self.req_group())
        if t=='\\left':
            l=self.pop();body=self.expr({'\\right'});self.expect('\\right');r=self.pop()
            if l not in DELIMS or r not in DELIMS:raise UnsupportedFormula('Unknown delimiter')
            lc,lt=DELIMS[l];rc,rt=DELIMS[r]
            if lt is not None and rt is not None and lt!=rt:raise UnsupportedFormula('Mixed delimiters not supported')
            if lt is None and rt is None:raise UnsupportedFormula('Empty fences')
            return N('fence',lt or rt,lc,rc,body)
        if t=='\\begin':
            env=self.envname(); allowed={'matrix':None,'bmatrix':(3,'[',']'),'pmatrix':(1,'(',')'),'cases':(2,'{',''),'vmatrix':(4,'|','|'),'Vmatrix':(5,'‖','‖')}
            if env not in allowed:raise UnsupportedFormula(f'Unsupported environment {env}')
            rows=[];row=[]
            while True:
                row.append(self.expr({'&','\\\\','\\end'}));end=self.pop()
                if end=='&':continue
                rows.append(tuple(row));row=[]
                if end=='\\\\':continue
                if self.envname()!=env:raise UnsupportedFormula('Mismatched environment')
                break
            if not rows or not all(len(x)==len(rows[0]) for x in rows):raise UnsupportedFormula('Nonrectangular array')
            if len(rows)>12 or len(rows[0])>12:raise UnsupportedFormula('Matrix exceeds V10 size limit')
            m=N('case_matrix' if env=='cases' else 'matrix',tuple(rows));f=allowed[env];return N('fence',*f,m) if f else m
        if t.startswith('\\'):
            c=t[1:]
            if c in COMMANDS:return N('char',COMMANDS[c])
            if c in FUNCTIONS:return N('function',c)
            if c in (',',';','!',' ','quad','qquad','enspace'):return seq([])
            if t in ('\\{','\\}','\\|'):return N('char',{'\\{':'{','\\}':'}','\\|':'∥'}[t])
            raise UnsupportedFormula(f'Unsupported command {t}')
        if t in ('}',']','&','_','^','$'):
            # Literal right brackets are allowed in simple flat expressions.
            if t!=']':raise UnsupportedFormula(f'Unexpected token {t}')
        if t.isascii() and (t.isalnum() or t in '+-=()[]|.,:;<>/!') or t in SYMBOLS or t in GREEK:return N('char',t)
        raise UnsupportedFormula(f'Unsupported character {t}')
    def expr(self,stop):
        nodes=[]
        while self.peek() is not None and self.peek() not in stop:
            if self.peek() in ('\\sum','\\prod','\\int','\\lim') or self.peek() in ('\\min','\\max') and self.i+1<len(self.ts) and self.ts[self.i+1]=='_':
                op=self.pop()[1:];l,u=self.scripts()
                if op in ('lim','min','max'):
                    if l is None or u is not None:raise UnsupportedFormula('Only lower-limit lim/min/max supported')
                    nodes.append(N('limit',op,l));continue
                # The operator main slot holds the next top-level term; explicit braces retain sums/differences.
                body=self.expr(stop|{'+','-','=','<','>','\\le','\\leq','\\ge','\\geq',',',';','\\ne','\\neq','\\approx'})
                if not body.args:raise UnsupportedFormula(f'Empty body of {op}; group signed operands explicitly')
                nodes.append(N('big',op,l,u,body));continue
            a=self.atom();l,u=self.scripts()
            nodes.append(N('script',a,l,u) if l is not None or u is not None else a)
        return seq(nodes)
    def parse(self):
        r=self.expr(set())
        if self.peek() is not None:raise UnsupportedFormula('Unconsumed input')
        return r

def typed(c,face,bits=None,emb=None):
    opt=(4 if bits is not None else 0)|(1 if emb is not None else 0)
    return bytes([2,opt,128+face])+struct.pack('<H',ord(c))+(bytes([bits]) if bits is not None else b'')+(bytes([6,0,emb,0]) if emb is not None else b'')
def ch(c,face=None):
    if c=='-':c='−'
    if c in SYMBOLS:return typed(c,6,SYMBOLS[c])
    if c in GREEK:return typed(c,5 if c.isupper() else 4,ord(GREEK[c]))
    return typed(c,face if face is not None and c.isalpha() else 8 if c.isdigit() else 2 if c in '()[]{}.,:;' else 3)
FULL=b'\x0a';SUB=b'\x0b';SYM=b'\x0d';NULL=b'\x01\x01'
def line(b):return b'\x01\x00'+b+b'\0'
def tm(sel,var,b):return bytes([3,0,sel,var,0])+b+b'\0'
def single_char(n):
    while n.kind=='seq' and len(n.args)==1:n=n.args[0]
    return n.args[0] if n.kind=='char' and n.args[0].isascii() and n.args[0].isalpha() else None

def encode(n,face=None,comma_face=2):
    k,a=n.kind,n.args; e=lambda x:encode(x,face,comma_face)
    if k=='seq':return b''.join(e(x) for x in a)
    if k=='char':return typed(',',comma_face) if a[0]==',' else ch(a[0],face)
    if k=='function':return b''.join(typed(c,2) for c in a[0])
    if k=='style':return encode(a[1],a[0],comma_face)
    if k=='script':
        b,l,u=a
        if l is not None and u is not None:return e(b)+tm(29,0,SUB+NULL+line(e(l))+line(e(u)))+FULL
        if l is not None:return e(b)+tm(27,0,SUB+line(e(l))+NULL)+FULL
        return e(b)+tm(28,0,SUB+NULL+line(e(u)))+FULL
    if k=='frac':return tm(11,0,line(e(a[0]))+line(e(a[1])))
    if k=='root':return tm(10,0,line(e(a[0]))+SUB+NULL)+FULL
    if k=='fence':
        sel,l,r,b=a;return tm(sel,(1 if l else 0)|(2 if r else 0),line(e(b))+(typed(l,22) if l else b'')+(typed(r,22) if r else b''))
    if k in ('matrix','case_matrix'):
        if k=='case_matrix':e=lambda x:encode(x,face,3) # matches verified V4 J comma record
        rows=a[0];r=len(rows);c=len(rows[0]);return bytes([5,0,1,1,1,r,c])+bytes((r+4)//4)+bytes((c+4)//4)+b''.join(line(e(cell)) if e(cell) else NULL for row in rows for cell in row)+b'\0'
    if k=='accent':
        name,b=a;letter=single_char(b)
        if name in ACCENTS and letter:return typed(letter,face or 3,emb=ACCENTS[name])
        if name in ('hat','widehat'):return tm(33,0,line(e(b))+typed('\u0302',22)) # V9 I
        if name in ('bar','overline'):return tm(13,0,line(e(b)))
        if name in ('vec','overrightarrow'):return tm(31,2,line(e(b))+typed('\u20d7',22))
        raise UnsupportedFormula(f'{name} only supports a single Latin letter in V10')
    if k=='limit':return tm(22,0x50,NULL+SUB+line(e(a[1]))+NULL+SYM+line(b''.join(typed(c,2) for c in a[0])))+FULL
    if k=='big':
        op,l,u,b=a;sel,sym,base={'sum':(16,'∑',0x40),'prod':(17,'∏',0x40),'int':(15,'∫',0x01)}[op]
        var=base|(0x10 if l is not None or u is not None else 0)|(0x20 if u is not None else 0)
        # V5 C/H and V6 B/I: always serialize both slots; upper-only uses both bits with a NULL lower.
        return tm(sel,var,line(e(b))+SUB+(line(e(l)) if l is not None else NULL)+(line(e(u)) if u is not None else NULL)+SYM+line(ch(sym)))+FULL
    raise UnsupportedFormula(f'Unhandled node {k}')

def compile_latex(s):return encode(Parser(s).parse())

# CFB reader: native sample has one FAT sector, one MiniFAT sector and small streams.
def cfb(b):
    u=lambda off:struct.unpack_from('<I',b,off)[0];off=lambda s:(s+1)*512
    fat=list(struct.unpack_from('<128I',b,off(u(76))))
    def chain(s,tab):
        out=[]
        while s<0xfffffffa:
            if s in out or s>=len(tab):raise ValueError('Invalid CFB chain')
            out.append(s);s=tab[s]
        return out
    def read(ids):return b''.join(b[off(s):off(s)+512] for s in ids)
    dirs=chain(u(48),fat);d=read(dirs);entries={}
    for i in range(0,len(d),128):
        n=struct.unpack_from('<H',d,i+64)[0]
        if n:entries[d[i:i+n-2].decode('utf-16le')]=(i,*struct.unpack_from('<IQ',d,i+116))
    ms=chain(entries['Root Entry'][1],fat);mini=read(ms);mfs=chain(u(60),fat);mftab=list(struct.unpack('<%dI'%(len(mfs)*128),read(mfs)))
    streams={}
    for name,(i,s,size) in entries.items():
        if d[i+66]==2:
            if size>=4096:raise ValueError('Large regular streams not supported in prototype')
            streams[name]=b''.join(mini[x*64:(x+1)*64] for x in chain(s,mftab))[:size]
            if len(streams[name])!=size:raise ValueError('Truncated stream')
    native=streams['Equation Native']
    if struct.unpack_from('<I',native,8)[0]!=len(native)-28:raise ValueError('Bad MTEF length')
    return native,dirs,d,entries,ms,mini,mfs,mftab,fat,streams
SHELL=(ASSETS/'native_shell.bin').read_bytes()
ORIG=cfb(SHELL)
PREFIX=ORIG[0][28:ORIG[0].index(b'\x0a\x01\x00',28)+3]
assert len(PREFIX)==229

def pack_ole(body):
    native,ds,d,ent,ms,mini,mfs,mf,fat,streams=ORIG
    mf=mf.copy();fat=fat.copy();ms=ms.copy();d=bytearray(d);mini=bytearray(mini)
    mtef=PREFIX+body+b'\0\0';h=bytearray(native[:28]);struct.pack_into('<I',h,8,len(mtef));p=bytes(h)+mtef
    if len(p)>=4096:raise UnsupportedFormula('MTEF payload exceeds 4095-byte native mini-stream limit')
    need=math.ceil(len(p)/64);start=ent['Equation Native'][1];assert start==4
    required=(start+need)*64;out=bytearray(SHELL)
    # Preserve the shell layout for short formulas; allocate extra mini-stream sectors only if needed.
    while len(ms)*512<required:
        idx=len(out)//512-1
        if idx>=128:raise UnsupportedFormula('CFB FAT capacity exceeded')
        fat[ms[-1]]=idx;fat[idx]=END;ms.append(idx);out.extend(bytes(512));mini.extend(bytes(512))
    mini[start*64:]=bytes(len(mini)-start*64);mini[start*64:start*64+len(p)]=p
    for j in range(start,len(mf)):mf[j]=FREE
    for j in range(start,start+need):mf[j]=j+1 if j+1<start+need else END
    struct.pack_into('<Q',d,ent['Equation Native'][0]+120,len(p))
    # V4 shell's 640-byte root size retained if sufficient (as in V5-V9), otherwise expand.
    struct.pack_into('<Q',d,ent['Root Entry'][0]+120,max(ent['Root Entry'][2],required))
    def write(ids,data):
        for j,s in enumerate(ids):out[(s+1)*512:(s+2)*512]=data[j*512:(j+1)*512]
    write(ds,d);write(ms,mini);write(mfs,struct.pack('<%dI'%len(mf),*mf));write([struct.unpack_from('<I',SHELL,76)[0]],struct.pack('<128I',*fat))
    result=bytes(out);new=cfb(result)
    assert new[0]==p
    assert all(new[-1][key]==v for key,v in streams.items() if key!='Equation Native')
    return result

# Preview is generated separately from editable MTEF. The strict parser must pass first.
def preview(tex,inline=False):
    compile_latex(tex)
    if not shutil.which('latex') or not shutil.which('dvipng'):
        import matplotlib
        matplotlib.use('Agg');matplotlib.rcParams['mathtext.fontset']='stix'
        from matplotlib.mathtext import math_to_image
        from matplotlib.font_manager import FontProperties
        b=BytesIO();math_to_image('$'+tex+'$',b,prop=FontProperties(size=13),dpi=360,format='png',color='black');b.seek(0);im=Image.open(b).convert('RGB')
    else:
        # Whitelisted parser rejects arbitrary TeX commands. No shell escape.
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);p.joinpath('eq.tex').write_text('\\documentclass[12pt]{article}\n\\usepackage{amsmath,amssymb}\n\\pagestyle{empty}\n\\begin{document}\n$'+('\\textstyle ' if inline else '\\displaystyle ')+tex+'$\n\\end{document}\n',encoding='utf-8')
            for cmd in (['latex','-no-shell-escape','-interaction=nonstopmode','-halt-on-error','eq.tex'],['dvipng','-D','360','-T','tight','-bg','White','-o','eq.png','eq.dvi']):
                r=subprocess.run(cmd,cwd=td,capture_output=True,timeout=15)
                if r.returncode:raise UnsupportedFormula('Preview renderer rejected formula: '+tex)
            im=Image.open(p/'eq.png').convert('RGB')
    bb=ImageChops.difference(im,Image.new('RGB',im.size,'white')).getbbox()
    if bb:im=im.crop(bb)
    p=Image.new('RGB',(im.width+12,im.height+10),'white');p.paste(im,(6,5));b=BytesIO();p.save(b,format='PNG');return b.getvalue(),p.size

W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'; R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'; V='urn:schemas-microsoft-com:vml';O='urn:schemas-microsoft-com:office:office';P='http://schemas.openxmlformats.org/package/2006/relationships';CT='http://schemas.openxmlformats.org/package/2006/content-types';W14='http://schemas.microsoft.com/office/word/2010/wordml';M='http://schemas.openxmlformats.org/officeDocument/2006/math'
q=lambda n,t:f'{{{n}}}{t}'

def build_docx(cases,out,title='MathType 7 | V10 automatic LaTeX conversion',per_page=5):
    """cases list of {id, label, latex, inline?}; each compiled from source. Fail before writing if any unsupported."""
    built=[]
    for case in cases:
        b=compile_latex(case['latex']);ole=pack_ole(b);png,(w,h)=preview(case['latex'],case.get('inline',False));built.append((case,ole,png,w,h))
    doc=Document();sec=doc.sections[0];sec.page_width=Inches(8.27);sec.page_height=Inches(11.69);sec.top_margin=sec.bottom_margin=Inches(.7);sec.left_margin=sec.right_margin=Inches(.85)
    st=doc.styles['Normal'];st.font.name='Calibri';st.font.size=Pt(11);st.paragraph_format.space_after=Pt(5)
    for i,(case,ole,png,w,h) in enumerate(built):
        if i%per_page==0:
            if i:doc.add_page_break()
            hd=doc.add_heading(title if i==0 else f'V10 | Continued · {i+1}–{min(i+per_page,len(cases))}',level=1);hd.paragraph_format.space_after=Pt(10)
            doc.add_paragraph('Open each object in MathType, inspect the expression, edit and save. If a case fails, restart Word and MathType before the next case.')
        p=doc.add_paragraph();p.paragraph_format.keep_with_next=True;p.paragraph_format.space_before=Pt(8);p.add_run(case['id']+'  |  '+case['label']).bold=True
        p=doc.add_paragraph();p.paragraph_format.space_after=Pt(10)
        if case.get('inline'):p.add_run('In-line equation: ');p.add_run(f'MTPLACEHOLDER{i+1:04d}');p.add_run(' within normal body text.')
        else:p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.add_run(f'MTPLACEHOLDER{i+1:04d}')
    buf=BytesIO();doc.save(buf)
    with ZipFile(buf) as z:pkg={n:z.read(n) for n in z.namelist()}
    root=E.fromstring(pkg['word/document.xml']);rels=E.fromstring(pkg['word/_rels/document.xml.rels']);ct=E.fromstring(pkg['[Content_Types].xml']);template=E.fromstring((ASSETS/'object.xml').read_bytes())
    for ext,typ in [('png','image/png'),('bin','application/vnd.openxmlformats-officedocument.oleObject')]:
        if not any(x.get('Extension')==ext for x in ct):E.SubElement(ct,q(CT,'Default'),Extension=ext,ContentType=typ)
    for i,(case,ole,png,w,h) in enumerate(built,1):
        matches=root.xpath(f'//w:t[text()="MTPLACEHOLDER{i:04d}"]',namespaces={'w':W});assert len(matches)==1
        run=matches[0].getparent();run.remove(matches[0]);ob=deepcopy(template);run.append(ob)
        width,height=w/5,h/5;scale=min(1,410/width,(17 if case.get('inline') else 85)/height);width*=scale;height*=scale
        if case.get('inline'):
            pp=run.getparent().find(q(W,'pPr'));E.SubElement(pp,q(W,'textAlignment'),{q(W,'val'):'center'})
        ob.set(q(W,'dxaOrig'),str(round(width*20)));ob.set(q(W,'dyaOrig'),str(round(height*20)));ob.set(q(W14,'anchorId'),f'{1000+i:08X}')
        shape=ob.find(q(V,'shape'));sid=f'_x0000_i{1026+i}';shape.set('id',sid);shape.set('style',f'width:{width:.2f}pt;height:{height:.2f}pt')
        rimg=f'rIdMTImage{i}';role=f'rIdMTOle{i}';shape.find(q(V,'imagedata')).set(q(R,'id'),rimg);oo=ob.find(q(O,'OLEObject'));oo.set('ShapeID',sid);oo.set('ObjectID',f'_{1857490386+i}');oo.set(q(R,'id'),role)
        for rid,typ,target,blob in [(rimg,'image',f'media/mt{i}.png',png),(role,'oleObject',f'embeddings/oleObject{i}.bin',ole)]:
            E.SubElement(rels,q(P,'Relationship'),Id=rid,Type=R+'/'+typ,Target=target);pkg['word/'+target]=blob
    for name,el in [('word/document.xml',root),('word/_rels/document.xml.rels',rels),('[Content_Types].xml',ct)]:pkg[name]=E.tostring(el,xml_declaration=True,encoding='UTF-8',standalone=True)
    out=Path(out)
    with ZipFile(out,'w',ZIP_DEFLATED) as z:
        for n,b in pkg.items():z.writestr(n,b)
    validate_docx(out,len(cases));return out

def validate_docx(path,expected):
    with ZipFile(path) as z:
        assert z.testzip() is None
        r=E.fromstring(z.read('word/document.xml'));obs=r.xpath('//*[local-name()="OLEObject"]');assert len(obs)==expected and not r.xpath('//*[local-name()="oMath" or local-name()="oMathPara"]')
        assert len({o.get('ObjectID') for o in obs})==expected and all(o.get('ProgID')=='Equation.DSMT4' for o in obs)
        rels={x.get('Id'):x.get('Target') for x in E.fromstring(z.read('word/_rels/document.xml.rels'))}
        for o in obs:
            b=z.read('word/'+rels[o.get(q(R,'id'))]);cfb(b)
            im=o.getparent().find(q(V,'shape')).find(q(V,'imagedata'));Image.open(BytesIO(z.read('word/'+rels[im.get(q(R,'id'))]))).verify()
    return True

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('input_json',type=Path);p.add_argument('output_docx',type=Path);a=p.parse_args();build_docx(json.loads(a.input_json.read_text(encoding='utf-8')),a.output_docx)
