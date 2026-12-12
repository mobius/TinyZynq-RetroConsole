"""Compile Tiny Zynq production targets from source in a new, local output directory."""
import argparse, concurrent.futures, json, os, shutil, subprocess, sys, time
from pathlib import Path
from audit_pl import TARGETS, inputs, inspect

root=Path(__file__).resolve().parents[1]
def source(k,override):
    if k.startswith("saturn"):k="saturn"
    if override:return override.resolve()/k
    if k=="n64animal":return root/"platforms/n64/production-animal"
    if k=="n64fast":return root/"platforms/n64/production-fast"
    return root/"shared/multicore/production/menu4" if k=="menu4" else root/"platforms"/k/"production"

def build(k,args):
    src=source(k,args.sources)
    records=inputs(src)
    if args.check:
        print(f"INPUTS {k} {len(records)}",flush=True)
        return True
    d=args.parent.resolve()/k
    if d.is_relative_to(src) or src.is_relative_to(d):raise ValueError("build and source overlap")
    d.mkdir(parents=True,exist_ok=False)
    (d/"inputs.json").write_text(json.dumps(records,indent=2))
    print("START",k,d,flush=True)
    start=time.time()
    env=os.environ.copy()
    for name in ("APPDATA","LOCALAPPDATA","XILINX_LOCAL_USER_DATA","TEMP","TMP","HOME"):
        dest=d/("local_"+name)
        dest.mkdir()
        env[name]=dest.as_posix()
    env["TZ_PYTHON"]=sys.executable
    # Short paths for Vivado IP. Only the enumerated inputs are staged.
    for rel in records:
        f=d/"input"/rel
        f.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(src/rel,f)
    if inputs(d/"input")!=records:raise RuntimeError("copy verification failed")
    with (d/"run.log").open("wb") as log:
        n64=k in ("n64","n64fast","n64animal")
        for phase in (["rsp","create-block-design","synth-board","implement-board"] if n64 else [""]):
            cmd=[args.vivado,"-mode","batch","-source",str(d/"input/build.tcl")]
            if k.startswith("saturn"):cmd+=["-tclargs",k]
            if phase:cmd+=["-log",phase+".log","-journal",phase+".jou","-tclargs",phase]
            rc=subprocess.run(cmd,cwd=d,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
            if rc:break
        if n64 and rc==0:
            shutil.copyfile(d/"implementation/full-rebuilt.bit",d/(k+".bit"))
            shutil.copyfile(d/"implementation/implementation-timing.rpt",d/"timing.rpt")
    result=inspect(k,src,d,rc)
    result["elapsed"]=round(time.time()-start)
    (d/"result.json").write_text(json.dumps(result,indent=2))
    print("PASS" if result["passed"] else "FAIL", k,result.get("pcap_sha256",""),result["errors"][:2],flush=True)
    return result["passed"]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("targets",nargs="+",choices=TARGETS+["pc98","all"])
    p.add_argument("--parent",type=Path,help="New output root on local NTFS, e.g. D:/tz/run1")
    p.add_argument("--sources",type=Path,help="Optional flat export with one subfolder per target")
    p.add_argument("--jobs",type=int,choices=[1,2],default=1)
    p.add_argument("--vivado",default=shutil.which("vivado.bat"))
    p.add_argument("--check",action="store_true",help="Validate source inventory only")
    args=p.parse_args()
    if not args.check and not(args.vivado and args.parent):p.error("specify --vivado and --parent")
    keys=TARGETS if "all" in args.targets else list(dict.fromkeys("pc88" if x=="pc98" else x for x in args.targets))
    if not args.check:
        for k in keys:
            if (args.parent/k).exists():p.error("refusing to reuse "+str(args.parent/k))
    failures=[]
    with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
        work={pool.submit(build,k,args):k for k in keys}
        for f in concurrent.futures.as_completed(work):
            try:
                if not f.result():failures.append(work[f])
            except Exception as exc:
                print("FAIL",work[f],exc,flush=True)
                failures.append(work[f])
    if failures:raise SystemExit("Failed: "+", ".join(failures))
if __name__=="__main__":main()
