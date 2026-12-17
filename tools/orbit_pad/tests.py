"""Run with python -B tests.py [--gui] [--xsdb]. No physical JTAG access."""
from mappings import *
from types import SimpleNamespace as NS
def test():
    for p in TITLES:
        cfg=defaults(p);e=Engine(cfg)
        active,(proto,w)=e.sample(set(),{},0)
        assert not active and not any(w)
        for k,v in cfg['bind'].items():
            for token in v:
                assert k in Engine(cfg).sample({token},{},1)[0],(p,k,token)
        assert not any(e.sample(set(),{},2)[1][1])
    for p,k,n in [('saturn','u',10),('snes','k',8),('n64','i',9),('md','u',9),('cps3','a',6),('menu','escape',8),('neo','tab',2),('psx','j',0),('psp','j',0),('psp','p:a',0),('psp','p:lb',10),('gba','o',11)]:
        assert Engine(defaults(p)).sample({k},{},.1)[1]==('P',(1<<n,))
    e=Engine(defaults('nds'))
    for key,mask in [('k',1),('i',2),('backspace',4),('return',8),('w',16),('s',32),('a',64),('d',128),
                     ('j',256),('l',512),('q',1024),('e',2048),('p:a',256),('p:b',1),('p:x',512),('p:y',2)]:
        assert e.sample({key},{},1)[1]==('D',(mask,))
    for x,y,word in [(0,0,0xd000),(255,191,0xbfffd000),(128,96,0x6080d000)]:
        e.point(x,y)
        for button in ('mouse1','space','p:rt'):
            assert e.sample({button,'j','w'},{},1)[1]==('D',(word|0x110,))
        assert e.sample(set(),{},1)[1]==('D',(0,))
    for i in range(100):e.sample(set(),{'r':1,'u':-1},1+i*.03)
    assert e.cursor==[255,0]
    e.reset()
    assert e.cursor==[128,96] and not e.drag
    for p in ARCADE:
        assert Engine(defaults(p)).sample({'p:y'},{},1)[1]==('P',(1024,))
    for p in FPS:
        e=Engine(defaults(p))
        for btn in ['up','down','left','right','start','a','b','x','y','lb','rb','lt','rt','ls','rs','back']:
            actual=e.sample({'p:'+btn},{},1)[1][1]
            expected=FPS[p](set(),NS(buttons={btn},axes={}))
            assert actual==expected,(p,btn,actual,expected)
        for k in ['mouse1','shift_l','w','d','q','space','return','escape','up']:
            assert e.sample({k},{},1)[1][1]==FPS[p]({k}) or k not in e.actions,(p,k)
        assert e.sample(set(),{'x':.12,'u':-.1},1)[1][1][1:]==(0,0)
    assert Engine(defaults('pc98')).sample({'z'},{},1)[1][1][4]==1<<26
    c=defaults('saturn')
    c['turbo']={'j':5}
    c['macros']=[{'name':'test','steps':[[60,['k','l']],[70,[]]],'key':'f6','repeat':2}]
    e=Engine(c)
    for t,expected in [(0,259),(.07,1),(.15,258),(.23,1),(.32,0)]:
        assert e.sample({'j','f6'},{},t)[1][1][0]==expected,t
    e.reset();assert not e.sample(set(),{},.33)[0]
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'组合测试.json'
        save(path,c)
        assert validate(load(path))==c
        alt=copy.deepcopy(c)
        alt['macros'].append(copy.deepcopy(c['macros'][0]))
        try:validate(alt)
        except ValueError:pass
        else:raise AssertionError('duplicate triggers')
        assert not Engine(defaults('psx')).sample({'w','s','left','d'},{},1)[0]
        for p in FPS:
            cfg=defaults(p)
            cfg['swap']=True
            cfg['invert']=True
            assert Engine(cfg).sample(set(),{'y':1},0)[1][1][2]==fps_io.pair(0,32767)
        assert Engine(defaults('pc88')).sample({'f11','right'},{},1)[1][1][0]==1152
    c['macros'][0]['repeat']=999
    try:validate(c)
    except ValueError:pass
    else:raise AssertionError('invalid repeat')
    print('PASS',len(TITLES),'profiles, bindings, neutral, axes, timed macros and turbo')
def gui():
    from studio import Studio,tk
    w=tk.Tk()
    app=Studio(w,offline=True,test=True)
    w.update()
    for n in [1,2,3,0]:
        app.page(n);w.update()
    app.page(1);w.update()
    t=app.table
    box=t.bbox('ok','#2')
    app.bind_click(NS(x=box[0]+5,y=box[1]+5,num=1,state=0))
    app.capture_token('v')
    assert app.engine.c['bind']['ok']==['p:a','p:start','v']
    app.page(2);app.edit_macro(None);w.update();app.dialog.destroy();app.dialog=None
    app.page(0);w.update()
    app.last_game='saturn'
    for name in ('saturn','menu'):
        ev=NS(keysym='F2',state=4)
        app.down(ev);app.down(ev);app.up(ev);w.update()
        assert app.name==name
    app.page(2);app.record_toggle()
    app.record_change(['ok'],app.started+.1)
    app.record_change([],app.started+.2)
    assert app.record==[[100,['ok']]]
    app.panic();assert app.record is None
    app.page(0);w.update()
    w.geometry('930x600');w.update()
    app.profilelist.selection_clear(0,'end')
    app.profilelist.selection_set(app.names.index('nds'));app.choose();w.update()
    from studio import ds_area
    x,y,s=ds_area(app.padview)
    app.ds_press(NS(x=x+128.5*s,y=y+96.5*s,num=1))
    assert app.engine.sample(app.keys,{},0)[1]==('D',(0x6080d000,))
    app.ds_motion(NS(x=x+257*s,y=y+195*s));assert app.engine.cursor==[255,191]
    app.ds_release(NS(x=x+257*s,y=y+195*s));assert not app.engine.drag
    app.clear();assert app.engine.sample(app.keys,{},1)[1]==('D',(0,))
    for n in [1,2,3,0]:app.page(n);w.update()
    app.close();print('PASS GUI, configuration and macro editor')
def link():
    from transport_link import Transport
    b=Transport('xc7z010',True)
    try:
        start=time.monotonic()
        while not b.ready and b.thread.is_alive() and time.monotonic()-start<28:time.sleep(.1)
        assert b.ready,b.status
        for p in ['psx','pc88','quake','nds','menu']:
            before=b.acks
            b.submit(Engine(defaults(p)).sample({'j','w','space'},{},1)[1])
            end=time.monotonic()+2
            while b.acks==before and time.monotonic()<end:time.sleep(.01)
            assert b.acks>before,b.status
        print('PASS XSDB offline handshake, all 4 protocols')
    finally:b.stop();b.thread.join(5)
if __name__=='__main__':
    test()
    if '--gui' in sys.argv:gui()
    if '--xsdb' in sys.argv:link()
