"""Build private course imports. Run after offline_lesson.py web."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json,re,sys
from offline_lesson import ROOT,read,replace
from xml.etree import ElementTree
from html import escape

OUT=ROOT/'Course-delivery'
def build(name,html,title):
    folder=OUT/name
    folder.mkdir(parents=True,exist_ok=True)
    html=re.sub(r'<header>.*?</header>','',html,flags=re.S)
    html=html.replace('This practice result is temporary and does not certify competence.',
                      'A connected course can record the practice result. It does not certify competence.')
    html=html.replace('Restarting the activity clears your score.', 'Restarting clears the on-screen score. Finishing again sends the latest result.')
    obj=folder/'Storyline'
    obj.mkdir(exist_ok=True)
    for mode in ('storyline','scorm'):
        page=replace(html,'<html ','<html data-course="'+mode+'" ')
        if mode=='storyline':
            (obj/'index.html').write_bytes(page.encode())
            continue
        title=escape(title)
        manifest=f"""<?xml version="1.0" encoding="UTF-8"?>
<manifest identifier="WHS-{name}" version="1.0" xmlns="http://www.imsproject.org/xsd/imscp_rootv1p1p2" xmlns:adlcp="http://www.adlnet.org/xsd/adlcp_rootv1p2">
<metadata><schema>ADL SCORM</schema><schemaversion>1.2</schemaversion></metadata>
<organizations default="ORG"><organization identifier="ORG"><title>{title}</title>
<item identifier="ACT" identifierref="LESSON"><title>{title}</title></item></organization></organizations>
<resources><resource identifier="LESSON" type="webcontent" adlcp:scormtype="sco" href="index.html"><file href="index.html"/></resource></resources>
</manifest>"""
        ElementTree.fromstring(manifest)
        with ZipFile(folder/'SCORM-1.2.zip','w',compression=ZIP_DEFLATED) as z:
            z.writestr('imsmanifest.xml',manifest)
            z.writestr('index.html',page)
        print(name,len(page),'characters')

if __name__=='__main__':
    for key in ['forklift','toyota']:
        html=(ROOT/(key+'-offline.html')).read_text(encoding='utf-8')
        build(key,html,json.loads(read(key+'.json'))['title'])
    if len(sys.argv)>1:
        html=Path(sys.argv[1]).read_text(encoding='utf-8')
        if 'data-portable="true"' not in html:raise ValueError('Choose an exported lesson')
        build('custom',html,'Custom forklift practice')
    (OUT/'Rise-embed.txt').write_text('\n'.join(
        f'<iframe src="https://douglassutherland.com/whs/{path}" title="3D machinery practice" width="100%" height="900" allowfullscreen></iframe>'
        for path in ['lesson.html','lesson.html?machine=toyota','digger.html']),encoding='utf-8')
