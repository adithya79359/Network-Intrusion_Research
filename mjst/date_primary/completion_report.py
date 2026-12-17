"""Correction report generated only from the audited date-disjoint experiment."""
import csv
import json
from pathlib import Path
from statistics import mean,stdev
from html import escape
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor,white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

BASE=Path(__file__).resolve().parent
OUT=BASE/'deliverables';OUT.mkdir(exist_ok=True)
for name,file in [('UI','segoeui.ttf'),('Bold','segoeuib.ttf')]:
    pdfmetrics.registerFont(TTFont(name,'C:/Windows/Fonts/'+file))
styles={
 'body':ParagraphStyle('body',fontName='UI',fontSize=10,leading=14,spaceAfter=10,textColor=HexColor('#283F50')),
 'title':ParagraphStyle('title',fontName='Bold',fontSize=23,leading=28,spaceAfter=16,textColor=HexColor('#17364A')),
 'heading':ParagraphStyle('heading',fontName='Bold',fontSize=15,leading=20,spaceAfter=12,keepWithNext=True,textColor=HexColor('#176B62')),
 'small':ParagraphStyle('small',fontName='UI',fontSize=8.5,leading=11,spaceAfter=7),
 'cell':ParagraphStyle('cell',fontName='UI',fontSize=9,leading=12),
 'head':ParagraphStyle('head',fontName='Bold',fontSize=9,leading=12,textColor=white),
}
def p(t,style='body'):return Paragraph(escape(t),styles[style])
def link(t,url):return Paragraph(escape(t)+': <a color="#176B62" href="'+escape(url)+'">'+escape(url)+'</a>',styles['small'])
def table(headers,rows,widths):
    data=[[p(x,'head') for x in headers]]+[[p(str(x),'cell') for x in row] for row in rows]
    t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),HexColor('#17364A')),('ROWBACKGROUNDS',(0,1),(-1,-1),[HexColor('#F0F5F5'),white]),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7)]))
    return t
def read(name):return list(csv.DictReader((BASE/name).open(encoding='utf-8',newline='')))
metrics=read('results/metrics.csv')
baseline=read('baseline/metrics.csv')
audit=json.loads((BASE/'results/analysis.json').read_text())
assert audit['status']=='passed' and audit['day_splits_disjoint']
def select(src,model,k=12,rule='fixed',rows=metrics):
    r=[r for r in rows if r['source']==str(src) and r['model']==model and r['k']==str(k) and r['arm']=='main' and r['scenario']=='external' and r['operating_point']==rule]
    assert len(r)==5
    return r
def avg(rows,key):return mean(float(x[key]) for x in rows)
def percent(rows,key):return f'{100*avg(rows,key):.2f}'
def winner(src,key):return max(['LR','RF','HGB'],key=lambda m:avg(select(src,m),key))
pubpath=BASE/'publication.json'
pub=json.loads(pubpath.read_text()) if pubpath.exists() else None
story=[
p('CIC intrusion-detection research\nDate-disjoint correction report','title'),
p('17 December 2026 | Five seeds, full scores and verified source dates','small'),
p('The 2017 source split has been corrected and rerun. Capture date is now the primary grouping unit in both directions, for six and twelve features, all three classifiers, fixed and validation-selected thresholds, and conflict-refit sensitivity. The earlier file-group 2017 values are retained only as a historical comparison.'),
p('What changed','heading'),
table(['Issue','Corrected evidence'],[
 ['Same-day source overlap','Zero shared dates across source training, validation and internal testing in all ten source-year/seed allocations. 2017 uses 3/1/1 dates; 2018 uses 6/2/2.'],
 ['Different Val. reliability by direction','Both primary directions now use date-disjoint validation. The old 2017 Val. rows used overlapping dates; old 2018 rows were already date-disjoint.'],
 ['Missing scores and replication','90 fits, 330 full score archives and 660 metric rows; AP, ROC-AUC, PR/ROC curves, exact local samples, scripts, manifests, hardware and environment retained.'],
 ['Compact cost and filtering','Five seeds (42-46), size and latency for 6/12 features, target-conflict restoration and matched source-conflict refits.']
],[130,379]),Spacer(1,13),
p('The all-partitions-both-classes rule places benign-only Monday 2017 in training. Random date grouping is not a chronological forward holdout and does not establish independent hosts or capture environments. The external test population is unchanged.','small'),
PageBreak(),
p('Corrected accuracy and score ranking','heading'),
p('Primary five-seed means, twelve features, threshold 0.50. AP and ROC-AUC use every saved score and are independent of the operating threshold.'),
table(['Train > test','Model','Acc. %','Recall %','F1 %','AP','AUC'],[
 [f'{str(src)[2:]} > {"18" if src==2017 else "17"}',m,percent(select(src,m),'accuracy'),percent(select(src,m),'recall'),percent(select(src,m),'f1'),f'{avg(select(src,m),"ap"):.3f}',f'{avg(select(src,m),"roc_auc"):.3f}']
 for src in [2017,2018] for m in ['LR','RF','HGB']
],[75,54,76,76,76,76,76]),Spacer(1,12),
p('The 2018 target contains 226,367 flows with 16.34% attacks; the 2017 target contains 180,955 flows with 14.88% attacks. Always-benign accuracy is 83.66% and 85.12%, respectively. High accuracy alone does not establish useful attack detection.'),
p(f'Forward RF detects {percent(select(2017,"RF"),"recall")}% of attacks at 0.50, but AP is {avg(select(2017,"RF"),"ap"):.3f} and AUC is {avg(select(2017,"RF"),"roc_auc"):.3f}. RF and HGB therefore retain useful ranking information despite weak default-threshold detection. A threshold-mismatch component is supported; transfer is not solved.'),
p(f'The highest forward mean AP belongs to {winner(2017,"ap")}; the highest forward AUC to {winner(2017,"roc_auc")}. The reverse winners are {winner(2018,"ap")} for AP and {winner(2018,"roc_auc")} for AUC. Fixed-threshold F1 is highest for {winner(2017,"f1")} forward and {winner(2018,"f1")} in reverse. LR is not a universal winner.'),
p('The dashboard is an offline flow-classification demonstration. Its illustrative 98.5% display is not the accuracy of this cross-year experiment. No live operational reliability, automatic mitigation or attack-to-alert delay is established.'),
PageBreak(),
p('Thresholds after the split correction','heading'),
p('Twelve features, five-seed mean percentages. Both directions now select Val. thresholds on source dates absent from training and internal testing.'),
table(['Train > test','Model','0.50 recall','0.50 FPR','Val. recall','Val. FPR'],[
 [f'{str(src)[2:]} > {"18" if src==2017 else "17"}',m,percent(select(src,m),'recall'),percent(select(src,m),'fpr'),percent(select(src,m,rule='source_fpr_1pct'),'recall'),percent(select(src,m,rule='source_fpr_1pct'),'fpr')]
 for src in [2017,2018] for m in ['LR','RF','HGB']
],[75,54,95,95,95,95]),Spacer(1,12),
p('Val. selects the highest source-validation recall with empirical FPR at most 1%. Corrected source validation uses held-out dates in both directions. The threshold is then frozen for external testing; the target FPR can exceed 1%.'),
p(f'With corrected 2017-source validation, RF reaches {percent(select(2017,"RF",rule="source_fpr_1pct"),"recall")}% external recall at {percent(select(2017,"RF",rule="source_fpr_1pct"),"fpr")}% FPR. HGB reaches {percent(select(2017,"HGB",rule="source_fpr_1pct"),"recall")}% recall at {percent(select(2017,"HGB",rule="source_fpr_1pct"),"fpr")}% FPR. Source independence improves, but the false-alert constraint still does not transfer.'),
p('The superseded 2017 file-group Val. recall/FPR pairs were '+', '.join(f'{m} {percent(select(2017,m,rule="source_fpr_1pct",rows=baseline),"recall")}/{percent(select(2017,m,rule="source_fpr_1pct",rows=baseline),"fpr")}%' for m in ['LR','RF','HGB'])+'. Those estimates used overlapping source dates. The 2018 predictive results remain unchanged; its validation dates were already disjoint.'),
p('The archive supplies all six-feature operating points in results/main_summary.csv and all paired grouping contrasts in results/file_vs_day_summary.csv. Twelve-feature 2017 predictions match the previously completed date-group sensitivity run.'),
p('Conflict filtering remains a substantive choice','heading'),
p('The target-only sensitivity restores 18,633 eligible conflicting 2018 rows or 15,486 eligible conflicting 2017 rows while freezing the fitted model and threshold. A separate twelve-feature arm restores conflicting source-training rows and compares original/refitted models on an identical overlap-screened target. These contrasts measure filtering sensitivity; they do not recover unrestricted raw-traffic performance.'),
PageBreak(),
p('Measured efficiency','heading'),
p('Five-seed means, with sample SD in parentheses. One-thread pipeline costs include imputation, scaling and prediction on precomputed feature vectors.'),
table(['Source','Model / k','p95 ms (SD)','Size KiB','Batch flows/s'],[
 [str(src),f'{m} / {k}',f'{avg(select(src,m,k),"single_p95_ms"):.3f} ({stdev(float(r["single_p95_ms"]) for r in select(src,m,k)):.3f})',f'{avg(select(src,m,k),"serialized_kib"):.2f}',f'{avg(select(src,m,k),"batch_flows_per_s"):,.0f}']
 for src in [2017,2018] for m in ['LR','RF','HGB'] for k in [6,12]
],[55,75,139,90,150]),Spacer(1,12),
p('Six-feature LR has a smaller artifact than twelve-feature LR. Latency changes are model-, split- and host-dependent; no universal speedup is inferred. All outliers remain in the mean and SD. Batch throughput is not the reciprocal of single-flow p95.'),
p('Hardware: Intel Core i5-12450H, 15.65 GiB OS-visible RAM, Windows 11; Python 3.13.5, scikit-learn 1.8.0. Effective OpenMP/BLAS thread counts were one. Single-flow p95 uses 100 warmed calls; throughput uses twenty 512-flow batches. Packet capture, flow completion, extraction, I/O, alert delivery and peak RAM are outside the measurement.'),
PageBreak(),
p('Reproduction and remaining boundaries','heading'),
p(f'The independent audit verified {audit["saved_score_records"]:,} saved prediction records across repeated model/scenario evaluations; these are not unique network flows. All {audit["score_files"]} score archives and {audit["metric_rows"]} metric rows passed score, label and membership checks. No source dates overlap across primary train/validation/test partitions.'),
p('Both exact pre-filter samples are included in the local and public packages, together with all scores, source and split manifests, scripts and a deterministic reconstruction recipe. The samples contain twelve numeric flow measurements, binary labels and capture-file identifiers, without IP addresses or payloads. Dataset citations, access terms and the 2017 mirror provenance remain explicit.')
]
if pub:
    story += [link('Immutable corrected research package',pub['url']),p('Published commit: '+pub['commit'],'small')]
else:
    story += [p('Corrected public deposit is not yet confirmed. This draft does not claim a published commit before the remote upload is verified.')]
story += [
p('Official 2017 provenance remains unresolved. The used archive matches a pinned unofficial mirror; it has not been matched to an authenticated official copy. The official registration portal was checked again on 13 December 2026 and still showed a server-error message. The 2018 source is official AWS data, but the experimental input is a bounded byte-window sample rather than the full corpus.'),
p('Five seeds describe repeated source partitions of the same sampled captures, with reused external flows. They are not independent population replications. Capture-date separation fixes the identified source overlap; it does not remove benchmark labeling defects, near duplicates, feature-version differences or sampling limitations.'),
p('Submission materials','heading'),
p('The blind manuscript follows the retained MJST template, has a title, abstract and five alphabetized keywords, and keeps Tables 4 and 7 together. The author must confirm declarations and the correspondence address, obtain the required proofreading certificate and letter of intent, and refresh native Word pagination and fields. The separate PDF is a reading copy. Author-controlled steps are not represented as completed.'),
link('MJST author guide','https://mjst.ustp.edu.ph/index.php/mjst/information/authors'),
link('Submission checklist','https://mjst.ustp.edu.ph/index.php/mjst/about/submissions'),
p('The checked portal was closed. The available guide specifies no institutional-email mandate or explicit generative-AI policy. The manuscript includes a truthful AI-assistance disclosure. Journal and DOI audit records retain checked sources and access limitations.','small'),
p('Use MJST_Date_Disjoint_Blind_Manuscript.docx and its PDF reading copy, plus CIC_date_disjoint_reproducibility_2026-12.zip. The older file-group manuscript is superseded for primary 2017 results.','small')
]
def footer(c,d):
    c.setFillColor(HexColor('#176B62'));c.rect(0,834,595,8,fill=1,stroke=0)
    c.setFont('UI',8);c.setFillColor(HexColor('#5A6C76'));c.drawString(43,24,'CIC date-disjoint correction | 17 December 2026');c.drawRightString(552,24,str(d.page))
    c.setTitle('CIC date-disjoint correction report');c.setAuthor('IDS research project')
dest=OUT/'CIC_Date_Disjoint_Correction_Report.pdf'
SimpleDocTemplate(str(dest),pagesize=(595.28,841.89),leftMargin=43,rightMargin=43,topMargin=42,bottomMargin=42).build(story,onFirstPage=footer,onLaterPages=footer)
pdfdir=BASE.parent.parent/'output/pdf';pdfdir.mkdir(exist_ok=True)
(pdfdir/dest.name).write_bytes(dest.read_bytes())
print(dest)
