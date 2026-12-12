"""Run only the checked, device-free NEON self-test in a temporary board directory."""
import argparse
import base64
import hashlib
from pathlib import Path
import re
import sys
import uuid

root = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(root / 'shared/multicore/source/tiny-zynq-multicore/host'))
from serial_board import command

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('binary', type=Path)
parser.add_argument('--port', required=True)
args = parser.parse_args()
data = args.binary.read_bytes()
digest = hashlib.sha256(data).hexdigest()
if digest != 'd8bdb58772bff581cbef64b618701018c6d3d8c5eb2ee3f648319653e272c477':
    raise SystemExit('Unrecognized self-test build. Review the compiler and binary before updating the digest.')

def check(body):
    tag = 'PIX' + uuid.uuid4().hex[:8]
    msg = 'b=/bin/busybox; (set -e; '+body+'); r=$?; echo; echo STATUS-$r; echo '+tag
    reply = command(args.port, msg, tag).replace('\r','')
    if '\nSTATUS-0\n' not in reply:
        raise RuntimeError(reply[-350:])
    return reply

reply = check('$b pidof tinyzynq-menu && $b mktemp -d /tmp/px.XXXXXX')
folder = re.search(r'(?m)^/tmp/px\.[a-zA-Z0-9]{6}$', reply)[0]
for i in range(0, len(data), 420):
    part = base64.b64encode(data[i:i+420]).decode()
    check(f'echo {part} | $b base64 -d >> {folder}/test')
reply = check(f'cd {folder}; test "$($b sha256sum test | $b cut -d " " -f 1)" = {digest}; '
              '$b chmod 700 test; ./test; echo PIXEL_OK; $b pidof tinyzynq-menu')
if '\nPIXEL_OK\n' not in reply:
    raise RuntimeError(reply[-350:])
print('PASS ARM NEON RGB555 + RGB888', digest)
