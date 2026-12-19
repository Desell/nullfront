# Assembles locked shell (+ optional additive nose extras) with props, plus views. Units m; rear wall y=0, nose y=L.
import json,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from gen_cockpit_shell import build_shell
from gen_cockpit_props import build_props
def build(p,extras=None,props=True):
    L,Wd,Ht=p['L'],p['W'],p['H']; r=lambda v:int(v*100)
    mats={'floor':[.05,.05,.06],'dash':[.3,.32,.34],'ped':[.2,.22,.24],'seat':[.3,.15,.07],'frame':[.18,.2,.21],'glass':[.2,.15,.35],'roof':[.12,.14,.15],'hull':[.22,.24,.26],'screen':[.1,1,.5,2.5],'hazard':[.7,.55,0],'dark':[.03,.035,.04],'lamp':[.9,.95,1,6],'red':[.8,.05,.03,1]}
    O=build_shell(p,extras); parts,inst=build_props(p) if props else ({},[])
    ort=lambda pos,rot,res,sc:{"ortho":sc,"pos":pos,"rot":rot,"res":res}
    iso=lambda **k:dict({"fov":30,"pos":[-7,L+6,5.5],"look":[0,L/2,1.2],"rot":[0,0,0],"res":[960,540]},**k)
    V={"top":dict(ort([0,L/2,6],[0,0,-90],[r(L),r(Wd)],L),hide_tags=["roof"]),
       "side":dict(ort([-8,L/2,Ht/2],[90,0,-90],[r(L),r(Ht)],L),hide_tags=["portwall"]),
       "front":ort([0,L+8,Ht/2],[90,0,180],[r(Wd),r(Ht)],Wd),
       "rear":dict(ort([0,-8,Ht/2],[90,0,0],[r(Wd),r(Ht)],Wd),hide_tags=["rear"]),
       "iso":iso(hide_tags=["roof","portwall"]),"iso_structure_only":iso(hide_layers=["prop"]),"iso_props_only":iso(hide_layers=["structure"])}
    return {"object":"cockpit (blueprint)","materials":mats,"objects":O,"parts":parts,"instances":inst,"views":V,"light_pos":[0,L/2,4],"light":300,"anchors":{i['name']:i['anchor'] for i in inst}}
