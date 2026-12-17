"""Stage the corrected research package or build its complete local ZIP."""
from __future__ import annotations
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import zipfile

BASE = Path(__file__).resolve().parent
PROJECT = BASE.parents[1]
SLUG = 'cic-cross-year-date-disjoint-2026-12'
PUBLIC = PROJECT/'publication_repo/research'/SLUG
ZIP = PROJECT/'output/CIC_date_disjoint_reproducibility_2026-12.zip'
CODE = ['experiment.py', 'rerun.py', 'analyse.py', 'download_data.py',
        'sample_cic2018.py', 'verify_archive.py', 'reconstruct_2017.py',
        'requirements-research.txt', 'requirements.txt', 'official_2017_status.md']
EXTENSIONS = {'.json','.csv','.txt','.parquet','.npz','.png','.pdf','.md','.svg'}

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

def write(path, value):
    path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')

def sources():
    mapping = {name:BASE/name for name in CODE}
    mapping['README.md'] = BASE/'README.public.md'
    mapping['execution.log'] = BASE/'training.log'
    mapping['samples/2018.parquet'] = BASE/'samples/2018.parquet'
    mapping['samples/2017.parquet'] = BASE/'samples/2017.parquet'
    for folder in ['inputs','reference','baseline','results']:
        for path in sorted((BASE/folder).rglob('*')):
            if path.is_file() and path.suffix in EXTENSIONS:
                mapping[path.relative_to(BASE).as_posix()] = path
    return mapping

def ready():
    run = read(BASE/'results/run.json')
    assert run['status']=='complete' and run['fits']==90
    assert run['score_files']==330 and run['evaluations']==660
    assert len(list((BASE/'results/scores').glob('*.npz')))==330
    audit=read(BASE/'results/analysis.json')
    assert audit['status']=='passed'
    assert audit['analysis_code_sha256']==sha(BASE/'analyse.py')
    for name,digest in run['source_hashes'].items():
        assert sha(BASE/name)==digest, f'Run script changed: {name}'
    for name,digest in run['sample_sha256'].items():
        assert sha(BASE/'samples'/name)==digest, f'Sample changed: {name}'
    for path in sources().values():
        assert path.is_file(), str(path)
        assert path.stat().st_size < 100*1024*1024, str(path)

def manifest(root):
    hashes = {p.relative_to(root).as_posix():sha(p) for p in sorted(root.rglob('*'))
              if p.is_file() and p.name!='SHA256SUMS.json'}
    write(root/'SHA256SUMS.json',hashes)
    return hashes

def verify(root):
    hashes=read(root/'SHA256SUMS.json')
    for name,digest in hashes.items():
        assert sha(root/name)==digest, name
    assert {p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()} == set(hashes)|{'SHA256SUMS.json'}
    return len(hashes)

def stage_public():
    ready()
    mapping=sources()
    if (BASE/'publication.json').exists():
        count=verify(PUBLIC)
        for name,path in mapping.items():
            assert sha(path)==sha(PUBLIC/name),f'Published source changed: {name}'
        return {'status':'verified published bytes','files':count+1}
    expected=set(mapping)|{'.gitattributes','PACKAGE.json','SHA256SUMS.json'}
    if PUBLIC.exists():
        unknown={p.relative_to(PUBLIC).as_posix() for p in PUBLIC.rglob('*') if p.is_file()}-expected
        assert not unknown, f'Unmanaged staged files: {unknown}'
    PUBLIC.mkdir(parents=True,exist_ok=True)
    for name,path in mapping.items():
        dest=PUBLIC/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(path,dest)
    (PUBLIC/'.gitattributes').write_text('* -text\n',encoding='ascii')
    write(PUBLIC/'PACKAGE.json',dict(created_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
          kind='public',primary_source_partitions='capture-date-disjoint in both years',
          model_fits=90,complete_score_files=330,evaluations=660,
          contains_2017_sample_values=True,contains_2018_sample_values=True,
          previous_protocol='../cic-cross-year-2026-12',public_path='research/'+SLUG,
          publication_note='Remote commit, not local staging, establishes publication.'))
    hashes=manifest(PUBLIC)
    return dict(public_directory=str(PUBLIC),files=len(hashes)+1,
                total_bytes=sum(p.stat().st_size for p in PUBLIC.rglob('*') if p.is_file()))

def build_full():
    ready()
    assert read(BASE/'publication.json')['status']=='published'
    stage_public()
    deliverables=BASE/'deliverables'
    assert list(deliverables.glob('*.pdf')) and list(deliverables.glob('*.docx'))
    with tempfile.TemporaryDirectory(prefix='cic-date-package-') as temporary:
        root=Path(temporary)/SLUG
        shutil.copytree(PUBLIC,root)
        shutil.copyfile(BASE/'samples/2017.parquet',root/'samples/2017.parquet')
        for name in ['publication.json','package_archive.py','README.md']:
            shutil.copyfile(BASE/name,root/name)
        for name in ['journal_audit.md','literature_audit.md','reference_doi_metadata.json']:
            shutil.copyfile(BASE.parent/name,root/name)
        for path in deliverables.rglob('*'):
            if path.is_file() and path.suffix in {'.pdf','.docx','.md','.json'}:
                dest=root/'deliverables'/path.relative_to(deliverables)
                dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(path,dest)
        pkg=read(root/'PACKAGE.json')
        pkg.update(kind='complete_local',contains_2017_sample_values=True,
                   public_commit=read(BASE/'publication.json')['commit'])
        write(root/'PACKAGE.json',pkg)
        hashes=manifest(root)
        ZIP.parent.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(ZIP,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
            for path in sorted(root.rglob('*')):
                if path.is_file(): archive.write(path,path.relative_to(root.parent).as_posix())
    with zipfile.ZipFile(ZIP) as archive:
        for name,digest in hashes.items():
            assert hashlib.sha256(archive.read(SLUG+'/'+name)).hexdigest()==digest,name
        assert len([n for n in archive.namelist() if n.endswith('.npz')])==330
    result=dict(status='passed',files=len(hashes)+1,zip=str(ZIP),
                zip_sha256=sha(ZIP),zip_bytes=ZIP.stat().st_size,
                public_commit=read(BASE/'publication.json')['commit'])
    write(ZIP.with_suffix('.audit.json'),result)
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--public',action='store_true')
    mode.add_argument('--full',action='store_true')
    args=parser.parse_args()
    print(json.dumps(stage_public() if args.public else build_full(),indent=2))
