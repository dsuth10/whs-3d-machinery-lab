"""Package a fork truck with compatible named parts. No modelling application required."""
import json
from pathlib import Path
from shutil import copyfile
import struct

ROOT = Path(__file__).resolve().parent
HUB = ROOT.parents[1] / 'Code Projects/douglassutherland.com/site/whs'
TOYOTA = ROOT / 'tests/toyota/model'


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def validate(package, source):
    raw = source.read_bytes()
    magic, version, size, length, kind = struct.unpack_from('<4sIII4s', raw)
    assert (magic, version, size, kind) == (b'glTF', 2, len(raw), b'JSON')
    gltf = json.loads(raw[20:20+length])
    names = [node.get('name') for node in gltf['nodes'] if 'mesh' in node]
    for part in package['parts']:
        assert names.count(part['node']) == 1, part['node']
        assert len(part['anchor']) == len(part['view']) == 3
    assert sorted(package['sequence']) == list(range(len(package['parts'])))
    for case in package['scenarios']:
        assert 0 <= case['part'] < len(package['parts'])
        assert 0 <= case['answer'] < len(case['options'])
    triangles = sum(gltf['accessors'][a['indices']]['count']//3 for m in gltf['meshes'] for a in m['primitives'])
    print(source.name, len(raw), 'bytes,', len(names), 'mesh nodes,', triangles, 'triangles')


def build():
    package = read_json(HUB / 'forklift.json')
    validate(package, HUB / package['model'])
    anchors = read_json(TOYOTA / 'anchors.json')
    package.update(title='8FG25 forklift study', label='Field study 02 · Based on Toyota dimensions',
                   model='toyota.glb', poster='production/toyota.png',
                   eye=anchors['eye'], tyreMark=[-.79,.61,.576], heelMark=[-1.216,.248,.379],
                   axleZ=.415, rearAxle=.96)
    for part in package['parts']:
        part['anchor'] = anchors[part['node']]
        if part['node'] == 'seat_cushion':
            part['review'] = 'The illustrated buckle and belt are visible. Their condition and operation need a separate check on the real machine.'
        if part['node'] == 'counterweight':
            part['info'] = 'Look behind the seat for the illustrated gas cylinder. Its fittings and clearances are approximate. Compare the rear body with the generic model.'
    validate(package, TOYOTA / 'toyota.glb')
    copyfile(TOYOTA / 'toyota.glb', HUB / package['model'])
    copyfile(TOYOTA / 'toyota.png', HUB / package['poster'])
    (HUB / 'toyota.json').write_text(json.dumps(package, ensure_ascii=False, indent=2)+'\n', encoding='utf8')


if __name__ == '__main__':
    build()
