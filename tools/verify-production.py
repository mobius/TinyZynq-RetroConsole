"""Compare clean rebuilds and/or the source checkout with the tested FPGA baseline."""
import argparse, hashlib, json, runpy
from pathlib import Path
from audit_pl import TARGETS, inputs, sha
from bitstream import parse_bit

def check(k, source, expected, parent):
    records=inputs(source(k,None))
    encoded=json.dumps(records,sort_keys=True,separators=(',',':')).encode()
    if hashlib.sha256(encoded).hexdigest()!=expected['source_sha256']:
        raise ValueError("source inventory changed")
    if parent is None:
        return
    d=parent/k
    results=json.loads((d/'audit.json').read_text(encoding='utf8'))
    if not results['passed'] or results['target']!=k or results['errors']:
        raise ValueError("not a successful production result")
    if json.loads((d/'inputs.json').read_text())!=records:
        raise ValueError("build inputs differ from current source")
    def pair(bit, image, timing, digest):
        if sha(image)!=digest:
            raise ValueError(f"payload differs from baseline: {image}")
        payload=parse_bit(bit.read_bytes())[1]
        if len(payload)!=2083740 or any(payload[i::4]!=image.read_bytes()[3-i::4] for i in range(4)):
            raise ValueError(f"bit and PCAP mismatch: {bit}")
        report=timing.read_text(errors='replace')
        if 'All user specified timing constraints are met.' not in report:
            raise ValueError("no timing sign-off")
    pair(d/results['bit'], d/(k+'.pcap.bin'), d/'timing.rpt', expected['pcap_sha256'])
    if k=='n64fast':
        if (d/'implementation/village.bit').exists():
            pair(d/'implementation/village.bit', d/'village.pcap.bin', d/'implementation/village-timing.rpt', expected['zelda77_sha256'])
        else:
            pair(d/'zelda77.bit', d/'zelda77.pcap.bin', d/'zelda77-timing.rpt', expected['zelda77_sha256'])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('targets',choices=TARGETS+['all','pc98'],nargs='+')
    p.add_argument('--parent',type=Path,help='Also check these output directories')
    args=p.parse_args()
    tools=Path(__file__).resolve().parent
    source=runpy.run_path(str(tools/'run-production.py'))['source']
    ref=json.loads((tools/'fpga-reference.json').read_text(encoding='utf8'))
    if set(ref)!=set(TARGETS):raise ValueError("baseline is incomplete")
    failed=[]
    for k in TARGETS if 'all' in args.targets else args.targets:
        if k=='pc98':k='pc88'
        try:
            check(k,source,ref[k],args.parent)
            print('MATCH',k,'sources + images + timing' if args.parent else 'sources')
        except (ValueError,KeyError,OSError) as e:
            print('FAIL',k,e)
            failed.append(k)
    if failed:raise SystemExit('Check failed: '+', '.join(failed))

if __name__=='__main__':main()
