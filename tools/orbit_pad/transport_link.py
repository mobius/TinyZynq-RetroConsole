"""Single XSDB writer. Acknowledge releases before changing protocol."""
import os, queue, subprocess, threading, time
from pathlib import Path
from contextlib import ExitStack
from mappings import BRIDGE, fps_io
from raw_input import Raw,own_input
PAUSE=BRIDGE.parents[1]/'build/input.pause'
HERE=Path(__file__).resolve().parent
def wire(stream,data):
    mode,w=data
    return mode+' '+(stream.packet(w) if mode=='F' else ' '.join('%08X'%x for x in w))
class Transport:
    def __init__(self,chip,dry=False):
        self.chip=chip
        self.dry=dry
        self.status='正在连接'
        self.ready=False
        self.stopping=False
        self.last=None
        self.stream=fps_io.Stream()
        self.acks=0
        self.ms=0
        self.lock=threading.Condition()
        self.thread=threading.Thread(target=self.worker,daemon=True)
        self.thread.start()
    def stop(self):
        with self.lock:
            self.stopping=True
            self.lock.notify_all()
    def submit(self,data,x=0,y=0,urgent=False):
        with self.lock:
            if urgent:self.release=True
            self.latest=(data,x,y)
            self.pulse=time.monotonic()
            self.lock.notify_all()
    def worker(self):
        self.release=False
        self.latest=(('P',(0,)),0,0)
        self.pulse=time.monotonic()
        try:
            # The Store Python LocalAppData path can be invisible to the XSDB child process.
            runtime=HERE/'runtime'
            runtime.mkdir(exist_ok=True)
            with ExitStack() as stack:
                if not self.dry:stack.enter_context(own_input('orbit'))
                p=subprocess.Popen([os.environ.get('RETRO_XSDB',r'D:\AMDDesignTools\2025.2\Vivado\bin\xsdb.bat'),
                    str(HERE/'input.tcl'),self.chip],cwd=str(runtime),
                    stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,text=True,errors='replace',bufsize=1,
                    creationflags=subprocess.CREATE_NO_WINDOW,env=dict(os.environ,ORBIT_TEST=str(int(self.dry))))
                q=queue.Queue()
                def reader():
                    for line in p.stdout:q.put(line.strip())
                    q.put(None)
                threading.Thread(target=reader,daemon=True).start()
                def wait(want,timeout):
                    end=time.monotonic()+timeout
                    err=[]
                    while time.monotonic()<end:
                        try:s=q.get(timeout=.1)
                        except queue.Empty:continue
                        if s==want:return
                        if s is None:break
                        if s:err.append(s)
                    raise RuntimeError(' · '.join(err[:2])[:140] or 'XSDB 超时或已断开')
                def send(value):
                    d,x,y=value
                    self.stream.x=x
                    self.stream.y=y
                    start=time.monotonic()
                    p.stdin.write(wire(self.stream,d)+'\n');p.stdin.flush()
                    wait('ACK',1.5)
                    self.ms=.85*self.ms+.15*(time.monotonic()-start)*1000 if self.acks else (time.monotonic()-start)*1000
                    self.acks+=1
                neutral=(('P',(0,)),0,0)
                try:
                    wait('READY',25)
                    send(neutral)
                    self.ready=True;self.status='已连接'
                    last=None;sent=0
                    while not self.stopping and (self.dry or not PAUSE.exists()):
                        with self.lock:
                            now=time.monotonic()
                            value=neutral if self.release or now-self.pulse>.24 else self.latest
                            self.release=False
                            if value==last and now-sent<(.051 if value[0][0]=='F' else .35):
                                self.lock.wait(.012)
                                continue
                        send(value)
                        last=value;sent=now
                    self.status='已断开'
                finally:
                    self.ready=False
                    if p.poll() is None:
                        try:p.stdin.write('QUIT\n');p.stdin.flush();p.wait(4)
                        except (OSError,subprocess.TimeoutExpired):p.kill()
                    p.stdout.close();p.stdin.close()
        except Exception as exc:
            self.ready=False
            self.status=str(exc)[:150] or '连接失败'
