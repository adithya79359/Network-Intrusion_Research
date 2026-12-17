"""Concise completion report with numerical evidence and unresolved boundaries."""
import csv
import json
from pathlib import Path
from statistics import mean,stdev
from html import escape
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,KeepTogether,PageBreak,Image
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor,white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

BASE=Path(__file__).resolve().parent
OUT=BASE/'deliverables'
for name,file in [('UI','segoeui.ttf'),('Bold','segoeuib.ttf')]:pdfmetrics.registerFont(TTFont(name,'C:/Windows/Fonts/'+file))
styles={
 'body':ParagraphStyle('body',fontName='UI',fontSize=10,leading=14,spaceAfter=10,textColor=HexColor('#283F50')),
 'title':ParagraphStyle('title',fontName='Bold',fontSize=23,leading=28,spaceAfter=16,textColor=HexColor('#17364A')),
 'heading':ParagraphStyle('heading',fontName='Bold',fontSize=15,leading=20,spaceAfter=12,textColor=HexColor('#176B62')),
 'small':ParagraphStyle('small',fontName='UI',fontSize=8.5,leading=11,spaceAfter=7),
 'cell':ParagraphStyle('cell',fontName='UI',fontSize=9,leading=12),
 'head':ParagraphStyle('head',fontName='Bold',fontSize=9,leading=12,textColor=white),
}
def p(t,style='body'):return Paragraph(escape(t),styles[style])
def link(t,url):return Paragraph(escape(t)+': <a color="#176B62" href="'+escape(url)+'">'+escape(url)+'</a>',styles['small'])
def table(headers,rows,widths):
 data=[[p(x,'head') for x in headers]]+[[p(str(x),'cell') for x in r] for r in rows]
 t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),HexColor('#17364A')),('ROWBACKGROUNDS',(0,1),(-1,-1),[HexColor('#F0F5F5'),white]),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7)]))
 return t
metrics=list(csv.DictReader((BASE/'results/metrics.csv').open()))
audit=json.loads((BASE/'results/analysis.json').read_text())
def select(src,model,k=12):return [r for r in metrics if r['source']==str(src) and r['model']==model and r['k']==str(k) and r['arm']=='main' and r['scenario']=='external' and r['operating_point']=='fixed']
def avg(r,k):return mean(float(x[k]) for x in r)
def percent(r,k):return f'{100*avg(r,k):.2f}'
pubpath=BASE/'publication.json'
pub=json.loads(pubpath.read_text()) if pubpath.exists() else None
story=[p('CIC intrusion-detection research\nCompletion report','title'),p('13 December 2026 | Five-seed rerun and independent score audit','small'),p('The scientific rerun is complete. All 105 model fits, 375 full score files and 750 metric rows passed independent checks. The results support a stronger, more precise paper: fixed-threshold failure is partly an operating-point problem, but model rankings and recall depend on direction, capture grouping and filtering.'),p('What is now resolved','heading'),table(['Requested improvement','Completed evidence'],[
 ['AP, ROC-AUC and PR curves','Every score retained; AP/AUC recalculated from arrays; PR and ROC figures supplied as PNG, PDF and editable SVG.'],
 ['Reproducibility','Exact local samples; source and split manifests; code/input hashes; complete parameters, packages, CPU/RAM and thread counts.'],
 ['Five or more seeds','Seeds 42-46 in both directions; five additional date-grouped 2017-source allocations.'],
 ['Six-feature cost','Size, warmed single-flow p50/p95, batch throughput and fit time for all three classifiers at 6 and 12 features.'],
 ['Conflict sensitivity','Target-conflict restoration and paired refitting with source-training conflicts; overlap rules preserved.'],
 ['References and front matter','All 11 original DOIs checked; Jin and Lee prior art added; title, abstract, five keywords and blind review copy prepared.']
 ],[130,379]),Spacer(1,13),p('The model remains an offline research classifier. These results do not demonstrate dependable live intrusion detection. The demonstration dashboard’s illustrative 98.5% value is not the accuracy of this cross-year experiment.','small'),PageBreak(),p('Measured accuracy and ranking','heading'),p('Five-seed means, twelve features, threshold 0.50. AP and AUC use the complete score arrays and do not depend on that threshold.'),table(['Train > test','Model','Acc. %','Recall %','F1 %','AP','AUC'],[[f'{str(src)[2:]} > {"18" if src==2017 else "17"}',m,percent(select(src,m),'accuracy'),percent(select(src,m),'recall'),percent(select(src,m),'f1'),f'{avg(select(src,m),"ap"):.3f}',f'{avg(select(src,m),"roc_auc"):.3f}'] for src in [2017,2018] for m in ['LR','RF','HGB']],[75,54,76,76,76,76,76]),Spacer(1,14),p('The 2018 target has 226,367 flows and 16.34% attacks; the 2017 target has 180,955 flows and 14.88% attacks. Always-benign accuracy is 83.66% and 85.12%, respectively. Five-seed mean accuracies in the table do not beat these baselines at 0.50.'),p('Forward RF and HGB score attacks above benign traffic better than chance on average, despite detecting only about 1.1% of attacks at 0.50. This supports a threshold-mismatch component. Source-selected thresholds raise forward tree recall to 6.15% and 5.41%, but target FPR rises to 4.39% and 6.11%; the source 1% constraint does not transfer.'),p('HGB has the best forward mean AP, RF the best forward mean AUC, LR the best reverse mean AP and HGB the best reverse mean AUC. LR is therefore not the universal ranking winner. Even target-oracle thresholds, selected using test labels, produce mean maximum F1 of only 0.469-0.479 forward; these optimistic diagnostics are not deployable settings.'),p('Sensitivity changes the interpretation','heading'),p('LR forward fixed-threshold recall falls from 22.50% under capture-file grouping to 2.00% under actual capture-date grouping. Reverse LR recall spans 3.66%-89.54% across seeds. Five seeds expose variability rather than establishing five independent replications.'),p('Conflict restoration is substantive. On a matched reverse target, RF AP rises from 0.190 to 0.288 after restoring conflicting source-training records, while LR AP falls from 0.339 to 0.298 and HGB from 0.297 to 0.256. The filter changes relative performance; it cannot be dismissed as routine cleaning.'),PageBreak(),p('Efficiency and its limits','heading'),p('Means across five seeds. Parentheses contain between-seed sample SD. Costs include preprocessing and prediction on existing feature vectors, with one thread.'),table(['Source','Model / k','p95 ms (SD)','Size KiB','Batch flows/s'],[[str(src),f'{m} / {k}',f'{avg(select(src,m,k),"single_p95_ms"):.3f} ({stdev(float(r["single_p95_ms"]) for r in select(src,m,k)):.3f})',f'{avg(select(src,m,k),"serialized_kib"):.2f}',f'{avg(select(src,m,k),"batch_flows_per_s"):,.0f}'] for src in [2017,2018] for m in ['LR','RF','HGB'] for k in [6,12]],[55,75,139,90,150]),Spacer(1,15),p('Six-feature LR is approximately 15% smaller and has lower mean observed p95 than twelve-feature LR. Tree timing improvements are inconsistent and noisy: reverse twelve-feature RF p95 spans 3.43-25.04 ms and HGB 0.78-6.26 ms. These outliers remain in the reported means. No universal speedup or production throughput is claimed.'),p('Hardware: Intel Core i5-12450H, 16 GiB installed RAM, Windows 11; Python 3.13.5, scikit-learn 1.8.0. Effective OpenMP/BLAS thread counts were one. Single p95 uses 100 warmed calls; throughput uses twenty 512-flow batches. Packet capture, flow completion, feature extraction, I/O, alert delivery and peak memory are outside the measurement.'),PageBreak(),p('Reproduction and submission status','heading'),p('The independent audit checked 49,450,776 saved prediction records across repeated models/scenarios; these are not unique network flows. Every saved ID, label, score-derived metric and split membership passed. All 144 predictive evaluations shared with the original three-seed run reproduced exactly; timing was remeasured. The existing 19 software tests also pass.'),p('The full local ZIP includes both exact pre-filter samples. The public package includes all scores, the exact 2018 sample and a tested 2017 reconstruction script. That script reproduced the 240,000-row Parquet file byte-for-byte. The public package omits 2017 feature values because blanket redistribution permission was not established. This distinction is stated in the availability section.')]
if pub:
 story.extend([p('The research package is publicly deposited on the dedicated research branch. The original default branch was not changed.'),link('Immutable research archive',pub['url']),p('Published commit: '+pub['commit'],'small')])
else:story.append(p('Public deposit is not yet confirmed. A local Git commit and complete staging directory are prepared; the manuscript does not claim a public archive until the remote upload is verified.'))
story.extend([p('Remaining boundaries','heading'),p('Official 2017 authentication remains open: the used data match the pinned unofficial mirror, not an independently retrieved official copy. The official portal requires registration. The 2018 inputs are official AWS byte-window samples, not the full corpus. These limitations cannot be removed by renaming files or deleting caveats.'),p('MJST’s checked guide/template require a blind Word manuscript, no more than 30 pages including references, an abstract no longer than 250 words, at most five alphabetized keywords, and author-supplied submission materials including a professional proofreading certificate and letter of intent. The portal was closed when checked. No explicit institutional-email mandate or generative-AI policy was found; absence of a policy is not permission. A truthful AI-assistance statement is included.'),link('MJST author guide','https://mjst.ustp.edu.ph/index.php/mjst/information/authors'),link('Submission checklist','https://mjst.ustp.edu.ph/index.php/mjst/about/submissions'),p('The blind manuscript follows the retained official template, with Tables 4 and 7 kept together. Its PDF reading copy is separately typeset and visually checked. The actual DOCX is checked structurally and through an approximate browser render; native Word pagination and page fields must be refreshed before submission. Editable SVG figure sources accompany raster previews. Author declarations and professional proofreading cannot be fabricated.'),p('Files to use','heading'),p('MJST_Revised_Blind_Manuscript.docx: editable blinded revision. MJST_Revised_Blind_Manuscript.pdf: reading copy. MJST_Title_Page_and_Author_Items.pdf: verified author details and outstanding author actions. CIC_complete_reproducibility_2026-12.zip: full local evidence. journal_audit.md and literature_audit.md: source-by-source checks and access limits.','small')])
def footer(c,d):
 c.setFillColor(HexColor('#176B62'));c.rect(0,834,595,8,fill=1,stroke=0)
 c.setFont('UI',8);c.setFillColor(HexColor('#5A6C76'));c.drawString(43,24,'CIC score audit | 13 December 2026');c.drawRightString(552,24,str(d.page))
 c.setTitle('CIC research completion report');c.setAuthor('IDS research project')
dest=OUT/'CIC_Research_Completion_Report.pdf'
SimpleDocTemplate(str(dest),pagesize=(595.28,841.89),leftMargin=43,rightMargin=43,topMargin=42,bottomMargin=42).build(story,onFirstPage=footer,onLaterPages=footer)
(BASE.parent/'output/pdf'/dest.name).write_bytes(dest.read_bytes())
print(dest)
