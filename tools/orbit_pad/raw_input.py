import ctypes as C
from ctypes import wintypes as W
from mappings import BRIDGE as bridge
from contextlib import contextmanager
@contextmanager
def own_input(_):
    kernel=C.WinDLL('kernel32',use_last_error=True)
    kernel.CreateMutexW.argtypes=[C.c_void_p,W.BOOL,W.LPCWSTR]
    kernel.CreateMutexW.restype=W.HANDLE
    kernel.CloseHandle.argtypes=[W.HANDLE]
    handles=[]
    try:
        if (bridge.parents[1]/'build/input.pause').exists():raise RuntimeError('JTAG paused')
        for name in ['TinyZynqMulticoreInput','TinyZynqPs1Controller','TinyZynqPsxPlGpuController']:
            C.set_last_error(0)
            h=kernel.CreateMutexW(None,False,'Local\\'+name)
            err=C.get_last_error()
            if not h: raise C.WinError(err)
            handles.append(h)
            if err==183:raise RuntimeError('JTAG occupied')
        yield
    finally:
        for h in handles:kernel.CloseHandle(h)
user=C.WinDLL('user32',use_last_error=True)
com=C.WinDLL('comctl32',use_last_error=True)
ptr=C.c_void_p
subproc=C.WINFUNCTYPE(C.c_ssize_t,ptr,W.UINT,W.WPARAM,W.LPARAM,C.c_size_t,C.c_size_t)
com.DefSubclassProc.argtypes=[ptr,W.UINT,W.WPARAM,W.LPARAM]
com.DefSubclassProc.restype=C.c_ssize_t
com.SetWindowSubclass.argtypes=[ptr,subproc,C.c_size_t,C.c_size_t]
com.RemoveWindowSubclass.argtypes=[ptr,subproc,C.c_size_t]
user.GetRawInputData.argtypes=[ptr,W.UINT,ptr,ptr,W.UINT]
user.GetRawInputData.restype=W.UINT
class RID(C.Structure):
    _fields_=[('page',W.WORD),('usage',W.WORD),('flags',W.DWORD),('hwnd',ptr)]
class Raw:
    def __init__(self,root):
        self.dx=self.dy=0
        self.hwnd=root.winfo_id()
        self.hdr=8+2*C.sizeof(ptr)
        self.buf=C.create_string_buffer(128)
        self.cb=subproc(self.receive)
        self.locked=False
        if not com.SetWindowSubclass(self.hwnd,self.cb,1,0):raise C.WinError()
        device=RID(1,2,0,self.hwnd)
        if not user.RegisterRawInputDevices(C.byref(device),1,C.sizeof(device)):raise C.WinError()
    def receive(self,h,msg,w,l,s,u):
        if msg==255 and self.locked:
            n=W.UINT(128)
            read=user.GetRawInputData(l,0x10000003,self.buf,C.byref(n),self.hdr)
            if self.hdr+20<=read<=128 and not C.c_ushort.from_buffer(self.buf,self.hdr).value&1:
                self.dx+=C.c_int32.from_buffer(self.buf,self.hdr+12).value
                self.dy+=C.c_int32.from_buffer(self.buf,self.hdr+16).value
        return com.DefSubclassProc(h,msg,w,l)
    def close(self):
        com.RemoveWindowSubclass(self.hwnd,self.cb,1)
