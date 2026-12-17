import hashlib
import json
from pathlib import Path
import subprocess
repo=Path(__file__).resolve().parents[1]/'publication_repo'
prefix='research/cic-cross-year-2026-12/'
files=subprocess.check_output(['git','-c',f'safe.directory={repo.as_posix()}','-C',str(repo),'ls-files','--stage','-z'])
count=0
for item in files.split(b'\0'):
    if not item:continue
    metadata,name=item.split(b'\t',1)
    name=name.decode()
    if not name.startswith(prefix):continue
    content=(repo/name).read_bytes()
    expected=hashlib.sha1(b'blob '+str(len(content)).encode()+b'\0'+content).hexdigest()
    assert metadata.decode().split()[1]==expected,name
    count+=1
manifest=json.loads((repo/prefix/'SHA256SUMS.json').read_text())
assert count==len(manifest)+1,(count,len(manifest))
print(f'PASS: all {count} Git-index blobs preserve exact archived bytes')
