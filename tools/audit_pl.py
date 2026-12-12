"""Audit an isolated production run. No SD writes, even when timing passes."""
from pathlib import Path
import hashlib, json, re, sys
from bitstream import prepare

TARGETS = "menu4 megadrive nes snes gba gbc psx pc88 cps1 cps15 cps2 cps3 neogeo saturn saturnguardian saturngun saturnpanzer saturnleynos saturnzwei saturndaytona n64 n64fast n64animal sms".split()
SUFFIXES = set(".bd .f .hex .inc .mem .py .sv .svh .tcl .v .vh .vhd .xci .xdc".split())

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def inputs(src):
    records = {}
    for p in sorted(src.rglob("*")):
        if p.is_symlink() or getattr(p,"is_junction",lambda:False)():
            raise ValueError("external link: "+str(p))
        if not p.is_file(): continue
        if p.suffix.lower() not in SUFFIXES: raise ValueError("unexpected input: "+str(p))
        if re.search(rb"(?i)(?<![a-z0-9_])[a-z]:[\\/](?:Codex|HardwareProjects|Users)[\\/]",p.read_bytes()):
            raise ValueError("host path: "+str(p))
        records[p.relative_to(src).as_posix()] = sha(p)
    if "build.tcl" not in records: raise ValueError("missing build.tcl")
    return records

def inspect(k, src, d, code):
    text=(d/"run.log").read_text(errors="replace")
    logs=[d/"run.log",*d.glob("*.runs/*/runme.log")]
    fail=[]
    critical=set()
    for logfile in logs:
        for line in logfile.read_text(errors="replace").splitlines():
            if line.startswith("CRITICAL WARNING:"):
                critical.add(line[:240])
            if re.match(r"^(?:ERROR:|FATAL:|CRITICAL WARNING:.*(?:8-4445|12-4739|no valid object|cannot open|not found)|WARNING:.*(?:could not open \$readmem|ignored.*constraint))",line,re.I):
                fail.append(line[:350])
    if code!=0: fail.append(f"Vivado exit {code}")
    t=d/"timing.rpt"
    timing=t.read_text(errors="replace") if t.is_file() else ""
    if "All user specified timing constraints are met." not in timing:fail.append("no passing timing report")
    row=re.search(r"(?m)^\s*(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+\d+\s+\d+\s+(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+\d+\s+\d+",timing)
    if not row or min(map(float,row.groups()))<0:fail.append("missing or negative timing slack")
    if k=="menu4" and not all(f"MENU4_HP_CLOCK port={i} " in text for i in range(4)):fail.append("HP clock evidence missing")
    if k in ("n64","n64fast","n64animal") and not all(s in text.splitlines() for s in ("BOARD_SOURCE_SYNTH_PASS","BOARD_SOURCE_BITSTREAM_PASS")):fail.append("missing N64 stage evidence")
    if k=="n64fast":
        report=d/"implementation/village-timing.rpt"
        if not report.exists() or "All user specified timing constraints are met." not in report.read_text(errors="replace"):fail.append("village timing")
    if json.loads((d/"inputs.json").read_text())!=inputs(src):fail.append("source tree changed")
    bits=list(d.glob("*.bit"))
    if len(bits)!=1:fail.append("expected one bitstream")
    info=dict(target=k,exit=code,critical=sorted(critical),errors=fail[:12],passed=not fail)
    if row:info.update(wns_ns=float(row[1]),whs_ns=float(row[3]))
    if not fail:
        dst=d/(k+".pcap.bin")
        prepare(bits[0],dst)
        if dst.stat().st_size!=2083740:raise ValueError("unexpected PCAP payload length")
        info.update(bit=bits[0].name,sha256=sha(bits[0]),pcap_sha256=sha(dst))
        if k=="n64fast":
            prepare(d/"implementation/village.bit",d/"village.pcap.bin")
            info["village_sha256"]=sha(d/"village.pcap.bin")
    (d/"audit.json").write_text(json.dumps(info,indent=2))
    return info
