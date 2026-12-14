from pathlib import Path
import shutil
root=Path.cwd()
site=root.parents[1]/'Code Projects/douglassutherland.com/site/whs'
def replace(p,a,b):
    s=p.read_text(encoding='utf-8-sig')
    assert a in s,a
    p.write_text(s.replace(a,b),encoding='utf8')
assert (site/'library.html').read_bytes()==(site/'index.html').read_bytes()
shutil.copy(site/'index.html',site/'library.html')
p=root/'scroll_build.py'
s=p.read_text(encoding='utf-8-sig')
import offline_lesson, tempfile,json
corrected=root/'tests/kubota/corrected'
with tempfile.TemporaryDirectory() as tmp:
    local=Path(tmp)
    code=s[s.index('        for name in'):s.index('        html=')]
    import textwrap
    exec("if True:\n"+code)
    for name in ['digger.js','yard.js','joints.js']:
        shutil.copy(local/name,site/name)
s=s[:s.index('        # Positive glTF')]+s[s.index('        html='):]
p.write_text(s,encoding='utf8')
shutil.copy(corrected/'excavator.glb',site/'excavator.glb')
replace(site/'joints.js','const floor=model.matrixWorld.elements[13]+0.025;', 'const floor=model.matrixWorld.elements[13]+0.025*model.scale.y;')
replace(site/'viewer.js','"excavator","1.76"','"excavator","1.87"')
replace(site/'library.html','<strong>Douglas Sutherland</strong>', '<a href="./">← Film</a>')
replace(site/'library.html','<div class="cards">\n<a href="toyota.html">','<div class="cards">\n<a href="cat-950.html">Cat 950 wheel loader<span>Trace the standard lift model back to its measurements and cycle times</span></a>\n<a href="toyota.html">')
replace(site/'library.html','12 December 2026','13 December 2026')
replace(site/'excavator.html','12 December 2026','13 December 2026')
replace(site/'excavator.html','from −105° to +8°','from −69° to +36°. Choose <a href="digger.html#teeth-down">Teeth down</a> to see the cutting edge point down in Reach')
replace(site/'excavator.html','We checked 221 poses','Before rebuilding the bucket, we checked 221 poses')
replace(site/'excavator.html','Play movement follows selected paths through those poses.','The new mounting ears sit above the bucket. We checked 144 film frames and sampled 106 bucket settings at each of four preset poses. The five teeth moved towards the cab during the filmed curl.')
replace(site/'excavator.html','Posed Blender study · Original geometry','Earlier study · Superseded bucket geometry')
replace(site/'workflow.html','For the revised rig,','For the earlier long-reach study,')
replace(site/'workflow.html','The browser checks covered 16 combinations of slider endpoints.', 'The browser checks covered 16 combinations of slider endpoints. A later side-view check revealed a reversed bucket. We rebuilt the shell and mounting ears, checked tooth travel towards the cab and tested the new slider in four poses.')
replace(root/'digger-template.html','<body><header>', '<body><span hidden id="bucket"></span><span hidden id="teeth-down"></span><header>')
replace(root/'digger-template.html','<title>', '<link rel="icon" href="data:,"><title>')
replace(root/'scroll_build.py',"""        html=html.replace('<title>', '<link rel="icon" href="data:,"><title>')\n""",'')
replace(root/'tests/lesson_qa.py','t.goto(base,wait_until=',"t.goto(base+'library.html',wait_until=")
replace(root/'tests/verify_comparisons.py','kubota/motion/excavator-motion.glb','kubota/corrected/excavator.glb')
replace(root/'meeting_bundle.py',"viewer('index.html'","viewer('library.html'")
replace(root/'tests/motion_qa.py',"preview='--stage' in sys.argv or '--preview' in sys.argv","preview=True")
replace(root/'tests/digger_qa.py',"'End' if '--stage' in sys.argv or '--preview' in sys.argv else 'Home'","'End'")
replace(root/'tests/documentation_qa.py',"t.wait_for_function('[...document.images]","t.evaluate(\"document.querySelectorAll('img[loading=lazy]').forEach(i=>i.loading='eager')\")\n            t.wait_for_function('[...document.images]")


