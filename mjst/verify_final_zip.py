"""Check every final local archive member against its recorded SHA-256."""
import hashlib
import json
from pathlib import Path
import zipfile

base=Path(__file__).resolve().parent
path=base.parent/'output/CIC_complete_reproducibility_2026-12.zip'
with zipfile.ZipFile(path) as z:
    prefix='cic-cross-year-2026-12/'
    manifest=json.loads(z.read(prefix+'SHA256SUMS.json'))
    assert set(z.namelist())=={prefix+name for name in manifest}|{prefix+'SHA256SUMS.json'}
    for name,expected in manifest.items():
        actual=hashlib.sha256(z.read(prefix+name)).hexdigest()
        assert actual==expected,name
    for name in ['2017','2018']:
        assert z.read(prefix+f'samples/{name}.parquet')==(base/f'samples/{name}.parquet').read_bytes()
    for name in ['CIC_Research_Completion_Report.pdf','MJST_Revised_Blind_Manuscript.docx','MJST_Revised_Blind_Manuscript.pdf','document_checks.json']:
        assert z.read(prefix+'deliverables/'+name)==(base/'deliverables'/name).read_bytes()
    publication=json.loads(z.read(prefix+'publication.json'))
    assert publication['status']=='published'
    assert len([n for n in z.namelist() if n.endswith('.npz')])==375
    print(f'PASS: all {len(manifest)} archived file hashes; both exact input samples; 375 complete score files; current final documents; publication record')
    with path.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    result=dict(status='passed',files=len(manifest),zip_sha256=digest,zip_bytes=path.stat().st_size,
                public_commit=publication['commit'])
    (base.parent/'output/CIC_complete_reproducibility_2026-12.audit.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
