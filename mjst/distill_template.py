"""Read-only OOXML inventory of the retained official MJST template."""
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as E
import hashlib
import json

ROOT=Path(__file__).resolve().parent
N={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
def local(s): return s.split('}')[-1]
def attrs(e): return {local(k):v for k,v in e.attrib.items()}
def props(e):
    if e is None:return {}
    return {local(c.tag):attrs(c) if not list(c) else props(c) for c in e}
def text(e):return ''.join(t.text or '' for t in e.findall('.//w:t',N))
def classify(name):
    if name in ['word/document.xml','word/_rels/document.xml.rels','[Content_Types].xml','docProps/core.xml','docProps/app.xml','word/settings.xml']:return 'editable-conditionally'
    if name.startswith('word/header') or name.startswith('word/footer'):return 'editable-content-only'
    return 'preserve-only'
with ZipFile(ROOT/'MJST_Submission_Template_2026.docx') as z:
    parts=[{'path':name,'bytes':len(z.read(name)),'sha256':hashlib.sha256(z.read(name)).hexdigest(),'class':classify(name)} for name in z.namelist()]
    (ROOT/'template-package-inventory.json').write_text(json.dumps(parts,indent=2),encoding='utf-8')
    doc=E.fromstring(z.read('word/document.xml'))
    body=doc.find('w:body',N)
    paragraphs=[]
    for i,p in enumerate(body.findall('w:p',N),1):
        paragraphs.append({'locator':f'word/document.xml:/w:document/w:body/w:p[{i}]','index':i,'text':text(p),'pPr':props(p.find('w:pPr',N)), 'runs':[{'text':text(r),'rPr':props(r.find('w:rPr',N))} for r in p.findall('w:r',N)]})
    tables=[]
    for i,t in enumerate(body.findall('w:tbl',N),1):
        tables.append({'locator':f'word/document.xml:/w:document/w:body/w:tbl[{i}]','properties':props(t.find('w:tblPr',N)),'grid':props(t.find('w:tblGrid',N)),'xml':E.tostring(t,encoding='unicode')})
    furniture={name:z.read(name).decode() for name in z.namelist() if name.startswith(('word/header','word/footer')) or name.endswith('.rels')}
    features={name:len(doc.findall('.//w:'+name,N)) for name in ['sdt','hyperlink','drawing','pict','fldSimple','instrText','bookmarkStart','commentRangeStart','footnoteReference']}
    evidence={'paragraphs':paragraphs,'tables':tables,'section':E.tostring(body.find('w:sectPr',N),encoding='unicode'),'furniture':furniture,'features':features}
    (ROOT/'template-structure-evidence.json').write_text(json.dumps(evidence,indent=2),encoding='utf-8')
    for p in paragraphs:
        if p['text']:print(p['index'],p['text'][:100])
    print('FEATURES',features)
    print('TABLES',[(t['locator'],t['properties'],t['grid']) for t in tables])
    print('PARTS',len(parts))
