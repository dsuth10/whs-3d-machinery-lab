"""Generate a new private review register. Never replace prior decisions."""
import csv,datetime,hashlib,json
from offline_lesson import HUB,ROOT,read
folder=ROOT/'Review-records'
folder.mkdir(exist_ok=True)
target=folder/('review-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.csv')
with target.open('x',encoding='utf-8-sig',newline='') as f:
    rows=csv.writer(f)
    rows.writerow(['Page','Page SHA256','Model','Model SHA256','Review item','Evidence to check','Reviewer role','Date','Variant','Source edition and page','Finding','Decision','Correction','Retest'])
    for key in ['forklift','toyota','digger']:
        if key=='digger':
            page='digger.html'
            model='excavator.glb'
            items=[(name,'Verify geometry, anchor and movement') for name in ['Tracks','Blade','Cab','Counterweight','Boom','Arm','Bucket']]
            items.extend([('Yard','Views, figure and sweep'),('Practice','Check all three questions and feedback')])
        else:
            page='lesson.html'
            data=json.loads(read(key+'.json'))
            model=data['model']
            items=[(p['node'],p['prompt']+' '+p['review']) for p in data['parts']]
            items+=[(s['title'],s['feedback']) for s in data['scenarios']]
            items+=[(name,'Review against real configuration and site') for name in ['Warehouse','Loading dock','Path lab','Headset']]
        ids=[v for name in [page,model] for v in (name,hashlib.sha256((HUB/name).read_bytes()).hexdigest())]
        for name,prompt in items+[('Access','Keyboard, screen reader, physical touch and alternative formats')]:
            rows.writerow(ids+[name,prompt,'','','','','','Pending','',''])
print(target)
