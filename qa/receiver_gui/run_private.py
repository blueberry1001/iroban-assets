"""Launch a private Xvfb and relay explicit XTest events from a local test script."""
import ctypes as C
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import time


xvfb, folder, scratch = (Path(s).resolve() for s in sys.argv[1:])
scratch.mkdir(parents=True,exist_ok=True)
library_copy=scratch/"library"
library_copy.mkdir(exist_ok=False)
# Never register the source folder; Blender may update its catalog file.
for entry in folder.iterdir():
    if entry.suffix == ".blend" or entry.name == "blender_assets.cats.txt":
        shutil.copy2(entry,library_copy/entry.name)
display=":137"
assert not Path("/tmp/.X11-unix/X137").exists()
auth=scratch/"Xauthority"
auth.touch(mode=0o600)
subprocess.run(["xauth","-f",str(auth)],input=f"add {display} MIT-MAGIC-COOKIE-1 {secrets.token_hex(16)}\n",text=True,capture_output=True,check=True)
instance=subprocess.Popen([str(xvfb),display,"-screen","0","1440x1000x24","-nolisten","tcp","-auth",str(auth)],stdout=subprocess.DEVNULL)
app=None
try:
    for _ in range(30):
        if Path("/tmp/.X11-unix/X137").exists(): break
        time.sleep(.15)
    os.environ.update(DISPLAY=display,XAUTHORITY=str(auth),BLENDER_USER_CONFIG=str(scratch/"config"),
                      XDG_CACHE_HOME=str(scratch/"cache"),TMPDIR=str(scratch/"temp"),LP_NUM_THREADS="2")
    for d in ("config","cache","temp"): (scratch/d).mkdir(exist_ok=True)
    app=subprocess.Popen(["blender","--factory-startup","--offline-mode","-t","2","-p","0","0","1440","1000",
                          "--python-exit-code","1","-P",str(Path(__file__).parent/"session.py"),"--",str(library_copy),str(scratch)])
    x=C.CDLL("libX11.so.6"); xt=C.CDLL("libXtst.so.6")
    x.XOpenDisplay.restype=C.c_void_p
    conn=C.c_void_p(x.XOpenDisplay(display.encode()))
    assert conn
    x.XStringToKeysym.argtypes=[C.c_char_p]
    x.XStringToKeysym.restype=C.c_ulong
    x.XKeysymToKeycode.argtypes=[C.c_void_p,C.c_ulong]
    x.XKeysymToKeycode.restype=C.c_uint
    def move(px,py):
        xt.XTestFakeMotionEvent(conn,0,int(px),int(py),0); x.XSync(conn,0)
    def button(down):
        xt.XTestFakeButtonEvent(conn,1,int(down),0);x.XSync(conn,0)
    def key(symbol,down):
        code=x.XKeysymToKeycode(conn,x.XStringToKeysym(symbol.encode()))
        assert code,symbol
        xt.XTestFakeKeyEvent(conn,code,int(down),0);x.XSync(conn,0)
    def click(px,py):
        move(px,py);button(True);time.sleep(.08);button(False)
    last=0
    while app.poll() is None and instance.poll() is None:
        if (scratch/"input.json").is_file():
            item=json.loads((scratch/"input.json").read_text())
            if item["seq"]>last:
                for event in item["events"]:
                    op=event[0]
                    if op=="drag":
                        _,sx,sy,dx,dy=event
                        move(sx,sy);time.sleep(.15);button(True);time.sleep(.19)
                        for i in range(1,31):
                            move(sx+(dx-sx)*i/30,sy+(dy-sy)*i/30);time.sleep(.035)
                        time.sleep(.35);button(False)
                    elif op=="hover": move(*event[1:])
                    elif op=="click": click(*event[1:])
                    elif op=="double": click(*event[1:]);time.sleep(.05);click(*event[1:])
                    elif op=="key":
                        for k in event[1:]:key(k,True)
                        for k in reversed(event[1:]):key(k,False)
                    elif op=="wait":time.sleep(event[1])
                    elif op=="screen":
                        assert Path(event[1]).name==event[1]
                        subprocess.run(["import","-window","root",str(scratch/event[1])],check=True,timeout=20)
                    else: raise ValueError(op)
                last=item["seq"]
                (scratch/"input-done").write_text(str(last))
        time.sleep(.12)
finally:
    if app and app.poll() is None:app.terminate();app.wait(timeout=10)
    instance.terminate();instance.wait()
