"""Board contracts used by production staging, bitstream checks and Orbit."""
import hashlib, json, re
from pathlib import Path
DIR=Path(__file__).resolve().parent/'boards'
IDS=('7010','7020')
DEFAULT=IDS[0]
def board(name=DEFAULT):
    if name not in IDS:raise ValueError('Unknown board')
    obj=json.loads((DIR/(name+'.json')).read_text(encoding='utf-8'))
    if obj['id']!=name or not re.fullmatch('xc7z0'+name[-2:]+'clg400-1',obj['part']):
        raise ValueError('Target and part disagree')
    # A new layout/DDR setup requires a matching XDC or PS7 adapter. Reject
    # unimplemented adapters instead of applying default settings silently.
    if obj['pinout']!='tinyzynq-7010-hdmi' or obj['ps7']!='existing-production-16bit':
        raise ValueError('Unsupported board pinout or PS7 profile')
    if type(obj['pcap_bytes']) is not int or obj['pcap_bytes']<128 or obj['pcap_bytes']%4:
        raise ValueError('Invalid uncompressed PCAP size')
    return obj
def device(name=DEFAULT):return board(name)['part'].split('clg')[0]
def header(name=DEFAULT):return board(name)['part'][2:].split('-')[0]
def output(parent,name):
    # Omitting --board preserves the original 7010 layout, including old CI jobs.
    return parent/name if name else parent
def convert(rel,data,name):
    if Path(rel).suffix.lower() not in ('.tcl','.bd','.xci'):return data
    old=board()['part'].encode()
    new=board(name)['part'].encode()
    data=data.replace(old,new)
    if rel.endswith('.xci'):data=data.replace(device().encode(),device(name).encode())
    chips=set(re.findall(rb'(?i)xc7z[0-9]+',data))
    if not chips.issubset({device(name).encode()}):
        raise ValueError(f'Unexpected part in {rel}: {chips}')
    return data
def plan(src,records,name):
    result=records.copy()
    refs=0
    for rel in records:
        if Path(rel).suffix.lower() not in ('.tcl','.bd','.xci'):continue
        before=(src/rel).read_bytes()
        if hashlib.sha256(before).hexdigest()!=records[rel]:raise ValueError('source changed: '+rel)
        after=convert(rel,before,name)
        refs+=after.count(device(name).encode())
        result[rel]=hashlib.sha256(after).hexdigest()
    if not refs:raise ValueError('No supported target part in '+str(src))
    return result
def stage(src,records,dest,name):
    expected=plan(src,records,name)
    for rel in records:
        dst=dest/rel
        dst.parent.mkdir(exist_ok=True,parents=True)
        data=(src/rel).read_bytes()
        if hashlib.sha256(data).hexdigest()!=records[rel]:raise ValueError('source changed: '+rel)
        dst.write_bytes(convert(rel,data,name))
    return expected
