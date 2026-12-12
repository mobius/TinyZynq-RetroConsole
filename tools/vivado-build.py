"""Windows entry point for clean non-project / Tcl hardware builds."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("target", choices=["menu720", "sms"])
parser.add_argument("--vivado", default=shutil.which("vivado.bat"))
parser.add_argument("--cache", type=Path)
parser.add_argument("--parent", type=Path, help="Short path on local NTFS")
opts = parser.parse_args()
if not opts.vivado:
    parser.error("Provide --vivado PATH/TO/vivado.bat")
dest = Path(tempfile.mkdtemp(prefix="tz-", dir=opts.parent.resolve() if opts.parent else None)).resolve()
print("Build directory", dest, flush=True)

def git(path, *args):
    return subprocess.check_output(["git", "-C", path, *args], text=True).strip()

def export(module, name):
    pin = git(root, "rev-parse", "HEAD:" + module)
    if git(root/module, "rev-parse", "HEAD") != pin:
        raise RuntimeError("Wrong submodule revision: " + module)
    tar = dest / (name + ".tar")
    git(root/module, "archive", "-o", tar, pin, "source/" + name)
    subprocess.run(["tar", "-xf", tar, "--strip-components", "1", "-C", dest], check=True)
    return dest/name

project = export("shared/multicore", "tiny-zynq-multicore")
script, token, bit = "host/build_menu720.tcl", "MENU720_BITSTREAM_READY", "build/menu720-hp2/menu720.bit"
if opts.target == "sms":
    project = export("platforms/sms", "tiny-zynq-sms")
    rel, url, pin = json.loads((root/"tools/deps.json").read_text())["sms"]
    dep = dest/rel
    dep.mkdir(parents=True, exist_ok=True)
    git(dep, "init", "-q")
    git(dep, "fetch", "--no-tags", "--depth=1", opts.cache.resolve()/rel if opts.cache else url, pin)
    git(dep, "checkout", "--detach", pin)
    subprocess.run([sys.executable, "host/prepare.py"], cwd=project, check=True)
    script, token, bit = "host/build_board.tcl", "SMS_BOARD_BUILD_READY", "build/board/sms-selftest.bit"
log = dest/"build.log"
with log.open("wb") as stream:
    proc = subprocess.run([opts.vivado, "-mode", "batch", "-source", script],
                          cwd=project, stdout=stream, stderr=subprocess.STDOUT)
text = log.read_text(errors="replace")
timing = re.search(r"_TIMING setup=([+-]?[\d.]+) hold=([+-]?[\d.]+)", text)
if (proc.returncode or token not in text.splitlines() or not timing
        or min(map(float, timing.groups())) < 0 or not (project/bit).stat().st_size
        or re.search(r"^ERROR:",text,re.M)):
    raise SystemExit("Check Vivado diagnostics: " + str(log))
print("PASS", timing.group(), project/bit)
