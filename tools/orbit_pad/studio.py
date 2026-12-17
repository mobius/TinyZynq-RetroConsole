"""Orbit Control / Windows. No keyboard hook or input injection."""
import tkinter as tk
from tkinter import ttk, simpledialog, messagebox, filedialog
import ctypes as C
import sys, traceback, os, json, time, copy
from pathlib import Path
from mappings import (Engine, ROOT, TITLES, FPS, PC, caption, defaults, load, save, validate,
                      WindowsPads, layout, valid_token)
from transport_link import Raw,Transport,PAUSE
sys.path.insert(0,str(ROOT/'tools'))
import board_config as boards
HOME=Path(os.environ['LOCALAPPDATA'])/'TinyZynq'/'Orbit'
HOME.mkdir(parents=True,exist_ok=True)
FILE=HOME/'profiles.json'
BG='#0c1120';SIDE='#111a2b';BOX='#162339';HI='#ff9862';TEAL='#65e4cc';TEXT='#eff3fa'
DIM='#a0b1cc';LINE='#2b3b54';LOW='#7287a5';RED='#ff7d84'
def font(size=10,bold=False):return ('Microsoft YaHei UI',size,'bold' if bold else 'normal')
def frame(w,c=None,**kw):return tk.Frame(w,bg=c or w['bg'],**kw)
def label(w,text='',color=TEXT,size=10,bold=False,**kw):
    return tk.Label(w,text=text,bg=w['bg'],fg=color,font=font(size,bold),anchor='w',**kw)
def button(w,text,fn,accent=False):
    return tk.Button(w,text=text,command=fn,font=font(10,True),bg=HI if accent else LINE,fg=BG if accent else TEXT,
        activebackground=TEAL,activeforeground=BG,relief='flat',bd=0,padx=12,pady=6,cursor='hand2',takefocus=0)
def left(w,x=0):w.pack(side='left',padx=x);return w
def right(w,x=0):w.pack(side='right',padx=x);return w
def bar(w,y=6):
    f=frame(w);f.pack(fill='x',pady=y);return f
def design(w):
    w.configure(bg=BG)
    s=ttk.Style(w);s.theme_use('clam')
    s.configure('Treeview',rowheight=36,fieldbackground=SIDE,background=SIDE,foreground=TEXT,
                font=font(),borderwidth=0,relief='flat')
    s.configure('Treeview.Heading',foreground=DIM,background=BOX,font=font(9,True),borderwidth=0,padding=7)
    s.map('Treeview',background=[('selected','#25445c')],foreground=[('selected',TEAL)])
    s.configure('Vertical.TScrollbar',troughcolor=SIDE,background=LINE,arrowcolor=DIM,borderwidth=0)
    s.configure('TCombobox',fieldbackground=BOX,background=LINE,foreground=TEXT,arrowcolor=HI,padding=5)
    s.map('TCombobox',fieldbackground=[('readonly',BOX)],foreground=[('readonly',TEXT)],
          selectbackground=[('readonly',BOX)],selectforeground=[('readonly',TEXT)])
    w.option_add('*TCombobox*Listbox.background',SIDE);w.option_add('*TCombobox*Listbox.foreground',TEXT)
    w.option_add('*TCombobox*Listbox.font',font())
def grid(w,cols):
    f=frame(w);f.pack(fill='both',expand=True)
    t=ttk.Treeview(f,columns=[str(j) for j in range(len(cols))],show='headings',selectmode='browse',height=4)
    for j,(name,width) in enumerate(cols):
        t.heading(str(j),text=name,anchor='w');t.column(str(j),width=width,minwidth=45)
    v=ttk.Scrollbar(f,command=t.yview);v.pack(side='right',fill='y')
    t.configure(yscrollcommand=v.set);t.pack(fill='both',expand=True)
    return t
def group(w,text):
    box=frame(w,BOX,padx=14,pady=11);box.pack(fill='x',pady=5)
    label(box,text,DIM,9,True).pack(anchor='w')
    return box
def checkbox(w,title,var,fn):
    return tk.Checkbutton(w,text=title,variable=var,command=fn,bg=w['bg'],fg=TEXT,
        selectcolor=LINE,activebackground=w['bg'],activeforeground=HI,font=font(9),takefocus=False)
def gamepad(c):
    c.delete('all')
    w,h=c.winfo_width(),c.winfo_height()
    scale=min(w/500,h/300)
    def xy(x,y):return (w/2+(x-250)*scale,h/2+(y-155)*scale)
    def pts(a):return [v for p in a for v in xy(*p)]
    for x in range(0,501,24):
        for y in range(0,301,24):
            a,b=xy(x,y);c.create_rectangle(a,b,a+1,b+1,fill='#243048',outline='')
    def poly(p,color):c.create_polygon(*pts(p),smooth=True,fill=color,outline='#46577a',width=1)
    for j in range(2):
        x=130+240*j
        for y,k in [(23,'t'),(49,'b')]:
            key='p:'+'lr'[j]+k
            c.create_rectangle(*pts([(x-36,y-10),(x+36,y+10)]),fill=LINE,outline=LOW,tags=('hit',key))
            c.create_text(*xy(x,y),text=caption(key),font=('Consolas',max(8,int(10*scale)),'bold'),fill=TEXT)
    half=[(250,70),(192,67),(128,53),(84,63),(61,107),(34,188),(34,257),(46,276),(72,278),(108,253),(142,216),(171,222),(225,220)]
    poly(half+[(500-x,y) for x,y in reversed(half[1:])],'#23314b')
    def circle(x,y,r,name='',key='',color=TEXT,bg='#101829'):
        c.create_oval(*pts([(x-r,y-r),(x+r,y+r)]),fill=bg,outline='#425471',width=2,
                      tags=('hit',key) if key else ())
        if name:c.create_text(*xy(x,y),text=name,font=('Consolas',max(8,int(scale*13)),'bold'),fill=color)
    for k,dx,dy,col in [('a',0,33,TEAL),('b',33,0,'#ff8782'),('y',0,-33,'#ffcc64'),('x',-33,0,'#79baff')]:
        circle(379+dx,117+dy,16,k.upper(),'p:'+k,col)
    for x,k,name in [(211,'back','−'),(289,'start','≡')]:circle(x,110,12,name,'p:'+k)
    circle(250,86,17,'//',color=HI)
    for dx,dy,k in [(0,-20,'up'),(0,20,'down'),(-20,0,'left'),(20,0,'right')]:
        x,y=190+dx,177+dy
        c.create_rectangle(*pts([(x-10,y-10),(x+10,y+10)]),fill='#101829',outline='#40526d',tags=('hit','p:'+k))
    for x,y,k in [(121,117,'ls'),(310,177,'rs')]:
        circle(x,y,34)
        c.create_oval(*pts([(x-22,y-22),(x+22,y+22)]),fill='#3e5374',outline=TEAL,width=2,tags=k)
        c.create_text(*xy(x,y),text=k.upper(),fill=TEXT,font=('Consolas',10,'bold'),tags=k)
    c.factor=scale;c.lastxy=[0,0,0,0]
    c.lastkeys=None
def animate(c,keys,axes):
    if not hasattr(c,'factor'):return
    if keys!=c.lastkeys:
        for i in c.find_withtag('hit'):
            k=c.gettags(i)[1]
            c.itemconfigure(i,fill='#ad542e' if k in keys else (LINE if k in ('p:lb','p:rb','p:rt','p:lt') else '#101829'))
        c.lastkeys=keys.copy()
    a=[axes.get(k,0) for k in 'xyru']
    for j,k in [(0,'ls'),(2,'rs')]:
        c.move(k,(a[j]-c.lastxy[j])*13*c.factor,(a[j+1]-c.lastxy[j+1])*13*c.factor)
        c.itemconfigure(c.find_withtag(k)[0],fill=HI if 'p:'+k in keys else '#3e5374')
    c.lastxy=a
def ds_area(c):
    w,h=c.winfo_width(),c.winfo_height()
    unit=max(.01,min((w-16)/256,(h-16)/192))
    return w/2-128*unit,h/2-96*unit,unit

def ds_grid(c):
    c.delete('all')
    x,y,s=ds_area(c)
    c.create_rectangle(x,y,x+256*s,y+192*s,outline='#4f9cae',fill='#0c1424',width=2)
    for i in range(1,8):
        c.create_line(x+i*32*s,y,x+i*32*s,y+192*s,fill=LINE)
    for i in range(1,6):
        c.create_line(x,y+i*32*s,x+256*s,y+i*32*s,fill=LINE)
    for i,j in [(0,0),(0,192),(256,0),(256,192)]:
        a=x+i*s;b=y+j*s
        c.create_line(a+(-11 if i else 11),b,a,b,a,b+(-11 if j else 11),width=2,fill=TEAL)
    if s>=1:
        c.create_text(x+12,y+9,text='LOWER LCD   /   256 × 192',font=('Consolas',10),anchor='nw',fill=LOW)
    c.create_oval(0,0,0,0,tags='pen',width=2)
    c.create_oval(0,0,0,0,tags='tip',outline='')

def ds_target(c,xy,down):
    x,y,s=ds_area(c)
    u,v=x+(round(xy[0])+.5)*s,y+(round(xy[1])+.5)*s
    radius=8 if down else 12
    c.coords('pen',u-radius,v-radius,u+radius,v+radius)
    c.coords('tip',u-2,v-2,u+2,v+2)
    c.itemconfig('pen',outline=HI if down else TEAL)
    c.itemconfig('tip',fill=HI if down else TEXT)

def bindings(c,a,pad):
    return ' / '.join(caption(x) for x in c['bind'][a] if x.startswith('p:')==pad) or '—'
def getsel(t):
    return t.selection()[0] if t.selection() else None
def keyname(e):
    k=e.keysym.lower()
    return {'shift_r':'shift_r','exclam':'1','at':'2','numbersign':'3','plus':'equal','underscore':'minus'}.get(k,k)
class Studio:
    def __init__(self,w,offline=False,dry=False,chip='xc7z010',test=False):
        self.w=w;self.chip=chip;self.dry=dry;self.test=test
        w.title('Orbit Control   ·   Tiny Zynq JTAG')
        w.geometry('%dx%d'%(min(1190,w.winfo_screenwidth()-40),min(774,w.winfo_screenheight()-90)))
        w.minsize(880,550)
        design(w)
        self.profiles={};self.name='menu';self.last_game=None;self.switch_held=False
        if not test and FILE.exists():
            try:
                db=load(FILE)
                self.profiles={k:validate(v) for k,v in db.items() if isinstance(k,str) and 0<len(k)<=40}
                for k in self.profiles:
                    if k in TITLES and self.profiles[k]['platform']!=k:raise ValueError(k)
            except Exception as e:
                messagebox.showerror('配置读取失败',str(e)+'\n请先备份或修复 '+str(FILE));raise
        self.engine=Engine(defaults('menu'))
        self.link=None;self.device=None;self.scan=self.stamp=0
        self.slot_name='自动选择';self.pads=WindowsPads();self.raw=Raw(w)
        self.keys=set();self.pad=set();self.until={};self.block=set()
        self.mx=self.my=self.dx=self.dy=0
        self.tab=-1;self.dialog=None;self.listener=None;self.focused=False
        self.record=None;self.automatic=not offline;self.suspended=False
        self.side=frame(w,SIDE,width=229);self.side.pack(side='left',fill='y');self.side.pack_propagate(False)
        brand=frame(self.side,SIDE,padx=17,pady=18);brand.pack(fill='x')
        left(label(brand,'///',HI,18,True));left(label(brand,' ORBIT',TEXT,17,True));left(label(brand,'   INPUT',DIM,9,True))
        label(self.side,'  配置库    /    PROFILES',LOW,9,True).pack(fill='x',padx=14,pady=(0,9))
        bottom=frame(self.side,SIDE,padx=12,pady=12);bottom.pack(fill='x',side='bottom')
        button(bottom,'＋  另存为游戏配置',self.clone).pack(fill='x')
        box=bar(bottom,4)
        left(button(box,'导入',self.import_));right(button(box,'导出',self.export))
        self.profilelist=tk.Listbox(self.side,bg=SIDE,fg=DIM,font=font(11),selectbackground='#284357',
          selectforeground=TEAL,highlightthickness=0,bd=0,activestyle='none',exportselection=False)
        self.profilelist.pack(fill='both',expand=True,padx=10)
        self.profilelist.bind('<<ListboxSelect>>',self.choose)
        main=frame(w,BG,padx=22,pady=12);main.pack(side='left',fill='both',expand=True)
        h=bar(main)
        self.title=left(label(h,'',TEXT,17,True))
        self.connect_btn=right(button(h,'连接',self.connect))
        self.status=right(label(h,'离线',DIM,10,True),10)
        self.nav=bar(main,7);self.buttons=[]
        for j,n in enumerate(['实时控制','按键映射','宏序列','摇杆与鼠标']):
            self.buttons.append(left(button(self.nav,n,lambda j=j:self.page(j)),2))
        right(button(self.nav,'停止  Ctrl+F8',self.panic))
        self.hint=label(main,'',DIM,9);self.hint.pack(fill='x',pady=(3,10))
        self.notice=label(main,'',TEAL,9);self.notice.pack(fill='x',side='bottom',pady=(9,0))
        self.body=frame(main);self.body.pack(fill='both',expand=True)
        self.list_profiles();self.page(0)
        w.bind('<KeyPress>',self.down);w.bind('<KeyRelease>',self.up)
        w.bind('<ButtonRelease>',lambda e:self.keys.discard('mouse'+str(e.num)))
        w.bind('<MouseWheel>',self.wheel)
        w.bind('<FocusOut>',lambda e:w.after_idle(self.blur))
        w.protocol('WM_DELETE_WINDOW',self.close)
        w.report_callback_exception=self.fail
        if not offline:self.connect()
        self.tick()
    def fail(self,t,v,tb):
        self.clear();self.automatic=False
        if self.link:self.link.stop()
        traceback.print_exception(t,v,tb);self.say('输入停止 · '+str(v))
    def say(self,s):self.notice.config(text=s)
    def list_profiles(self):
        self.names=list(TITLES)+[k for k in self.profiles if k not in TITLES]
        self.profilelist.delete(0,'end')
        for j,k in enumerate(self.names):
            self.profilelist.insert('end','  '+('%02d'%(j+1) if k in TITLES else ' +')+'   '+TITLES.get(k,k))
        i=self.names.index(self.name)
        self.profilelist.selection_set(i);self.profilelist.see(i)
    def choose(self,e=None):
        s=self.profilelist.curselection()
        if not s or self.name==self.names[s[0]]:return
        self.clear()
        self.name=self.names[s[0]]
        if self.name!='menu':self.last_game=self.name
        self.engine=Engine(self.profiles.get(self.name) or defaults(self.name))
        self.page(self.tab);self.w.focus_set()
    def persist(self):
        self.profiles[self.name]=validate(self.engine.c)
        if not self.test:save(FILE,self.profiles)
        self.say('已自动保存   ·   '+TITLES.get(self.name,self.name))
    def clone(self,config=None):
        self.clear()
        n=simpledialog.askstring('游戏专用配置','配置名称，例如「街霸 III · 六键」',parent=self.w)
        if not n:return
        n=n.strip()
        if not n or n in self.names or len(n)>32 or n in TITLES.values():return self.say('请使用 1–32 字的独立名称')
        self.name=n;self.engine=Engine(copy.deepcopy(config or self.engine.c))
        self.persist();self.list_profiles();self.page(0)
    def import_(self):
        self.clear()
        p=filedialog.askopenfilename(parent=self.w,filetypes=[('Orbit JSON','*.json')])
        if p:
            try:self.clone(validate(load(Path(p))))
            except Exception as e:messagebox.showerror('不能导入',str(e))
    def export(self):
        self.clear()
        p=filedialog.asksaveasfilename(parent=self.w,defaultextension='.json',filetypes=[('Orbit JSON','*.json')])
        if p:save(Path(p),self.engine.c)
    def connect(self):
        if self.link and self.link.thread.is_alive():
            self.automatic=False;self.clear();self.link.stop()
        elif not PAUSE.exists():
            self.automatic=True;self.suspended=False
            self.link=Transport(self.chip,self.dry);self.clear()
    def page(self,n):
        self.clear();self.tab=n
        for child in self.body.winfo_children():child.destroy()
        self.title.config(text=TITLES.get(self.name,self.name)[:18])
        for i,b in enumerate(self.buttons):b.configure(bg=TEAL if n==i else BOX,fg=BG if i==n else DIM)
        self.hint.config(text=['仅实时页聚焦时转发   ·   F1 捕获鼠标（原生 FPS）   ·   切页自动松键',
            '点击键鼠或 Xbox 列更改绑定，右键清空该列。编辑期间暂停转发。',
            '宏只输出当前方案的游戏动作。返回实时页后按触发键执行，失焦即停止。',
            '设置按当前方案独立保存。双摇杆模拟量用于原生 FPS，传统手柄输出数字方向。'][n])
        [self.live,self.mapping,self.macros,self.settings][n]()
        self.w.focus_set()
    def live(self):
        container=frame(self.body);container.pack(fill='both',expand=True)
        rtl=frame(container,SIDE,width=292,padx=13,pady=10)
        rtl.pack(side='right',fill='y');rtl.pack_propagate(False)
        label(rtl,'常用按键',TEXT,11,True).pack(fill='x')
        label(rtl,'动作     /     键鼠     /     Xbox',DIM,9).pack(fill='x',pady=(3,9))
        self.quick=tk.Listbox(rtl,font=font(10),bg=SIDE,fg=TEXT,relief='flat',bd=0,highlightthickness=0,activestyle='none',selectmode='multiple',exportselection=False)
        self.quick.pack(fill='both',expand=True)
        self.quick.bind('<Button-1>',lambda e:'break')
        self.quick.bind('<Key>',lambda e:None)
        self.quick.bind('<FocusIn>',lambda e:self.w.focus_set())
        for a,(name,_,_) in self.engine.actions.items():
            keys=[bindings(self.engine.c,a,pad).split(' / ')[0] for pad in (False,True)]
            self.quick.insert('end',f'{name}    ·    {keys[0]}    ·    {keys[1]}')
        f=frame(container,SIDE,padx=15,pady=10);f.pack(fill='both',expand=True,padx=(0,12))
        self.padlabel=label(f,'XINPUT',TEAL,10,True);self.padlabel.pack(fill='x')
        self.ct=label(f,'',DIM,9);self.ct.pack(side='bottom',fill='x',pady=6)
        self.actions=label(f,'',HI,12,True);self.actions.pack(side='bottom',fill='x')
        self.meter=label(f,'',DIM,9);self.meter.pack(side='bottom',fill='x',pady=6)
        self.padview=tk.Canvas(f,bg=SIDE,highlightthickness=0,bd=0,width=10,height=10)
        self.padview.pack(fill='both',expand=True)
        if self.engine.p=='nds':
            self.padview.bind('<Configure>',lambda e:ds_grid(self.padview))
            self.padview.bind('<ButtonPress>',self.ds_press)
            self.padview.bind('<B1-Motion>',self.ds_motion)
            self.padview.bind('<ButtonRelease-1>',self.ds_release)
            self.padview.configure(cursor='crosshair')
            self.hint.config(text='下屏触控区   ·   鼠标左键点按或拖动   ·   右摇杆移动，RT 落笔')
        else:
            self.padview.bind('<Configure>',lambda e:gamepad(self.padview))
            self.padview.bind('<ButtonPress>',self.mouse)
        self.oldacts=None
        self.say('Ctrl+F2  在菜单与上次游戏配置间切换   ·   仅切换按键，不重启游戏')
    def mapping(self):
        top=bar(self.body)
        left(button(top,'恢复当前默认',self.restore))
        if self.name not in TITLES:left(button(top,'删除游戏配置',self.remove_profile),5)
        self.listen=right(label(top,'单击连发列切换频率',HI,9))
        self.listen.bind('<ButtonPress>',lambda e:self.capture_token('mouse'+str(e.num)))
        self.table=grid(self.body,[('动作',135),('键盘 / 鼠标',200),('Xbox',138),('连发',70)])
        self.table.bind('<Button-1>',self.bind_click)
        self.table.bind('<Button-3>',self.bind_click)
        self.table.bind('<FocusIn>',lambda e:self.w.focus_set())
        self.table.tag_configure('warn',foreground=HI)
        self.fill()
    def remove_profile(self):
        if self.name in TITLES or not messagebox.askyesno('删除配置','确认删除这份自定义配置？'):return
        self.profiles.pop(self.name)
        self.name=self.engine.p;self.engine=Engine(self.profiles.get(self.name) or defaults(self.name))
        self.list_profiles();self.persist();self.page(1)
    def restore(self):
        if messagebox.askyesno('恢复默认','将重置此方案的映射和摇杆设置。保留已有宏。'):
            c=defaults(self.engine.p);c['macros']=self.engine.c['macros']
            self.engine=Engine(c);self.persist();self.page(1)
    def fill(self):
        c=self.engine.c
        conflicts=set()
        used=set(m['key'] for m in c['macros'])
        for ks in c['bind'].values():
            conflicts.update(used.intersection(ks));used.update(ks)
        for a,(name,_,_) in self.engine.actions.items():
            speed=c['turbo'].get(a)
            values=(name,bindings(c,a,False),bindings(c,a,True),str(speed)+' Hz' if speed else '关闭')
            kw=dict(values=values,tags=('warn',) if conflicts.intersection(c['bind'][a]) else ())
            if self.table.exists(a):self.table.item(a,**kw)
            else:self.table.insert('','end',a,**kw)
        if conflicts:self.say('橙色行有共用键   ·   '+' / '.join(map(caption,sorted(conflicts)))+'   ·   宏触发优先')
        else:self.say('Shift + 单击可追加备用绑定   ·   右键清空   ·   Ctrl+F8 取消监听')
    def bind_click(self,e):
        t=self.table;a=t.identify_row(e.y);col=t.identify_column(e.x)
        if not a or col in ('','#1'):return
        self.listener=None;self.listen.configure(text='单击连发列切换频率')
        t.selection_set(a);self.w.focus_set()
        if col=='#4':
            turbo=self.engine.c['turbo']
            speed={0:4,4:6,6:8,8:10,10:12}.get(turbo.get(a,0))
            if speed and e.num!=3:turbo[a]=speed
            else:turbo.pop(a,None)
            self.persist();self.fill();return 'break'
        pad=col=='#3'
        def apply(k):
            bind=self.engine.c['bind']
            ks=bind[a] if k and e.state&1 else [v for v in bind[a] if v.startswith('p:')!=pad]
            if k and k not in ks and len(ks)<16:ks.append(k)
            bind[a]=ks
            self.listen.configure(text='单击连发列切换频率');self.persist();self.fill()
        if e.num==3:apply(None)
        else:
            self.listen.configure(text='请按 Xbox 按键或推动右摇杆' if pad else '请按键或在此处单击鼠标')
            self.listener=(pad,apply)
        return 'break'
    def capture_token(self,k):
        if not self.listener:return
        typ,fn=self.listener
        if typ is not None and typ!=k.startswith('p:'):return
        if k=='f1' and self.engine.p in FPS:return self.say('F1 已用于捕获鼠标')
        if not valid_token(self.engine.p,k):return self.say('此键位不可用。原生 FPS 右摇杆保留给视角。')
        self.listener=None
        fn(k)
    def settings(self):
        c=self.engine.c
        f=group(self.body,'输入曲线')
        self.sliders=[]
        for k,name,a,b in [('deadzone','摇杆死区  %',5,60),('speed','触控笔速度  %' if self.engine.p=='nds' else '鼠标速度  %',10,400)]:
            row=bar(f)
            left(label(row,name,TEXT,10),5)
            v=tk.IntVar(value=c[k])
            self.sliders.append(v)
            s=tk.Scale(row,orient='horizontal',from_=a,to=b,variable=v,bg=BOX,fg=TEAL,
                troughcolor=BG,highlightthickness=0,activebackground=HI,bd=0)
            s.pack(fill='x',expand=True,padx=12)
            def change(_,v=v,k=k):c[k]=v.get();self.persist()
            s.bind('<ButtonRelease-1>',change)
            s.bind('<KeyRelease>',change)
        opts=bar(f)
        for k,name in [('invert','反转垂直视角'),('swap','交换左右摇杆')]:
            v=tk.BooleanVar(value=c[k]);self.sliders.append(v)
            def toggle(k=k,v=v):c[k]=v.get();self.persist()
            left(checkbox(opts,name,v,toggle),6)
        f=group(self.body,'控制器选择')
        row=bar(f)
        left(label(row,'开发板',DIM),4)
        self.boardvar=tk.StringVar(value=next(k for k in boards.IDS if self.chip==boards.device(k)))
        bd=left(ttk.Combobox(row,state='readonly',width=9,values=boards.IDS,textvariable=self.boardvar))
        def select_board(e):
            b=self.boardvar.get()
            if boards.device(b)==self.chip:return
            if self.link and self.link.thread.is_alive():
                self.boardvar.set(next(k for k in boards.IDS if self.chip==boards.device(k)))
                self.say('先断开 JTAG，再选择另一块板卡。');return
            self.chip=boards.device(b)
            self.say(self.chip.upper()+' · 点击重新连接，芯片型号不符会拒绝写入')
        bd.bind('<<ComboboxSelected>>',select_board)
        left(label(row,'更换前请先断开连接',DIM,9),9)
        self.slot=tk.StringVar(value=self.slot_name)
        sel=ttk.Combobox(f,state='readonly',values=['自动选择']+['XInput '+str(j+1) for j in range(4)],textvariable=self.slot)
        sel.pack(fill='x',pady=8)
        def device(e):
            self.slot_name=self.slot.get();self.device=None;self.scan=0
        sel.bind('<<ComboboxSelected>>',device)
        self.say('映射和宏保存在本机   ·   '+str(FILE))
    def macros(self):
        top=bar(self.body)
        left(button(top,'＋ 新建宏',lambda:self.edit_macro(None),True))
        self.recbtn=left(button(top,'录制按键',self.record_toggle),6)
        left(button(top,'编辑',self.edit_selected))
        right(button(top,'删除',self.del_macro))
        self.macgrid=grid(self.body,[('宏名称',195),('触发键',140),('步骤',70),('重复',70),('总时长',85)])
        for j,m in enumerate(self.engine.c['macros']):
            self.macgrid.insert('','end',str(j),values=(m['name'],caption(m['key']),len(m['steps']),m['repeat'],str(sum(s[0] for s in m['steps'])*m['repeat'])+' ms'))
        self.macgrid.bind('<Double-1>',lambda e:self.edit_selected())
        self.macgrid.bind('<FocusIn>',lambda e:self.w.focus_set())
        self.say('按录制后输入动作，再点结束。每步 30–5000 ms，最多 96 步，合计不超过 60 秒。')
    def record_toggle(self):
        if self.record is None:
            self.w.focus_set()
            self.record=[];self.recbtn.config(text='结束录制',bg=HI,fg=BG)
            self.started=time.monotonic()
            self.lastrec=[];self.recstamp=self.started
            self.say('正在录制游戏动作，Ctrl+F8 取消。鼠标移动和模拟量不录制。')
        else:
            self.record_change([],time.monotonic())
            steps=self.record
            self.record=None;self.recbtn.config(text='录制按键',bg=LINE,fg=TEXT)
            if steps:self.edit_macro(None,steps)
            else:self.say('没有录到游戏动作')
    def record_change(self,actions,now):
        if actions==self.lastrec:return
        if (self.record or self.lastrec) and len(self.record)<96:
            self.record.append([max(30,min(5000,round((now-self.recstamp)*1000))),self.lastrec[:16]])
        self.lastrec=actions;self.recstamp=now
        self.say('已录制 %d 步    ·   '%len(self.record)+' + '.join(actions))
    def edit_selected(self):
        k=getsel(self.macgrid)
        if k is not None:self.edit_macro(int(k))
    def del_macro(self):
        k=getsel(self.macgrid)
        if k is not None and messagebox.askyesno('删除宏','确认删除选中的宏？'):
            self.engine.c['macros'].pop(int(k));self.persist();self.page(2)
    def edit_macro(self,index,steps=None):
        self.clear()
        c=self.engine.c
        ms=c['macros']
        m=copy.deepcopy(ms[index]) if index is not None else dict(name='组合 '+str(len(ms)+1),key='',repeat=1,steps=steps or [])
        win=tk.Toplevel(self.w,bg=BG);self.dialog=win;win.title('Orbit  /  宏编辑')
        win.transient(self.w);win.minsize(700,440);win.geometry('820x560');win.grab_set()
        def close():
            self.listener=None;self.dialog=None;win.destroy();self.page(2)
        win.protocol('WM_DELETE_WINDOW',close)
        p=frame(win,BG,padx=15,pady=12);p.pack(fill='both',expand=True)
        row=bar(p)
        name=left(tk.Entry(row,font=font(),width=21));name.insert(0,m['name'])
        left(label(row,'重复次数'),6);repeat=left(tk.Spinbox(row,from_=1,to=20,width=4,font=font()))
        repeat.delete(0,'end');repeat.insert(0,m['repeat'])
        def got(k):
            m['key']=k;trigger.config(text='触发   '+caption(k))
        def start():
            trigger.config(text='请按键盘或 Xbox');self.listener=(None,got);win.focus_set()
        trigger=right(button(row,'触发   '+(caption(m['key']) or '未设置'),start))
        win.bind('<KeyPress>',lambda e:self.capture_token(keyname(e)) if self.listener else None)
        bottom=frame(p);bottom.pack(side='bottom',fill='x',pady=(10,0))
        def store():
            try:
                m.update(name=name.get().strip(),repeat=int(repeat.get()))
                if not m['key'] or not m['steps'] or not any(s[1] for s in m['steps']):raise ValueError('请设置触发键并至少添加一步动作')
                data=copy.deepcopy(c)
                if index is None:data['macros'].append(m)
                else:data['macros'][index]=m
                if any(v['key']==m['key'] for j,v in enumerate(ms) if j!=index):raise ValueError('触发键已经用于其他宏')
                validate(data)
                if any(m['key'] in ks for ks in c['bind'].values()) and not messagebox.askyesno('触发键已绑定','使用此触发键将优先执行宏，继续吗？',parent=win):return
                self.engine=Engine(data);self.persist();close()
            except (ValueError,TypeError) as ex:messagebox.showerror('检查宏步骤',str(ex),parent=win)
        right(button(bottom,'保存宏',store,True));right(button(bottom,'取消',close),6)
        left(label(bottom,'多选即组合键，留空为松开等待。',DIM,9))
        panel=frame(p,BOX,padx=10,pady=6);panel.pack(side='right',fill='y',padx=(10,0))
        label(panel,'选择动作  ·  可多选',TEAL).pack(anchor='w')
        keys=list(self.engine.actions)
        lb=tk.Listbox(panel,selectmode='multiple',exportselection=False,font=font(),bg=SIDE,fg=TEXT,selectbackground='#27516b',width=23,height=5,highlightthickness=0)
        lb.pack(fill='both',expand=True,pady=6)
        for a in keys:lb.insert('end',self.engine.actions[a][0])
        row=bar(panel);left(label(row,'毫秒'),5)
        duration=left(tk.Spinbox(row,from_=30,to=5000,increment=10,width=7,font=font()))
        duration.delete(0,'end');duration.insert(0,'90')
        table=grid(p,[('步骤',35),('按键组合',205),('毫秒',48)])
        def show(sel=None):
            table.delete(*table.get_children())
            for j,(dt,acts) in enumerate(m['steps']):
                table.insert('','end',str(j),values=(j+1,' + '.join(self.engine.actions[a][0] for a in acts) or '松开',dt))
            if sel is not None:table.selection_set(str(sel));table.see(str(sel))
        def select(e):
            s=getsel(table)
            if s is None:return
            dt,acts=m['steps'][int(s)]
            lb.selection_clear(0,'end')
            for a in acts:lb.selection_set(keys.index(a))
            duration.delete(0,'end');duration.insert(0,dt)
        table.bind('<<TreeviewSelect>>',select)
        def step(what):
            a=m['steps'];s=getsel(table)
            if what!='add' and s is None:return
            j=int(s or 0)
            if what=='del':a.pop(j);show();return
            if what in (-1,1):
                if 0<=j+what<len(a):a[j+what],a[j]=a[j],a[j+what];show(j+what)
                return
            try:dt=int(duration.get());assert 30<=dt<=5000
            except (ValueError,AssertionError):return messagebox.showerror('时长','每步 30–5000 毫秒',parent=win)
            item=[dt,[keys[k] for k in lb.curselection()]]
            if what=='add':a.append(item);show(len(a)-1)
            else:a[j]=item;show(j)
        row=bar(panel);left(button(row,'追加',lambda:step('add'),True));right(button(row,'替换',lambda:step('replace')))
        row=bar(panel);left(button(row,'↑',lambda:step(-1)));left(button(row,'↓',lambda:step(1)),3);right(button(row,'删除',lambda:step('del')))
        show()
    def capture(self,on):
        self.raw.locked=on
        self.raw.dx=self.raw.dy=0
        if self.tab==0 and hasattr(self,'padview') and self.padview.winfo_exists():
            self.padview.config(cursor='none' if on else 'hand2' if self.engine.p in FPS else '')
    def clear(self):
        self.engine.reset();self.keys.clear();self.until.clear()
        self.dx=self.dy=0
        self.block=set(self.pad);self.listener=None;self.record=None
        self.capture(False)
        if self.link:self.link.submit(('P',(0,)),urgent=True)
    def panic(self):
        self.clear()
        if self.tab in (1,2):self.page(self.tab)
        self.say('已停止全部宏并松开按键')
    def current_focus(self):
        try:return self.w.focus_displayof()
        except (KeyError,tk.TclError):return None
    def blur(self):
        if self.current_focus() is None:
            self.switch_held=False
            self.clear()
            if self.tab==1:self.listen.configure(text='已取消监听')
            if self.tab==2:self.recbtn.configure(text='录制按键',bg=LINE,fg=TEXT)
    def press(self,k):
        if k not in self.keys:self.until[k]=time.monotonic()+.048
        self.keys.add(k)
    def down(self,e):
        k=keyname(e)
        if k=='f8' and e.state&4:self.panic();return 'break'
        if self.listener:self.capture_token(k);return 'break'
        if self.tab==0 and k=='f2' and e.state&4:
            if self.switch_held:return 'break'
            self.switch_held=True
            if self.name!='menu':self.last_game=self.name
            target=self.last_game if self.name=='menu' else 'menu'
            if target in self.names:
                i=self.names.index(target)
                self.profilelist.selection_clear(0,'end')
                self.profilelist.selection_set(i);self.profilelist.see(i)
                self.choose()
            else:self.say('请先从左侧选择一个游戏配置')
            return 'break'
        if self.tab==0 or self.record is not None:
            if k=='f1' and self.engine.p in FPS and self.tab==0:
                if k not in self.keys:self.capture(not self.raw.locked)
            if k=='escape':self.capture(False)
            self.press(k)
            return 'break'
    def up(self,e):
        if keyname(e)=='f2':self.switch_held=False
        self.keys.discard(keyname(e))
    def mouse(self,e):
        if self.engine.p in FPS and not self.raw.locked and e.num==1:self.capture(True);self.w.focus_set()
        else:self.press('mouse'+str(e.num))
    def ds_press(self,e):
        if e.num!=1:return self.mouse(e)
        ox,oy,s=ds_area(self.padview)
        if not (ox<=e.x<ox+256*s and oy<=e.y<oy+192*s):return
        self.w.focus_set()
        self.engine.point(int((e.x-ox)/s),int((e.y-oy)/s),True)
        self.press('mouse1')
    def ds_motion(self,e):
        if self.engine.drag and 'mouse1' in self.keys:
            ox,oy,s=ds_area(self.padview)
            self.engine.point(int((e.x-ox)/s),int((e.y-oy)/s),True)
    def ds_release(self,e):
        self.ds_motion(e)
        self.engine.drag=False
        self.keys.discard('mouse1')
    def wheel(self,e):
        k='prev' if e.delta>0 else 'next'
        if self.listener:self.capture_token(k);return 'break'
        if self.raw.locked:self.until[k]=time.monotonic()+.06
    def tick(self):
        now=time.monotonic();w=self.w
        focus=self.current_focus()
        focused=bool(focus and focus.winfo_toplevel()==w and w.state() in ('normal','zoomed'))
        if self.focused and not focused:self.blur()
        self.focused=focused
        if self.device is None and now>=self.scan:
            self.device=next((d for d in self.pads.enumerate() if d.backend=='xinput' and
                (self.slot_name=='自动选择' or d.name==self.slot_name.replace('XInput ','XInput 手柄 '))),None)
            self.scan=now+1
        state=self.pads.read(self.device) if self.device else None
        if not state and self.device:
            self.device=None;self.clear()
        axes=state.axes if state else {}
        pad={'p:'+k for k in state.buttons} if state else set()
        extra={'p:'+s+('+' if axes.get(a,0)>0 else '-') for a,s in [('r','rx'),('u','ry')] if abs(axes.get(a,0))>.65}
        if self.listener and focus:
            fresh=(pad if self.engine.p in FPS else pad|extra)-self.pad
            if fresh:self.capture_token(sorted(fresh)[0])
        if not focused or (self.tab!=0 and self.record is None):self.block=pad.copy()
        self.block.intersection_update(pad)
        if focused:
            for k in pad-self.pad:self.until[k]=now+.048
        self.pad=pad|extra
        self.until={k:v for k,v in self.until.items() if v>now}
        held=(self.keys|set(self.until)|pad)-self.block
        if self.raw.locked and focused:
            view=self.padview
            C.windll.user32.SetCursorPos(view.winfo_rootx()+view.winfo_width()//2,view.winfo_rooty()+view.winfo_height()//2)
            c=self.engine.c
            self.dx+=self.raw.dx*c['speed']/100;self.dy+=self.raw.dy*c['speed']/100*(-1 if c['invert'] else 1)
            self.mx+=int(self.dx);self.my+=int(self.dy);self.dx-=int(self.dx);self.dy-=int(self.dy)
            self.raw.dx=self.raw.dy=0
        if self.record is not None and focused:
            self.record_change(sorted(a for a,ks in self.engine.c['bind'].items() if held.intersection(ks)),now)
            if len(self.record)>=96 or now-self.started>=59:self.record_toggle()
        output=focused and self.tab==0 and not self.dialog
        if output:acts,data=self.engine.sample(held,axes,now)
        else:acts,data=set(),('P',(0,))
        if self.link and self.link.ready:
            self.link.submit(data,self.mx,self.my)
        if now-self.stamp>.045:
            self.stamp=now
            if self.tab==0:
                if self.engine.p=='nds':
                    ds_target(self.padview,self.engine.cursor,'stylus' in acts)
                else:animate(self.padview,pad,axes)
                self.padlabel.config(text=(self.device.name+'   /   Xbox' if state else 'Xbox 未连接    /    可使用键鼠'))
                if self.engine.p=='nds':
                    x,y=map(round,self.engine.cursor)
                    self.meter.config(text='下屏   X %03d    Y %03d    /    %s'%(x,y,'落笔' if 'stylus' in acts else '悬停'))
                else:self.meter.config(text='   '.join(f'{k} {axes.get(a,0):+.2f}' for k,a in zip(('LX','LY','RX','RY'),'xyru')))
                if self.oldacts!=acts:
                    self.oldacts=acts.copy()
                    self.quick.selection_clear(0,'end')
                    for n,k in enumerate(self.engine.actions):
                        if k in acts:self.quick.selection_set(n)
                    self.actions.config(text='  +  '.join(self.engine.actions[k][0] for k in sorted(acts)) or '等待输入')
                msg='失焦已松键' if not output else '鼠标已锁定  ·  F1 释放' if self.raw.locked else '点击手柄捕获鼠标' if self.engine.p in FPS else '实时按键监视'
                m=self.engine.macro
                if m:msg='宏  /  '+m['name']+'    '+str(self.engine.index+1)+' 步'
                value=' '.join('%08X'%v for v in data[1][1:] if v) if data[0]=='K' else ('%08X'%data[1][0])
                self.ct.config(text=msg+'     '+data[0]+'   '+(value[:26] or '00000000'))
            link=self.link
            if link:
                alive=link.thread.is_alive()
                if PAUSE.exists() and self.automatic:self.suspended=True
                if not alive and self.suspended and not PAUSE.exists() and self.automatic:self.connect()
                self.connect_btn.config(text='断开' if alive else '重新连接')
                msg='XSDB  /  %.1f ms    %d ACK'%(link.ms,link.acks) if link.ready else link.status[:26]
                self.status.config(text=self.chip.upper()+'    '+msg,fg=TEAL if link.ready else HI)
                if not alive and link.status!='已断开':self.say('连接不可用   ·   '+link.status)
        w.after(7,self.tick)
    def close(self):
        self.clear();self.raw.close()
        if self.link:self.link.stop()
        self.w.withdraw()
        def finish():
            if self.link and self.link.thread.is_alive():self.w.after(60,finish)
            else:self.w.destroy()
        finish()

def main():
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('--offline',action='store_true')
    p.add_argument('--profile',choices=TITLES,default='menu')
    p.add_argument('--last-game',choices=[p for p in TITLES if p!='menu'])
    p.add_argument('--board',choices=boards.IDS,default=boards.DEFAULT)
    args=p.parse_args()
    w=tk.Tk()
    app=Studio(w,offline=args.offline,chip=boards.device(args.board))
    if args.last_game:app.last_game=args.last_game
    if args.profile!='menu':
        app.profilelist.selection_clear(0,'end')
        app.profilelist.selection_set(app.names.index(args.profile));app.choose()
    w.mainloop()
if __name__=='__main__':
    sys.stdout=sys.stderr=(HOME/'studio.log').open('a',encoding='utf8',buffering=1)
    try:main()
    except Exception:
        traceback.print_exc()
        messagebox.showerror('Orbit Control','启动失败。请查看 '+str(HOME/'studio.log'))
