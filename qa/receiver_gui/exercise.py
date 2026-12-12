"""Drive the isolated test UI started by run_private.py; uses no Blender operators to drop assets.

python exercise.py SCRATCH full|cue|fan|leaf
The controlled display is 1440x1000. Asset/field pixel positions are from the
Japanese 4.3.2 layout used in the saved screenshots. Each search must show a
single matching asset before the physical mouse press begins.
"""
import json
import sys
import time
from pathlib import Path

scratch=Path(sys.argv[1]).resolve()
mode=sys.argv[2]
assert mode in {"full","cue","fan","leaf"}
def eventually(test, seconds=45):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        if (scratch/"failure.json").exists():
            raise RuntimeError((scratch/"failure.json").read_text())
        if test(): return
        time.sleep(.1)
    raise TimeoutError("Timed out waiting for the receiver GUI")
def state():
    return json.loads((scratch/"telemetry.json").read_text())
def send(channel,message):
    path=scratch/(channel+".json")
    seq=json.loads(path.read_text())["seq"]+1 if path.exists() else 1
    temp=path.with_suffix(".tmp")
    temp.write_text(json.dumps({"seq":seq,**message},ensure_ascii=False))
    temp.replace(path)
    if channel=="input":
        eventually(lambda:(scratch/"input-done").is_file() and (scratch/"input-done").read_text()==str(seq))
    else:
        eventually(lambda: state()["seq"]==seq)
def req(action,**options):
    send("request",{"action":action,**options})
def ui(*events):
    send("input",{"events":events})
def drop(text,target,label):
    req("filter",name=text)
    eventually(lambda:state()["filtered"] and len(state()["filtered"])==1 and text in state()["filtered"][0])
    x,y=state()["screen_targets"][target]
    asset=state()["filtered"][0]
    def received():
        data=state()["objects"]
        if target=="cube":
            return asset in data["Receiver cube"]["materials"]
        return asset in data
    for attempt in range(2):
        ui(["screen",label+"-browser.png"],["click",735,108],["wait",.25],
           ["drag",735,108,x,y],["wait",1.4])
        try:
            eventually(received,12)
            break
        except TimeoutError:
            if attempt==1: raise
    if target!="cube":
        eventually(lambda:state()["active"]==asset)
    req("snapshot",label=label)
    return x,y
eventually(lambda:(scratch/"telemetry.json").is_file())
if mode=="leaf":
    drop("配置用 06 葉のパッチ","flower","leaf-drop")
    req("props",page="MODIFIER")
    ui(["wait",.8],["screen","leaf-controls.png"],["double",1342,506],["key","Control_L","a"],
       ["key","0"],["key","period"],["key","0"],["key","4"],["key","Return"],["wait",1],
       ["screen","leaf-single.png"])
    eventually(lambda: abs(state()["objects"][state()["active"]]["modifier_inputs"]["密度"]-.04)<1e-5)
    req("snapshot",label="leaf-density-0.04")
if mode=="full":
    drop("配置用 01 花形ノブ","flower","knob-drop")
    req("props",page="MODIFIER")
    ui(["wait",1],["screen","knob-before.png"],["double",1342,558],["key","Control_L","a"],
       ["key","1"],["key","2"],["key","Return"],["wait",1.1],["screen","knob-after.png"])
    req("snapshot",label="knob-edit")
if mode in {"full","cue"}:
    cue_name=sys.argv[3] if len(sys.argv)>3 else "光キュー 横切るスポット"
    drop(cue_name,"cue","cue-drop")
if mode in {"full","fan"}:
    x,y=drop("配置用 05 扇の集中線","fan","fan-flat-drop")
    req("overlays",enabled=False)
    ui(["hover",x,y],["wait",1.2],["screen","floor-before.png"],["key","g"],["key","z"],
       ["key","0"],["key","period"],["key","0"],["key","1"],["key","Return"],
       ["wait",1.3],["screen","floor-lifted.png"])
    req("snapshot",label="fan-raised-0.01")
    req("overlays",enabled=True)
if mode=="full":
    drop("照明ハンドル 01 朝刷り","handle","rig-drop")
    x,y=drop("02 山吹","cube","material-drop")
    ui(["click",x,y],["wait",.8])
    req("props",page="MATERIAL")
    ui(["wait",1],["screen","material-before.png"],["double",1363,738],["key","Control_L","a"],
       ["key","0"],["key","period"],["key","6"],["key","Return"],["wait",1],["screen","material-after.png"])
    req("snapshot",label="material-edit")
req("save")
eventually(lambda:(scratch/"receiver.blend").is_file())
# Close the isolated window after its saved file is ready.
request=scratch/"request.json"
seq=json.loads(request.read_text())["seq"]+1
temp=request.with_suffix(".tmp")
temp.write_text(json.dumps({"seq":seq,"action":"exit"}))
temp.replace(request)
