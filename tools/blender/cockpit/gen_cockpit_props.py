# PROPS ONLY (separate reusable parts) placed at named anchors. Positions in params (blueprint-measured). Not approved by Michael yet (dash question open).

def B(pos,size,mat,region,rot=None,**k):
    o={"type":"box","pos":pos,"size":size,"mat":mat,"region":region}
    if rot: o["rot"]=rot
    o.update({a:b for a,b in k.items() if a in("bevel","bevel_seg","taper","subsurf","verts")})
    return o
def C(a,b,r,mat,region,verts=14): return {"type":"cyl","from":a,"to":b,"r":r,"mat":mat,"region":region,"verts":verts}
def SEG(p,q,th,dep,mat,region,bevel=.02):
    """Box from p=(x,z) to q=(x,z) in the XZ plane at depth y given by caller via B pos; thickness th, depth dep."""
    import math
    dx,dz=q[0]-p[0],q[1]-p[1]; L=math.hypot(dx,dz); ang=-math.degrees(math.atan2(dz,dx))
    return {"type":"box","pos":[(p[0]+q[0])/2,0.0,(p[1]+q[1])/2],"size":[L+th*.6,dep,th],"rot":[0,ang,0],"mat":mat,"region":region,"bevel":bevel}
def at_y(o,y):
    o["pos"]=[o["pos"][0],y,o["pos"][2]]; return o
def seat_part():
    """FORM-REFINED crew seat: bevelled/tapered forms, softer silhouette (flat shaded). Stepped swivel base, rounded pan + bolsters, tapered reclined back, headrest on post, arm rests."""
    R='seat'; o=[]
    o+=[C([0,0,0.0],[0,0,0.07],.23,'dark',R,18),C([0,0,.07],[0,0,.34],.11,'dark',R,16),C([0,0,.34],[0,0,.39],.17,'dark',R,18)]
    o+=[B([0,.0,.45],[.56,.56,.11],'seat',R,bevel=.045,bevel_seg=2),B([-.25,.02,.52],[.09,.5,.09],'seat',R,bevel=.03,bevel_seg=2),B([.25,.02,.52],[.09,.5,.09],'seat',R,bevel=.03,bevel_seg=2),
        B([0,.2,.5],[.5,.14,.07],'seat',R,[8,0,0],bevel=.03,bevel_seg=2)]
    o+=[B([0,-.27,.97],[.5,.13,.78],'seat',R,[-9,0,0],bevel=.05,bevel_seg=2,taper=[.9,1]),
        B([-.27,-.25,.93],[.08,.18,.66],'seat',R,[-9,0,0],bevel=.03,bevel_seg=2,taper=[.9,1]),B([.27,-.25,.93],[.08,.18,.66],'seat',R,[-9,0,0],bevel=.03,bevel_seg=2,taper=[.9,1])]
    o+=[C([0,-.3,1.36],[0,-.31,1.48],.035,'dark',R,10),B([0,-.32,1.58],[.28,.1,.2],'seat',R,[-9,0,0],bevel=.045,bevel_seg=3,taper=[.9,.9])]
    for sx in(-1,1):
        o+=[B([sx*.33,-.02,.7],[.07,.42,.055],'seat',R,bevel=.02,bevel_seg=2),C([sx*.33,.1,.5],[sx*.33,.1,.68],.02,'dark',R,10),C([sx*.3,-.25,.62],[sx*.36,-.25,.62],.06,'dark',R,16)]
    return o
def dash_station_part():
    """FORM-REFINED pilot/copilot station: chamfered cabinet, tapered hood, bevelled desk slope + screen bezel, button rows. Pilot at -y looking +y."""
    R='dash'; o=[B([0,0,.475],[.75,.6,.95],'dash',R,bevel=.04),B([0,-.17,1.07],[.75,.35,.06],'dash',R,[45,0,0],bevel=.015),
                 B([0,.12,1.12],[.75,.3,.34],'dash',R,bevel=.04,taper=[.92,.85]),B([0,.12,1.3],[.72,.27,.03],'dark',R,bevel=.01),
                 B([0,-.305,.2],[.7,.02,.3],'dark',R,bevel=.008)]   # kick panel / toe recess
    n=(0,-.7071,.7071); d=(0,.7071,.7071); c=(0,-.17+n[1]*.034,1.07+n[2]*.034)
    def P(sx,sd): return [c[0]+sx, c[1]+d[1]*sd, c[2]+d[2]*sd]
    o.append({"type":"quad","pts":[P(-.25,-.12),P(.25,-.12),P(.25,.12),P(-.25,.12)],"mat":"screen","region":R})
    for sd in(-.14,.14): o.append(B([0,c[1]+d[1]*sd,c[2]+d[2]*sd],[.58,.04,.03],'dark',R,[45,0,0],bevel=.008))
    for sx in(-1,1): o.append(B([sx*.285,c[1],c[2]],[.035,.36,.035],'dark',R,[45,0,0],bevel=.008))
    for i in range(5):
        for j in range(3): o.append(B([-.28+i*.14,-.31,.55+j*.11],[.09,.03,.07],'screen' if (i*3+j)%4==0 else 'hazard',R,bevel=.008))
    return o
def yoke_part():
    """FORM-REFINED v3 yoke: chunkier, faceted. Big tapered hub with bolt plate on the pilot side (-y), thick column, two U arms from 4 fat angled facets each, grips with red caps."""
    R='dash'; o=[C([0,-.02,.7],[0,.08,1.0],.065,'dark',R,10),B([0,.1,1.05],[.36,.15,.32],'dash',R,bevel=.04,taper=[.8,.9]),B([0,.02,1.05],[.2,.025,.17],'dark',R,bevel=.012)]
    path=[(.15,.98),(.25,.93),(.33,1.03),(.37,1.2),(.36,1.32)]
    for sx in(-1,1):
        pts=[(sx*x,z) for x,z in path]
        for a,b in zip(pts,pts[1:]): o.append(at_y(SEG(a,b,.105,.13,'dash',R,.03),.1))
        o+=[B([sx*.36,.1,1.37],[.13,.14,.12],'dark',R,bevel=.035,taper=[.85,.85]),B([sx*.36,.03,1.4],[.05,.04,.04],'red',R,bevel=.01)]
    return o
def throttle_pedestal_part():
    """FORM-REFINED v3 throttle pedestal: tapered base + sloped deck; HAZARD HOUSING as a chunky arch (two tapered cheeks with striped faces + bridge), big angled lever with a fat knob; two throttle levers = block base, fat angled arm, tapered grip; side rails, button rows. Pilot side is -y."""
    R='dash'; o=[B([0,0,.33],[.56,1.05,.66],'ped',R,bevel=.04,taper=[.92,.95]),B([0,.0,.69],[.54,1.0,.07],'dash',R,[-6,0,0],bevel=.025)]
    for sx in(-1,1):
        o.append(B([sx*.14,.22,.86],[.1,.42,.3],'dash',R,bevel=.025,taper=[.8,.8]))
        for k in range(4): o.append(B([sx*.14+sx*.052,.22-.15+k*.1,.84],[.012,.05,.26],'hazard' if k%2==0 else 'dark',R))
    o+=[B([0,.22,1.03],[.42,.44,.08],'dash',R,bevel=.025,taper=[.9,.9]),B([0,.22,.74],[.2,.3,.04],'dark',R,bevel=.01)]
    o+=[B([0,.2,.9],[.09,.1,.34],'dark',R,[-22,0,0],bevel=.025),B([0,.12,1.1],[.15,.15,.13],'dark',R,bevel=.04,taper=[.85,.85]),B([0,.075,1.13],[.06,.04,.05],'red',R,bevel=.01)]
    for sx in(-1,1):
        o+=[B([sx*.19,-.22,.76],[.14,.26,.1],'dark',R,bevel=.025),B([sx*.19,-.27,.9],[.09,.09,.3],'dash',R,[-24,0,0],bevel=.03),B([sx*.19,-.34,1.06],[.13,.15,.1],'dark',R,bevel=.035,taper=[.85,.85])]
        o.append(B([sx*.3,0,.77],[.035,.95,.06],'dark',R,bevel=.015)); o+=[B([sx*.3,.45,.74],[.035,.04,.12],'dark',R),B([sx*.3,-.45,.74],[.035,.04,.12],'dark',R)]
    for i in range(4):
        for j in range(2): o.append(B([-.12+i*.08,-.43,.6-j*.08],[.05,.02,.04],'screen' if (i+j)%3==0 else 'hazard',R,bevel=.006))
    return o
def side_console_part():
    """FORM-REFINED v3 side console: panelled cabinet + sloped strip with screen, knob row, toggle bank, keypad, lamp buttons; upper wall panel. Long axis y; the strip faces +x (port console; starboard is yawed 180)."""
    R='dash'; o=[B([0,0,.42],[.5,1.9,.84],'dash',R,bevel=.035,taper=[.96,1]),B([.01,0,.9],[.48,1.9,.1],'dash',R,[0,-14,0],bevel=.02)]
    for k in range(5): o.append(B([.255,-.76+k*.38,.42],[.012,.012,.7],'dark',R))
    o.append(B([.255,0,.2],[.012,1.84,.012],'dark',R))
    o.append({"type":"quad","pts":[[.1,-.8,.95],[.1,-.3,.95],[.2,-.3,.9],[.2,-.8,.9]],"mat":"screen","region":R})
    for i in range(5): o+=[C([.16,-.2+i*.1,.915],[.16,-.2+i*.1,.95],.028,'dark',R,8),B([.16,-.2+i*.1,.965],[.012,.02,.02],'hazard',R)]
    for i in range(6): o+=[B([.22,.35+i*.07,.9],[.04,.04,.015],'dark',R),B([.22,.35+i*.07,.915],[.014,.014,.04],'hazard',R)]
    for i in range(3):
        for j in range(4): o.append(B([.12+i*.06,.7+j*.06,.935-i*.01],[.045,.045,.02],'dark',R,bevel=.006))
    for i in range(4): o.append(B([.12,-.9+i*.07,.935],[.05,.05,.02],'screen' if i%2==0 else 'hazard',R,bevel=.008))
    o+=[B([-.08,0,1.55],[.1,1.9,.5],'hull',"frame",bevel=.025),B([-.03,0,1.55],[.02,1.5,.28],'dark','frame')]
    return o
def rear_cabinet_part():
    """Rear wall locker unit: two stacked doors per bay with recessed handles and panel seams. Faces -x... local +y toward nose; front faces +y (into the cockpit from the rear wall)."""
    R='dash'; o=[B([0,0,.9],[.9,.5,1.8],'dash',R,bevel=.04)]
    for sx in(-1,1):
        for z in(.55,1.35): o+=[B([sx*.22,.255,z],[.38,.012,.7],'dark',R),B([sx*.1,.265,z],[.03,.03,.16],'hazard',R,bevel=.008)]
    return o
def ceiling_light_part():
    """Recessed ceiling light: housing + lens (blueprint side/rear elevations show two lamps on the flat roof)."""
    return [B([0,0,-.03],[.34,.22,.06],'dark','frame',bevel=.015),B([0,0,-.07],[.28,.16,.03],'lamp','frame',bevel=.008)]
def build_props(p):
    L,Wd=p['L'],p['W']
    # ---- PARTS (local frame: origin on floor, +y = toward nose) ----
    parts={
     "crew_seat":[{"type":"cyl","pos":[0,0,.12],"size":[.2,.2,.24],"mat":"dark","region":"seat"},{"type":"box","pos":[0,0,.45],"size":[.56,.56,.14],"mat":"seat","region":"seat"},
                  {"type":"box","pos":[0,-.27,1.0],"size":[.5,.13,.8],"rot":[-8,0,0],"mat":"seat","region":"seat"},{"type":"box","pos":[0,-.3,1.5],"size":[.3,.1,.22],"mat":"seat","region":"seat"},
                  {"type":"box","pos":[-.31,0,.65],"size":[.07,.45,.07],"mat":"dark","region":"seat"},{"type":"box","pos":[.31,0,.65],"size":[.07,.45,.07],"mat":"dark","region":"seat"}],
     "dash_station":[{"type":"box","pos":[0,0,.6],"size":[.75,.6,1.2],"mat":"dash","region":"dash"},
                  {"type":"box","pos":[0,.0,1.32],"size":[.75,.64,.07],"rot":[-18,0,0],"mat":"dash","region":"dash"},
                  {"type":"quad","pts":[[-.28,-.2,1.33],[.28,-.2,1.33],[.28,.15,1.21],[-.28,.15,1.21]],"mat":"screen","region":"dash"}],
     "dash_centre":[{"type":"box","pos":[0,0,.45],"size":[.64,.6,.9],"mat":"dash","region":"dash"},
                  {"type":"quad","pts":[[-.24,-.28,.95],[.24,-.28,.95],[.24,.1,.85],[-.24,.1,.85]],"mat":"screen","region":"dash"}],
     "yoke":[{"type":"cyl","from":[0,0,.75],"to":[0,.05,1.0],"r":.035,"mat":"dark","region":"dash"},{"type":"box","pos":[0,.05,1.02],"size":[.22,.1,.12],"mat":"dash","region":"dash"},
             {"type":"box","pos":[-.14,.05,1.17],"size":[.05,.06,.3],"mat":"dark","region":"dash"},{"type":"box","pos":[.14,.05,1.17],"size":[.05,.06,.3],"mat":"dark","region":"dash"}],
     "throttle_pedestal":[{"type":"box","pos":[0,0,.35],"size":[.52,1.05,.7],"mat":"ped","region":"dash"},{"type":"box","pos":[0,.05,.76],"size":[.5,.6,.07],"mat":"hazard","region":"dash"},
             {"type":"box","pos":[0,.05,.95],"size":[.08,.08,.3],"rot":[-15,0,0],"mat":"dark","region":"dash"},{"type":"box","pos":[-.14,.0,.9],"size":[.06,.06,.22],"rot":[-15,0,0],"mat":"dark","region":"dash"},{"type":"box","pos":[.14,.0,.9],"size":[.06,.06,.22],"rot":[-15,0,0],"mat":"dark","region":"dash"}],
     "side_console":[{"type":"box","pos":[0,0,.45],"size":[.5,1.9,.9],"mat":"dash","region":"dash"},{"type":"box","pos":[0,0,1.12],"size":[.52,1.9,.06],"rot":[0,-12,0],"mat":"dash","region":"dash"},
             {"type":"box","pos":[-.08,0,1.55],"size":[.1,1.9,.45],"mat":"hull","region":"frame"}],
    }
    parts['crew_seat']=seat_part(); parts['dash_station']=dash_station_part(); parts['yoke']=yoke_part(); parts['throttle_pedestal']=throttle_pedestal_part(); parts['side_console']=side_console_part(); parts['rear_cabinet']=rear_cabinet_part(); parts['ceiling_light']=ceiling_light_part()
    sy,dy,py=L-p['seat_from_nose'],L-p['dash_from_nose'],L-p['ped_from_nose']
    sx=p['seat_x']
    inst=[{"name":"seat_pilot","part":"crew_seat","anchor":[-sx,sy,0]},{"name":"seat_copilot","part":"crew_seat","anchor":[sx,sy,0]},
          {"name":"dash_pilot","part":"dash_station","anchor":[-sx,dy,0]},{"name":"dash_copilot","part":"dash_station","anchor":[sx,dy,0]},
          {"name":"dash_centre","part":"dash_centre","anchor":[0,dy,0]},
          {"name":"yoke_pilot","part":"yoke","anchor":[-sx,dy-.45,0]},{"name":"yoke_copilot","part":"yoke","anchor":[sx,dy-.45,0]},
          {"name":"pedestal","part":"throttle_pedestal","anchor":[0,py,0]},
          {"name":"side_port","part":"side_console","anchor":[-(Wd/2-.3),1.15,0]},{"name":"side_stbd","part":"side_console","anchor":[(Wd/2-.3),1.15,0],"yaw":180},
          {"name":"cabinet_port","part":"rear_cabinet","anchor":[-1.45,.3,0]},{"name":"cabinet_stbd","part":"rear_cabinet","anchor":[1.45,.3,0]},
          {"name":"light_port","part":"ceiling_light","anchor":[-.7,1.0,2.8]},{"name":"light_stbd","part":"ceiling_light","anchor":[.7,1.0,2.8]}]
    return parts,inst
