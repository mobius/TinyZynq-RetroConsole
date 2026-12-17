"""Logical input -> the fixed TinyZynq mailbox protocols."""
from pathlib import Path
from types import SimpleNamespace
import sys, time, math, json, os, re, copy, tempfile
ROOT=Path(__file__).resolve().parents[2]
NATIVE=ROOT/'platforms/native'
BRIDGE=ROOT/'shared/homebrew/tools/bridge'
for path in [BRIDGE,NATIVE/'quake9',NATIVE/'raven',NATIVE/'descent']:
    sys.path.insert(0,str(path))
import fps_io, raven_controls, flight
from windows_gamepad import WindowsPads
from importlib.util import spec_from_file_location, module_from_spec
spec=spec_from_file_location('pc_keys',ROOT/'platforms/pc88/source/tiny-zynq-pc88/host/keyboard.py')
pc=module_from_spec(spec)
spec.loader.exec_module(pc)
FPS={'doom':raven_controls.controls,'heretic':raven_controls.controls,'hexen':raven_controls.controls,
     'quake':fps_io.controls,'d1':flight.controls,'d2':flight.controls}
PC={'pc88','pc98'}
TITLES={'menu':'Orbit 主菜单','psx':'PlayStation','saturn':'Sega Saturn','n64':'Nintendo 64','nds':'Nintendo DS','md':'Mega Drive',
 'snes':'Super Nintendo','nes':'FC / NES','gba':'Game Boy Advance','gbc':'Game Boy Color',
 'cps1':'CPS-1 / 1.5','cps2':'CPS-2','cps3':'CPS-3','neo':'Neo Geo','pc88':'PC-88','pc98':'PC-98',
 'doom':'Doom / Freedoom','heretic':'Heretic','hexen':'Hexen','quake':'Quake','d1':'Descent','d2':'Descent II',
 'psp':'PSP / PlayStation Portable'}
ARCADE={'cps1','cps2','cps3','neo'}
# Fields: stable action, label, primary/alternate PC keys, Xbox tokens, legacy bit.
def layout(p):
    out={}
    def add(a,name,key='',pad='',bit=None):
        out[a]=(name,key.split()+['p:'+k for k in pad.split()],bit)
    def direction():
        for j,(a,n,k) in enumerate(zip(('up','down','left','right'),'上下左右','wsad')):
            add(a,n,k+' '+a,a,4+j)
    if p in PC:
        codes=dict(pc.KEYS)
        if p=='pc98':codes.update(f11=292,f12=293)
        for k in ['up','down','left','right','z','x','space','return','escape']+sorted(set(codes)-{'up','down','left','right','z','x','space','return','escape'}):
            pad={'z':'a','x':'b','space':'x','return':'start','escape':'back'}.get(k,k if k in ['up','down','left','right'] else '')
            add(k,k.upper(),k,pad,codes[k])
        if p=='pc88':
            add('f11','软驱 1','f11','lb')
            add('f12','软驱 2','f12','rb')
    elif p in FPS:
        for a,n in zip('wsad',['前进','后退','向左平移','向右平移']):add(a,n,a)
        for a,n in zip(('up','down','left','right'),('上','下','左','右')):add(a,'方向 '+n,a)
        for a,n in zip(('up','down','left','right'),'上下左右'):add('p:'+a,'十字键 '+n,'',a)
        add('mouse1','主操作 / 确认','mouse1','rt' if p in ('d1','d2') else '')
        if p not in ('d1','d2'):add('p:rt','主操作（仅游戏）','','rt')
        if p in ('d1','d2'):
            add('mouse3','副操作','mouse3 mouse2','lt')
            add('space','上升','space','y')
            add('shift_l','下降','shift_l shift_r','x')
            add('q','向左滚转','q','lb')
            add('e','向右滚转','e','rb')
            add('f4','配乐柔化','f4','ls')
            add('f3','驾驶舱','f3')
            add('f','照明','f','rs')
            add('1','选择 1','1')
            add('2','选择 2','2')
        else:
            add('space','跳跃 / 动作','space mouse2','a')
            add('p:lt','跳跃（仅游戏）','','lt')
            add('shift_l','跑步','shift_l shift_r','ls')
            add('q','上一项','q prev','lb')
            if p=='quake':
                add('e','下一项','e next','rb y')
                add('c','下潜','c','b')
                add('v','上浮','v','x')
            else:
                add('r','下一项','r next','rb')
                add('e','交互','e f','x')
                add('z','使用物品','z','b')
                add('bracketleft','上一道具','bracketleft')
                add('bracketright','下一道具','bracketright')
                add('v','向上','v')
                add('c','向下','c')
                add('p:rs','右摇杆按下','','rs')
        if p!='quake':add('tab','地图','tab','back')
        add('return','确认','return kp_enter','a' if p in ('d1','d2') else '')
        add('escape','菜单','escape','start')
        add('backspace','返回','backspace','b' if p in ('d1','d2') else '')
    else:
        direction()
        if p=='menu':
            add('ok','确认','return kp_enter j 1','a start',0)
            add('cancel','返回','escape backspace k','b back',8)
            return out
        if p=='nds':
            for action,name,key,button,bit in [
                    ('a','A','j','a',8),('b','B','k','b',0),
                    ('x','X','l','x',9),('y','Y','i','y',1),
                    ('l','L','q','lb',10),('r','R','e','rb',11),
                    ('start','Start','return kp_enter 1','start',3),
                    ('select','Select','backspace tab','back',2),
                    ('stylus','触控笔','space mouse1','rt',None)]:
                add(action,name,key,button,bit)
            return out
        if p=='psx':names='叉 圆 方 三角 L1 R1 L2 R2'
        elif p=='psp':names='叉 圆 方 三角 L R'
        elif p=='n64':names='A B C↓ Z L R X R2'
        elif p=='snes':names='B A Y X L R'
        elif p=='saturn':names='A B C Y X Z L R'
        elif p=='md':names='A B C X Y Z'
        elif p=='neo':names='A B C - D'
        elif p in ARCADE:names='P1 P2 P3 K2 K1 K3'
        elif p=='gba':names='A B - - L R'
        else:names='A B'
        for name,k,b,bit in zip(names.split(),'jkliuoqe','a b x y lb rb lt rt'.split(),[0,8,1,9,10,11,12,13]):
            if p in ARCADE:b={'y':'lb','lb':'y'}.get(b,b)
            if name!='-':add(k,name,({'i':'u','u':'i'}.get(k,k) if p=='md' else k),b,bit)
        add('start','Start','1 return kp_enter','start',3)
        if p!='saturn':add('select','投币' if p in ARCADE else 'Mode' if p=='md' else 'Select','tab','back',2)
    return out
def defaults(p):
    return dict(platform=p,bind={a:v[1] for a,v in layout(p).items()},turbo={},macros=[],
                deadzone=20 if p in FPS else 32,speed=100,invert=False,swap=False)
def caption(token):
    return {'return':'Enter','kp_enter':'Num Enter','space':'Space','escape':'Esc','backspace':'Back',
            'mouse1':'鼠标左','mouse2':'鼠标中','mouse3':'鼠标右','prev':'滚轮↑','next':'滚轮↓',
            'shift_l':'左 Shift','shift_r':'右 Shift','p:start':'Menu','p:back':'View'}.get(token,token.removeprefix('p:').upper())
def valid_token(p,k):
    return (type(k)==str and (p not in FPS or (k!='f1' and not k.startswith(('p:rx','p:ry'))))
            and re.fullmatch(r'(p:)?[a-z0-9_+-]{1,24}',k))
def validate(c):
    def need(ok):
        if not ok:raise ValueError('配置格式、按键或时长不合法')
    p=c['platform']
    need(p in TITLES and set(c)==set(defaults(p)))
    valid=layout(p)
    need(type(c['bind'])==dict and set(c['bind'])==set(valid))
    def token(k):return valid_token(p,k)
    for keys in c['bind'].values():need(type(keys)==list and len(keys)<=16 and all(token(k) for k in keys))
    need(type(c['turbo'])==dict)
    for a,hz in c['turbo'].items():need(a in valid and type(hz)==int and 2<=hz<=12)
    for k,lo,hi in [('deadzone',5,60),('speed',10,400)]:
        need(type(c[k])==int and lo<=c[k]<=hi)
    need(type(c['invert'])==bool and type(c['swap'])==bool)
    need(type(c['macros'])==list and len(c['macros'])<=32)
    triggers=set()
    for m in c['macros']:
        need(type(m['name'])==str and 0<len(m['name'])<=36 and token(m['key']) and m['key'] not in triggers)
        triggers.add(m['key'])
        need(type(m['repeat'])==int and 1<=m['repeat']<=20)
        need(type(m['steps'])==list and 1<=len(m['steps'])<=96)
        for ms,actions in m['steps']:
            need(type(ms)==int and 30<=ms<=5000 and type(actions)==list and len(actions)<=16 and all(a in valid for a in actions))
        need(sum(s[0] for s in m['steps'])*m['repeat']<=60000)
    return c
def save(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',dir=path.parent,delete=False) as f:
        json.dump(obj,f,indent=2,ensure_ascii=False)
        f.flush();os.fsync(f.fileno())
    os.replace(f.name,path)
def load(path):
    if path.stat().st_size>4*1024*1024:raise ValueError('文件太大')
    return json.loads(path.read_text(encoding='utf-8-sig'))
class Engine:
    def __init__(self,cfg):
        self.c=validate(cfg)
        self.p=cfg['platform']
        self.actions=layout(self.p)
        self.reset()
    def reset(self):
        self.macro=None
        self.prev=set()
        self.origins={}
        self.held_axes=set()
        self.cursor=[128.,96.]
        self.pen_time=None
        self.drag=False
    def point(self,x,y,drag=False):
        self.cursor[:]=max(0,min(255,x)),max(0,min(191,y))
        self.drag=drag
    def play(self,m,now):
        self.macro=m
        self.index=0
        self.until=now+m['steps'][0][0]/1000
    def sample(self,keys,axes,now):
        c=self.c
        raw=set(keys)
        dz=c['deadzone']/100
        xyru=[axes.get(k,0.) for k in ('ruxy' if c['swap'] else 'xyru')]
        if c['invert']:xyru[3]*=-1
        if self.p in FPS:
            # Undo the legacy fixed dead zone, then use the platform's normal axis curve.
            for j in (0,2):
                r=math.hypot(*xyru[j:j+2])
                scale=(.18+.82*(r-dz)/(1-dz))/r if r>dz else 0
                for z in (j,j+1):xyru[z]*=scale
        else:
            for v,d in zip(xyru,('left right','up down','rx- rx+','ry- ry+')):
                for direction,value in zip(d.split(),(-v,v)):
                    k='p:'+direction
                    if value>dz*(.78 if k in self.held_axes else 1):self.held_axes.add(k)
                    else:self.held_axes.discard(k)
            raw.update(self.held_axes)
        for m in c['macros']:
            if m['key'] in raw-self.prev:self.play(m,now)
        self.prev=raw.copy()
        raw.difference_update(m['key'] for m in c['macros'])
        active={a for a,ks in c['bind'].items() if raw.intersection(ks)}
        for a,hz in c['turbo'].items():
            if a not in active:self.origins.pop(a,None)
            elif int((now-self.origins.setdefault(a,now))*hz*2)%2:active.remove(a)
        if self.macro:
            steps=self.macro['steps']
            if now>=self.until:
                self.index+=1
                if self.index>=len(steps)*self.macro['repeat']:self.macro=None
                else:self.until=now+steps[self.index%len(steps)][0]/1000
            if self.macro:active.update(steps[self.index%len(steps)][1])
        for a,b in [('up','down'),('left','right')]+([('w','s'),('a','d')] if self.p in FPS else []):
            if a in active and b in active:active.difference_update((a,b))
        if self.p in FPS:
            pad=SimpleNamespace(buttons={a[2:] for a in active if a.startswith('p:')},axes=dict(zip('xyru',xyru)))
            # Preserve side effects specific to the engine's physical Xbox menu word.
            data=FPS[self.p](active,pad)
            upper=data[0]>>16
            if self.p not in ('d1','d2'):
                if 'z' in active or (self.p=='quake' and 'c' in active):upper|=1
            if self.p in ('d1','d2') and 'backspace' in active:upper|=1
            return active,('F',(upper<<16 | (data[0]&65535),*data[1:]))
        if self.p in PC:
            words=[0]*16
            for a in active:
                n=self.actions[a][2]
                if n is not None:words[n//32]|=1<<(n%32)
            mask=0
            if self.p=='pc88' and active.intersection(('f11','f12')):
                mask=(1024 if 'f11'in active else 2048)|(64 if 'left'in active else 128 if 'right'in active else 0)
            return active,('K',(mask,*words))
        if self.p=='nds':
            dt=0 if self.pen_time is None else min(.045,max(0,now-self.pen_time))
            self.pen_time=now
            dx,dy=xyru[2:]
            dist=math.hypot(dx,dy)
            if not self.drag and dist>dz:
                velocity=dt*220*c['speed']/100*((min(1,dist)-dz)/(1-dz))**1.45/dist
                self.point(self.cursor[0]+dx*velocity,self.cursor[1]+dy*velocity)
            mask=sum(1<<self.actions[a][2] for a in active if a!='stylus')
            if 'stylus' in active:
                x,y=map(round,self.cursor)
                mask|=0xd000|(x<<16)|(y<<24)
            return active,('D',(mask,))
        return active,('P',(sum(1<<self.actions[a][2] for a in active),))
