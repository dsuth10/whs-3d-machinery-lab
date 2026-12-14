"""Render the meeting guide and evidence sheet as A4 PDFs with a local vector QR code."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.graphics import renderSVG
import markdown
import sys

root=Path(__file__).resolve().parent
pack=root/'bronwyn-whs-3d-presentation-pack/bronwyn-whs-3d-pack'
def qr_svg(url):
    qr=QrCodeWidget(url,barWidth=90,barHeight=90)
    d=Drawing(90,90)
    d.add(qr)
    svg=renderSVG.drawToString(d)
    return svg[svg.index('<svg'):]

html="""<!doctype html><html lang="en-AU"><head><meta charset="utf-8"><title>{title}</title>
<style>
@page{size:A4;margin:15mm 16mm}
*{box-sizing:border-box}
body{margin:0;font:11pt/1.34 "Segoe UI",sans-serif;color:#233b3c}
aside{float:right;text-align:center;font-size:9pt;margin-left:18px}
svg{display:block;margin:auto}
small{font-weight:700;font-size:9.5pt;color:#13665a;letter-spacing:2px}
h1{font-size:25pt;line-height:1.1;letter-spacing:-1px;margin:11px 0;color:#123e39}
h2{font-size:15pt;margin:18px 0 5px;line-height:1.3;color:#105b51}
p{margin:6px 0}
a{color:#0c6156;text-underline-offset:2px}
body>p:last-of-type{border-top:2px solid #d17a26;padding-top:11px;margin-top:18px;font-size:10pt}
code{font-size:9pt}
</style></head><body><aside>{qr}{caption}</aside>
<small>WORKPLACE LEARNING &nbsp; / &nbsp; {label}</small>{body}</body></html>"""
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge')
    page=b.new_page()
    sheets=[
        ('04-Meeting-walkthrough','lesson.html','Open the lesson','PRESENTER GUIDE'),
        ('05-Evidence-and-limits','digger.html','Open the excavator','EVIDENCE SHEET')
    ]
    if '--lift' in sys.argv:
        pack=root/'Genie-GS-1932'
        sheets=[('Presenter-card','workshop.html','Open the workshop','LIVE BUILD')]
    for stem,route,caption,label in sheets:
        path=pack/(stem+'.md')
        source=path.read_text(encoding="utf-8-sig")
        content=html.replace('{title}',source.splitlines()[0][2:]).replace('{label}',label)
        content=content.replace('{qr}',qr_svg('https://douglassutherland.com/whs/'+route)).replace('{caption}',caption)
        page.set_content(content.replace('{body}',markdown.markdown(source)))
        page.pdf(path=str(path.with_suffix('.pdf')),prefer_css_page_size=True,print_background=True)
    b.close()
