"""Create a template-derived blind DOCX and a separately typeset reading PDF."""
from pathlib import Path
import copy
import hashlib
import json
import re
import zipfile
from html import escape
from lxml import etree as E
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,KeepTogether,Image,PageBreak
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY,TA_CENTER,TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import black

BASE=Path(__file__).resolve().parent
OUT=BASE/'deliverables';OUT.mkdir(exist_ok=True)
ROOT=BASE.parent.parent
PDFDIR=ROOT/'output/pdf';PDFDIR.mkdir(exist_ok=True)
template=BASE.parent/'MJST_Submission_Template_2026.docx'
expected='3e0fde9a6923c2299d5f8cdbc4ed63a9fc05a6d231b3feccfae3d6c685816523'
assert hashlib.sha256(template.read_bytes()).hexdigest()==expected
blocks=json.loads((OUT/'manuscript_content.json').read_text(encoding='utf-8'))
N={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
W=N['w'];R=N['r'];REL='http://schemas.openxmlformats.org/package/2006/relationships'
def w(tag):return '{'+W+'}'+tag
def element(tag,**attrs):
    e=E.Element(w(tag))
    for k,v in attrs.items():e.set(w(k),str(v))
    return e
with zipfile.ZipFile(template) as z: parts={n:z.read(n) for n in z.namelist()}
root=E.fromstring(parts['word/document.xml']);body=root.find('w:body',N)
source=body.findall('w:p',N)
section=copy.deepcopy(body.find('w:sectPr',N))
template_table=copy.deepcopy(body.find('w:tbl',N))
relationships=E.fromstring(parts['word/_rels/document.xml.rels'])
for rel in list(relationships):
    if rel.get('Target','').startswith('mailto:'):relationships.remove(rel)
def plain(pattern,text,keep=False):
    p=copy.deepcopy(source[pattern-1]);pr=p.find('w:pPr',N)
    # Preserve the role's actual first visible run properties.
    original=next((r for r in p.findall('w:r',N) if ''.join(r.itertext()).strip()),None)
    rp=copy.deepcopy(original.find('w:rPr',N)) if original is not None and original.find('w:rPr',N) is not None else None
    for child in list(p):
        if child is not pr:p.remove(child)
    run=element('r')
    if rp is not None:run.append(rp)
    t=element('t');t.set('{http://www.w3.org/XML/1998/namespace}space','preserve');t.text=text;run.append(t);p.append(run)
    if keep:
        for old in pr.findall('w:keepNext',N):pr.remove(old)
        pr.append(element('keepNext',val='1'))
    return p
def prop(p,tag,**attrs):
    pr=p.find('w:pPr',N)
    if pr is None:pr=element('pPr');p.insert(0,pr)
    for old in pr.findall('w:'+tag,N):pr.remove(old)
    pr.append(element(tag,**attrs))
def blank():return plain(28,'')
def table_xml(b):
    t=copy.deepcopy(template_table)
    grid=t.find('w:tblGrid',N);grid.clear()
    widths=b['widths'] or [1/len(b['header'])]*len(b['header'])
    widths=[round(f*6192) for f in widths];widths[-1]+=6192-sum(widths)
    for n in widths:grid.append(element('gridCol',w=n))
    rows=t.findall('w:tr',N);headcell=copy.deepcopy(rows[0].find('w:tc',N));cell=copy.deepcopy(rows[2].find('w:tc',N))
    for old in rows:t.remove(old)
    allrows=[b['header']]+b['rows']
    for i,values in enumerate(allrows):
        row=element('tr');rp=element('trPr');rp.append(element('cantSplit',val=1))
        if i==0:rp.append(element('tblHeader',val=1))
        row.append(rp)
        for j,value in enumerate(values):
            c=copy.deepcopy(headcell if i==0 else cell);cp=c.find('w:tcPr',N)
            for border in cp.findall('w:tcBorders',N):cp.remove(border)
            if i==0:
                borders=element('tcBorders');borders.append(element('bottom',val='single',sz='6',color='000000'));cp.append(borders)
            for old in cp.findall('w:tcW',N):cp.remove(old)
            cp.append(element('tcW',w=widths[j],type='dxa'))
            for old in c.findall('w:p',N):c.remove(old)
            keep_with_next=i<len(allrows)-1 or bool(b['note'])
            p=plain(66,str(value),keep=keep_with_next)
            prop(p,'jc',val='left' if j==0 or i==0 else 'right')
            prop(p,'spacing',after='45',before='45',line='240',lineRule='auto')
            c.append(p);row.append(c)
        t.append(row)
    return t
def image_xml(path,index):
    rid='rIdFigure'+str(index);name='research_figure_'+str(index)+'.png'
    relationship=E.SubElement(relationships,'{'+REL+'}Relationship');relationship.set('Id',rid)
    relationship.set('Type',R+'/image');relationship.set('Target','media/'+name)
    parts['word/media/'+name]=Path(path).read_bytes()
    # Fixed 4.3 x 3 inch, matching the supplied vector's physical dimensions.
    xml=f'''<w:p xmlns:w="{W}" xmlns:r="{R}" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><w:pPr><w:keepNext/><w:jc w:val="center"/></w:pPr><w:r><w:drawing><wp:inline><wp:extent cx="3931920" cy="2743200"/><wp:docPr id="{100+index}" name="Research Figure {index}" descr="Precision recall curves from saved real-data scores"/><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic><pic:nvPicPr><pic:cNvPr id="0" name="{name}"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="3931920" cy="2743200"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>'''
    return E.fromstring(xml.encode())
for child in list(body):body.remove(child)
figure_count=0
for b in blocks:
    kind=b['type']
    if kind=='table':
        cap=plain(66,f'Table {b["number"]}. {b["title"]}',True)
        if b['number']==4:prop(cap,'pageBreakBefore',val='1')
        body.append(cap);body.append(table_xml(b))
        if b['note']:body.append(plain(68,b['note']))
        body.append(blank())
    elif kind=='figure':
        figure_count+=1;body.append(image_xml(b['path'],figure_count));body.append(plain(75,b['title']));body.append(blank())
    else:
        text=b['text']
        if kind=='abstract_heading':body.append(copy.deepcopy(source[16]))
        if kind=='availability' and 'https://github.com/' in text:
            text=re.sub(r'https://github.com/\S+', '[repository identifier withheld for blind review].',text)
        pattern={'title':1,'abstract_heading':18,'abstract':20,'keywords':22,'h1':25,'h2':41,'reference':95}.get(kind,27)
        if kind=='h1' and re.match(r'^\d+\.',text):text=re.sub(r'^\d+\.\s*','',text)
        elif kind=='h1':pattern=18
        p=plain(pattern,text,kind in ['h1','h2','abstract_heading'])
        if kind=='keywords':
            run=p.find('w:r',N);run.find('w:t',N).text='Keywords: '
            tail=copy.deepcopy(run);tail.find('w:t',N).text=text.removeprefix('Keywords: ')
            rp=tail.find('w:rPr',N)
            for tag in ['b','bCs','i','iCs']:
                for old in rp.findall('w:'+tag,N):rp.remove(old)
                rp.append(element(tag,val='0'))
            p.append(tail)
        body.append(p)
        if kind=='keywords':body.append(copy.deepcopy(source[22]))
        if kind not in ['abstract_heading','h1','h2']:body.append(blank())
body.append(section)
parts['word/document.xml']=E.tostring(root,xml_declaration=True,encoding='UTF-8',standalone=True)
parts['word/_rels/document.xml.rels']=E.tostring(relationships,xml_declaration=True,encoding='UTF-8',standalone=True)
for name in ['word/header1.xml','word/header2.xml','word/header3.xml']:
    r=E.fromstring(parts[name]);texts=r.findall('.//w:t',N)
    for i,t in enumerate(texts):t.text='Blind manuscript' if i==0 else ''
    parts[name]=E.tostring(r,xml_declaration=True,encoding='UTF-8',standalone=True)
settings=E.fromstring(parts['word/settings.xml'])
for e in settings.findall('w:updateFields',N):settings.remove(e)
settings.append(element('updateFields',val='true'))
parts['word/settings.xml']=E.tostring(settings,xml_declaration=True,encoding='UTF-8',standalone=True)
word=OUT/'MJST_Date_Disjoint_Blind_Manuscript.docx'
with zipfile.ZipFile(word,'w',zipfile.ZIP_DEFLATED) as z:
    for name,data in parts.items():z.writestr(name,data)
editable={'word/document.xml','word/_rels/document.xml.rels','word/header1.xml','word/header2.xml','word/header3.xml','word/settings.xml'}
with zipfile.ZipFile(template) as original,zipfile.ZipFile(word) as final:
    for name in original.namelist():
        if name not in editable:assert original.read(name)==final.read(name),name
    all_xml=' '.join(final.read(n).decode('utf-8') for n in final.namelist() if n.endswith('.xml'))
    for bad in ['adithyanayak2004','Author’s Name','emailaddress@school.edu.ph','Adithya Nayak']:
        assert bad not in all_xml,bad

# ReportLab is a separate reading-copy layout, not a claim about Word pagination.
fonts=BASE/'document_fonts';fonts.mkdir(exist_ok=True)
for variant in ['regular','bold']:
    f=fonts/f'Bodoni-{variant}.ttf';f.write_bytes(parts[f'word/fonts/Bodoni-{variant}.ttf'])
    pdfmetrics.registerFont(TTFont('Bodoni'+variant,str(f)))
for name,file in [('TNR','times.ttf'),('TNRB','timesbd.ttf'),('TNRI','timesi.ttf')]:
    pdfmetrics.registerFont(TTFont(name,'C:/Windows/Fonts/'+file))
pdfmetrics.registerFontFamily('TNR',normal='TNR',bold='TNRB',italic='TNRI',boldItalic='TNRB')
styles={
    'p':ParagraphStyle('body',fontName='TNR',fontSize=10,leading=11.5,alignment=TA_JUSTIFY,spaceAfter=9,allowWidows=0,allowOrphans=0),
    'title':ParagraphStyle('title',fontName='Bodonibold',fontSize=14,leading=16,alignment=TA_CENTER,spaceAfter=13),
    'h1':ParagraphStyle('main',fontName='TNRB',fontSize=11,leading=13,spaceBefore=12,spaceAfter=8,keepWithNext=True),
    'h2':ParagraphStyle('sub',fontName='TNRI',fontSize=10,leading=12,spaceBefore=9,spaceAfter=7,keepWithNext=True),
    'abstract_heading':ParagraphStyle('ah',fontName='TNRB',fontSize=11,leading=13,spaceAfter=6,keepWithNext=True),
    'abstract':ParagraphStyle('abs',fontName='TNRI',fontSize=9,leading=10.35,alignment=TA_JUSTIFY,spaceAfter=9),
    'keywords':ParagraphStyle('key',fontName='TNR',fontSize=9,leading=10.35,spaceAfter=12),
    'reference':ParagraphStyle('ref',fontName='TNR',fontSize=9,leading=10.35,spaceAfter=7,splitLongWords=True,allowWidows=0,allowOrphans=0),
    'caption':ParagraphStyle('cap',fontName='TNR',fontSize=9,leading=10.35,alignment=TA_CENTER,spaceAfter=6),
    'note':ParagraphStyle('note',fontName='TNR',fontSize=7,leading=8.2,spaceAfter=9),
    'cell':ParagraphStyle('cell',fontName='TNR',fontSize=9,leading=10.3),
}
def P(text,style='p'):return Paragraph(escape(text).replace('\n','<br/>'),styles.get(style,styles['p']))
def footer(canvas,doc):
    canvas.setFont('TNRI',7);canvas.drawCentredString(226.8,616,'Blind manuscript')
    if doc.page>1:
        canvas.setFont('TNR',9);canvas.drawString(72 if doc.page%2==0 else 376,26,str(doc.page))
    canvas.setTitle('Beyond Accuracy: date-disjoint blind manuscript');canvas.setAuthor('')
story=[]
for b in blocks:
    kind=b['type']
    if kind=='table':
        cells=[[P(str(v),'cell') for v in row] for row in [b['header']]+b['rows']]
        widths=[v*309.6 for v in (b['widths'] or [1/len(b['header'])]*len(b['header']))]
        table=Table(cells,colWidths=widths,hAlign='LEFT',repeatRows=1)
        table.setStyle(TableStyle([('LINEABOVE',(0,0),(-1,0),.75,black),('LINEBELOW',(0,0),(-1,0),.75,black),('LINEBELOW',(0,-1),(-1,-1),.75,black),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),4),('RIGHTPADDING',(0,0),(-1,-1),4),('TOPPADDING',(0,0),(-1,-1),3),('BOTTOMPADDING',(0,0),(-1,-1),3)]))
        story.append(KeepTogether([P(f'Table {b["number"]}. {b["title"]}','caption'),table,Spacer(1,5),P(b['note'],'note')]))
    elif kind=='figure':story.append(KeepTogether([Image(b['path'],width=309.6,height=216),P(b['title'],'caption'),Spacer(1,10)]))
    else:
        txt=b['text']
        if kind=='availability' and 'https://github.com/' in txt:txt=re.sub(r'https://github.com/\S+','[repository identifier withheld for blind review].',txt)
        story.append(P(txt,kind))
pdf=OUT/'MJST_Date_Disjoint_Blind_Manuscript.pdf'
SimpleDocTemplate(str(pdf),pagesize=(432.05,648.1),leftMargin=72,rightMargin=50.45,topMargin=57.55,bottomMargin=50.45).build(story,onFirstPage=footer,onLaterPages=footer)
(PDFDIR/pdf.name).write_bytes(pdf.read_bytes())

title_story=[P(blocks[0]['text'],'title'),Spacer(1,18),P('Adithya Nayak','h1'),P('Master of Computer Applications, Manipal Institute of Technology'),P('Manipal Academy of Higher Education, Manipal, India'),P('Corresponding author: adithyanayak2004@gmail.com'),P('Article type: Original Research Article'),Spacer(1,20),P('Author review before submission','h1'),P('The correspondence details above are retained from the supplied complete reading copy. MJST does not explicitly require an institutional email domain in the checked guidance; substitute a genuine institutional address if desired.'),P('Confirm the affiliation/postal address, funding and conflict declarations, and AI-assistance disclosure. Obtain the required professional proofreading certificate and letter of intent. This package does not certify that these author-controlled steps are complete.'),P('The blind manuscript omits author names and contact details. Repository identifiers that reveal authorship are withheld in that version; provide the reproducibility files through the journal’s permitted blinded-review route.')]
title_pdf=OUT/'MJST_Title_Page_and_Author_Items.pdf'
SimpleDocTemplate(str(title_pdf),pagesize=(432.05,648.1),leftMargin=72,rightMargin=50.45,topMargin=57.55,bottomMargin=50.45).build(title_story)
checks={'template_hash_unchanged':hashlib.sha256(template.read_bytes()).hexdigest()==expected,
        'preserve_only_parts_unchanged':True,'blind_identity_check':True,'tables_4_7_cant_split_and_keep_next':True,
        'word_field_refresh':'updateFields enabled; refresh in Word',
        'pdf_layout':'Separately typeset reading copy; not a native Word rendering.',
        'docx_visual_verification':'Pending alternate render; Word/LibreOffice is unavailable in this runtime.'}
(OUT/'document_checks.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
print('Created template-derived DOCX and reading PDFs')
