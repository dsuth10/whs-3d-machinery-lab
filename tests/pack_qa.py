"""Check current guides, internal references, PDF exports and portable kit."""
from pathlib import Path
from urllib.parse import urlsplit,unquote
from zipfile import ZipFile
import csv,hashlib,re,json
from bs4 import BeautifulSoup
import fitz

root=Path(__file__).resolve().parents[1]
pack=root/'bronwyn-whs-3d-presentation-pack/bronwyn-whs-3d-pack'
hub=root.parents[1]/'Code Projects/douglassutherland.com/site/whs'
kit=root/'Meeting-demo'
missing=[]
count=0
for p in root.rglob('*.md'):
    if '__pycache__' in p.parts:continue
    for target in re.findall(r'\]\(([^)\n]+)\)',p.read_text(encoding='utf-8-sig')):
        url=urlsplit(target)
        if url.hostname=='douglassutherland.com' and url.path.startswith('/whs/'):
            dest=hub/url.path[5:]
        elif url.scheme or not url.path:continue
        else:dest=p.parent/unquote(url.path)
        count+=1
        if not dest.exists():missing.append((p.relative_to(root),target))
print(count,'local and project links checked')
for p in pack.glob('0*.md'):
    pdf=p.with_suffix('.pdf')
    with fitz.open(pdf) as doc:
        assert len(doc) and all(page.get_text().strip() for page in doc)
        if p.name.startswith(('04-','05-')):
            assert len(doc)==1
            assert (kit/pdf.name).read_bytes()==pdf.read_bytes()
            targets={x['uri'] for x in doc[0].get_links() if 'uri' in x}
            assert targets==set(re.findall(r'\]\((https://[^)]+)\)',p.read_text(encoding='utf-8-sig')))
            print(pdf.name,len(targets),'PDF destinations')
with ZipFile(root/'Meeting-demo.zip') as z:
    assert z.testzip() is None
    menu=BeautifulSoup((kit/'START.html').read_text(encoding='utf-8'),'html.parser')
    expected={'Meeting-demo/START.html','Meeting-demo/three-LICENSE.txt'}
    expected.update('Meeting-demo/'+urlsplit(a['href']).path for a in menu.select('a[href]'))
    assert set(z.namelist())==expected
    for n in expected:assert (root/n).read_bytes()==z.read(n)
    print(len(expected),'archive entries')
snapshot=json.loads((hub/'production/record.json').read_text(encoding='utf-8'))
dashboard=(kit/'production-dashboard.html').read_text(encoding='utf-8')
assert all(e['id'] in dashboard for e in snapshot['events'])
print(len(snapshot['events']),'dashboard events')
sheet=sorted((root/'Review-records').glob('review-*.csv'))[-1]
with sheet.open(encoding='utf-8-sig') as f:
    rows=list(csv.DictReader(f))
    for row in rows:
        for k in ['Page','Model']:
            assert hashlib.sha256((hub/row[k]).read_bytes()).hexdigest()==row[k+' SHA256'],row[k]
    print(len(rows),'review records match the release')
assert not missing,missing
