"""Build from pinned submodules in a fresh Linux directory. Never deploy."""
import argparse, hashlib, json, os, shutil, subprocess, tempfile, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
MC = 'tiny-zynq-multicore'
AR = 'tiny-zynq-cps'
HOME = dict(megadrive='md', gba='gba', gbc='gbc', nes='nes', snes='snes')
ARCADE = ['cps1','cps15','cps2','cps3','neogeo']
TARGETS = [*HOME,*ARCADE,'n64','menu','pc88','pc98','psx','saturn','sms']
P = argparse.ArgumentParser(description=__doc__)
P.add_argument('targets', nargs='*', help=', '.join(TARGETS))
P.add_argument('--cache', type=Path, help='Optional archive of upstream git repositories')
P.add_argument('--offline',action='store_true')
P.add_argument('--n64-upstream',type=Path,help='Also verify the 75 MHz N64 core against this local Git repository')
P.add_argument('--keep-work',action='store_true',help='Keep temporary Linux tree for diagnostics')
P.add_argument('--out',type=Path,default=ROOT/'out'/time.strftime('%Y%m%d-%H%M%S'))
args=P.parse_args()
targets=list(dict.fromkeys(args.targets or TARGETS))
if set(targets)-set(TARGETS): P.error('unknown target')
out=args.out.resolve()
out.mkdir(parents=True,exist_ok=False)
deps=json.loads((ROOT/'tools/deps.json').read_text(encoding='utf-8-sig'))
scratch=None if args.keep_work else tempfile.TemporaryDirectory(prefix='retro-')
work=Path(scratch.name if scratch else tempfile.mkdtemp(prefix='retro-'))
print('Workspace:',work,flush=True)
results={}
def run(cwd,*cmd):
    print('+',cwd,*cmd,file=log,flush=True)
    subprocess.run(cmd,cwd=cwd,stdout=log,stderr=subprocess.STDOUT,check=True)
def git(path,*cmd):
    return subprocess.check_output(['git','-C',path,*cmd],text=True).strip()
def merge():
    selected={'platforms/'+t for t in targets}
    selected.add('shared/multicore')
    if set(targets)&{'menu',*ARCADE}:selected.add('shared/arcade')
    if set(targets)&{'pc88','pc98','saturn'}:selected.add('platforms/psx')
    for row in git(ROOT,'ls-tree','-r',revision,'shared','platforms').splitlines():
        if not row.startswith('160000 '): continue
        _,_,pin,name=row.split()
        mod=ROOT/name
        if name not in selected: continue
        with tempfile.TemporaryDirectory() as tmp:
            pack=Path(tmp)/'src.tar'
            run(mod,'git','archive','-o',pack,pin,'source')
            run(tmp,'tar','-xf',pack)
            for f in (Path(tmp)/'source').rglob('*'):
                if f.is_symlink(): raise ValueError(str(f))
                if not f.is_file(): continue
                dest=work/f.relative_to(Path(tmp)/'source')
                if dest.exists() and dest.read_bytes()!=f.read_bytes(): raise ValueError('different source '+str(dest))
                dest.parent.mkdir(exist_ok=True,parents=True)
                f.replace(dest)
loaded=set()
def dep(key):
    if key in loaded:return
    rel,url,sha=deps[key]
    dest=work/rel
    cache=args.cache/rel if args.cache else None
    if cache and (cache/'.git').exists(): url=str(cache.resolve())
    elif args.offline: raise FileNotFoundError('dependency '+rel)
    if dest.exists() and any(dest.iterdir()):
        dest.rename(work/('snapshot-'+key))
    dest.mkdir(parents=True,exist_ok=True)
    if key=='jtcores' and not url.startswith('https:'):
        src='cores/cps15/hdl/jtcps15_sound.v'
        (dest/src).parent.mkdir(parents=True,exist_ok=True)
        (dest/src).write_bytes(subprocess.check_output(['git','-C',url,'show',sha+':'+src]))
        loaded.add(key)
        return
    run(dest,'git','init','-q')
    run(dest,'git','-c','http.lowSpeedLimit=512','-c','http.lowSpeedTime=60','fetch','--depth=1','--no-tags',url,sha)
    run(dest,'git','checkout','-q','--detach',sha)
    if git(dest,'rev-parse','HEAD')!=sha: raise ValueError(key)
    loaded.add(key)
def bash(d,s):
    run(work/d,'bash','-euo','pipefail','-c',s)
def arm(d,name,*files):
    run(work/d/'linux','arm-linux-gnueabihf-gcc','-static','-O2','-mcpu=cortex-a9','-mfpu=neon',*files,'-lm','-o',output/name)
def build(t):
    if t in HOME:
        for part in ['session','rom-load']:
            n=HOME[t]+'-'+part
            arm(MC,n,n+'.c')
    elif t in ARCADE:
        n='neogeo-session' if t=='neogeo' else 'cps-session'
        arm(AR,n,n+'.c')
        zipfiles=['arcade_zip.c','arcade_inflate.c']
        if t=='neogeo':
            arm(AR,'neogeo-db','neogeo-db.c','neogeo_database.c',*zipfiles)
        elif t=='cps3': bash('tiny-zynq-cps3','bash host/test_scene_palette.sh')
        else: arm(AR,'arcade-mra-assemble','arcade-mra-assemble.c',*zipfiles)
    elif t=='menu':
        dep('cui')
        opts=['-DTINYZYNQ_MENU_'+x+'=ON' for x in '720P CCW GBC ARCADE CPS3 PC88 PC98 SATURN N64'.split()]
        run(work/MC,'cmake','-S','.','-B','build/menu','-DCMAKE_TOOLCHAIN_FILE='+str(work/MC/'linux/arm-toolchain.cmake'),'-DTINYZYNQ_BOARD_UI=ON','-DTINYZYNQ_APP_ROOT=/mnt/sd/tinyzynq-multicore/revisions/arcade-development',*opts)
        bash(MC,'cmake --build build/menu -j4')
    elif t=='pc88':
        dep(t)
        bash('tiny-zynq-pc88','bash host/build-arm.sh')
    elif t=='pc98':
        dep(t)
        dep('soundtouch')
        bash('tiny-zynq-pc98','bash host/build.sh arm')
    elif t=='saturn':
        dep(t)
        dep('soundtouch')
        bash('tiny-zynq-saturn','SATURN_NATIVE_VDP1=1 SATURN_ARM_DYNAREC=1 SATURN_PCM_STRETCH=1 bash host/build_arm_bench.sh')
    elif t=='psx':
        for k in ['psx','chdr','common','pico']:dep(k)
        bash('tiny-zynq-ps1','bash build-core.sh arm')
        bash('tiny-zynq-psx-pl-gpu','bash build-live.sh')
        run(work/'tiny-zynq-psx-pl-gpu',*'arm-linux-gnueabihf-gcc -Os -static -nostdlib -marm -mcpu=cortex-a9 -mfpu=neon -mfloat-abi=hard -ffunction-sections -fdata-sections -Wl,--gc-sections -s -I../tiny-zynq-ps1/upstream -I../tiny-zynq-ps1/upstream/deps/libretro-common/include hw-backend.c'.split(),
            ROOT/'tools/pixel-entry.c','-o',output/'pixel-check')
    elif t=='sms':
        dep('sms')
        bash('tiny-zynq-sms','python3 host/prepare.py')
    elif t=='n64':
        bash('kiroween-n64','sh scripts/build-75mhz-session-helpers.sh')
        if args.n64_upstream:
            run(work/'kiroween-n64','python3','scripts/build_75mhz_core.py','--upstream',args.n64_upstream.resolve())
    else: raise ValueError(t)
    if t=='cps15': dep('jtcores')
    if t in [*HOME,*ARCADE] and t!='cps3':
        run(work/(MC if t in HOME else AR),'bash',ROOT/'tools/verify-rtl.sh',t)
    products={
        'menu':[MC+'/build/menu/tinyzynq-menu'],
        'psx':['tiny-zynq-psx-pl-gpu/build/psx-pl-arm'],
        'pc88':['tiny-zynq-pc88/build/pc88-session'],
        'pc98':['tiny-zynq-pc98/build/pc98-arm'],
        'n64':['kiroween-n64/build/arm-75mhz-session'],
        'sms':['tiny-zynq-sms/build/selftest.mem'],
        'saturn':['tiny-zynq-saturn/build/arm-bench-hybrid-dynarec'],
    }
    if args.n64_upstream:
        products['n64'].append('kiroween-n64/build/arm-75mhz-core')
    for rel in products.get(t,[]):
        src=work/rel
        if src.is_dir(): shutil.copytree(src,output/src.name,ignore=shutil.ignore_patterns('frontend-objects'))
        else: shutil.copy2(src,output)
    files={str(f.relative_to(output)):hashlib.sha256(f.read_bytes()).hexdigest()
           for f in output.rglob('*') if f.is_file()}
    if not files: raise RuntimeError('no artifact')
    if t!='sms':
        found=False
        for name in files:
            with (output/name).open('rb') as f: head=f.read(20)
            if head[:4]!=b'\x7fELF': continue
            if head[4:6]!=b'\x01\x01' or head[18:20]!=b'\x28\0':
                raise RuntimeError('not ARM32 little endian: '+name)
            found=True
        if not found: raise RuntimeError('no ARM ELF')
    (output/'sha256.json').write_text(json.dumps(files,indent=2))
revision=git(ROOT,'rev-parse','HEAD')
(out/'commit.txt').write_text(revision+'\n')
(out/'build.json').write_text(json.dumps(dict(commit=revision,targets=targets,
    n64_core=bool(args.n64_upstream and 'n64' in targets),dependencies=deps,
    tools={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in
           [Path(__file__),ROOT/'tools/verify-rtl.sh',ROOT/'tools/deps.json',ROOT/'tools/pixel-entry.c']}),indent=2))
with (out/'source.log').open('w') as log:
    merge()
for t in targets:
    output=out/t
    output.mkdir()
    with (out/(t+'.log')).open('w') as log:
        try:
            build(t)
            results[t]='PASS'
        except Exception as e:
            results[t]='FAIL '+str(e)
        print(t,results[t],flush=True)
        (out/'results.json').write_text(json.dumps(results,indent=2))
print('Logs:',out)
raise SystemExit(any(x!='PASS' for x in results.values()))
