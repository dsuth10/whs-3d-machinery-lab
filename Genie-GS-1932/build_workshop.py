"""Generate the offline and website versions from one template and the research links."""
from pathlib import Path
import re,html
folder=Path(__file__).resolve().parent
root=folder.parent
site=root.parents[1]/'Code Projects/douglassutherland.com/site/whs'
report=(root/'machinery-animation-research.md').read_text(encoding='utf-8-sig')
refs=[re.findall(r'\]\((https://[^)]+)\)',group) for group in re.split(r'### \d\. ',report)[1:]]
rows=[
('Static Blender model','Cat 950 wheel loader','Track the bucket pin through a 9.8 s cycle. Verify hydraulic travel before animating the lift.'),
('Build walkthrough','Genie GS-1932','Use a level floor as the reference for the 4.75 m rise. Confirm the actual arm and slider geometry before detailed rigging.'),
('Reference available','Genie Z-45/25J RT','Trace the platform along the reach diagram. Use the 2019 RT configuration and verify boom offsets and levelling.'),
('Reference available','Kubota SVL75-3','Follow the lift arms on a standard-track compact loader. Check the 3,117 mm maximum hinge height and intermediate path.'),
('Resolve reach first','Genie Z-45/25J DC','Compare the electric boom with the RT. Resolve the 6.75 m and 7.65 m horizontal reach figures with Genie before deciding the geometry.'),
('Drawing needed','Manitou MT 625 H','Animate telescopic extension separately from boom lift. Obtain the matching dimensioned drawing and load chart.'),
('Confirm variant','JCB 3CX','Move from the front loader to the backhoe and show the difference in bucket motion. Match the Australian variant to its drawing first.')]
assert len(rows)==len(refs)==7
cards=''
for i,(status,title,body) in enumerate(rows):
    assert refs[i]
    url=refs[i][0 if i!=3 else 1]
    links='<a href="'+html.escape(url)+'">Source ↗</a>'
    if i==0: links+='<a href="cat-950.html">Open model →</a>'
    if i==4: links+='<a href="'+html.escape(refs[i][1])+'">Product page ↗</a>'
    cards+=f'<article><small>{status}</small><h3>{title}</h3><p>{body}</p>{links}</article>\n'
page=(folder/'workshop.html').read_text(encoding='utf-8-sig').replace('GENIEURL',refs[1][0]).replace('CARDS',cards)
(site/'workshop.html').write_text(page,encoding='utf8',newline='\n')
(folder/'demonstration.html').write_text(page.replace('href="./"','href="../Scroll-preview/index.html"').replace('href="cat-950.html"','href="../Meeting-demo/cat-950.html"').replace(refs[1][0],'GS-1932-2026-en-AU.pdf#page=1'),encoding='utf8')
