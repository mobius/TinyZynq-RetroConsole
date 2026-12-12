"""Inspect Vivado .bit metadata and emit word-swapped PCAP payloads.
Header parsing is strict; device admission is intentionally XC7Z010 CLG400 only.
"""
from pathlib import Path
import hashlib,json,struct
TARGET='7z010clg400'

def parse_bit(data):
    def take(pos,n):
        if pos+n>len(data):raise ValueError('Truncated .bit header/payload')
        return data[pos:pos+n]
    n=struct.unpack('>H',take(0,2))[0];p=2+n
    if take(p,2)!=b'\0\1':raise ValueError('Not a Vivado .bit container')
    p+=2;fields={}
    for expected in b'abcd':
        if take(p,1)!=bytes([expected]):raise ValueError('Unexpected .bit header field')
        n=struct.unpack('>H',take(p+1,2))[0];raw=take(p+3,n);p+=3+n
        fields[chr(expected)]=raw.rstrip(b'\0').decode('ascii')
    if take(p,1)!=b'e':raise ValueError('Missing .bit payload')
    n=struct.unpack('>I',take(p+1,4))[0];p+=5;payload=take(p,n)
    if p+n!=len(data) or n<128 or n%4:raise ValueError('Invalid .bit payload length')
    if fields['b'].lower()!=TARGET:raise ValueError('Wrong FPGA part: '+fields['b'])
    if b'\xaa\x99\x55\x66' not in payload[:128]:raise ValueError('Missing configuration sync word')
    return fields,payload

def prepare(path,output):
    path=Path(path);data=path.read_bytes()
    if path.suffix.lower()!='.bit':raise ValueError('Import a Vivado .bit with device metadata; bare .bin admission is not implemented yet')
    fields,payload=parse_bit(data)
    # Zynq FPGA Manager expects each configuration word in little-endian order.
    converted=b''.join(payload[i:i+4][::-1] for i in range(0,len(payload),4))
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True);output.write_bytes(converted)
    manifest={'part':fields['b'],'design':fields['a'],'date':fields['c']+' '+fields['d'],
              'source':str(path.resolve()),'source_sha256':hashlib.sha256(data).hexdigest(),
              'pcap_bin':str(output.resolve()),'pcap_sha256':hashlib.sha256(converted).hexdigest(),
              'bytes':len(converted),'runtime_compatibility':'not-proven-by-file-validation'}
    output.with_suffix('.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    return manifest

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('bit');p.add_argument('output');a=p.parse_args()
    print(json.dumps(prepare(a.bit,a.output),indent=2))
