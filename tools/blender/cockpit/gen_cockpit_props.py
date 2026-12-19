# PROPS ONLY (separate reusable parts) placed at named anchors. Positions in params (blueprint-measured). Not approved by Michael yet (dash question open).

def B(pos,size,mat,region,rot=None,**k):
    o={"type":"box","pos":pos,"size":size,"mat":mat,"region":region}
    if rot: o["rot"]=rot
    o.update({a:b for a,b in k.items() if a in("bevel","bevel_seg","taper","subsurf","verts")})
    return o
def C(a,b,r,mat,region,verts=14): return {"type":"cyl","from":a,"to":b,"r":r,"mat":mat,"region":region,"verts":verts}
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
    """FORM-REFINED yoke (concept 20_): chunky tapered hub plate with a bolt plate, thick raked column, two swept ram-horn arms (out, then up and slightly outward), grips with red button caps. Chamfered (1-segment) edges."""
    R='dash'; o=[C([0,-.02,.72],[0,.08,1.0],.055,'dark',R,12),B([0,.1,1.05],[.28,.12,.26],'dash',R,bevel=.035,taper=[.85,1]),B([0,.165,1.05],[.16,.02,.14],'dark',R,bevel=.01)]
    for sx in(-1,1):
        o+=[B([sx*.22,.1,.98],[.2,.1,.1],'dash',R,[0,0,sx*-12],bevel=.025),
            B([sx*.33,.1,1.13],[.09,.1,.32],'dash',R,[0,0,sx*-10],bevel=.025),
            B([sx*.345,.1,1.32],[.1,.12,.1],'dark',R,bevel=.03),B([sx*.345,.1,1.375],[.04,.04,.03],'hazard',R,bevel=.008)]
    return o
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
    parts['crew_seat']=seat_part(); parts['dash_station']=dash_station_part(); parts['yoke']=yoke_part()
    sy,dy,py=L-p['seat_from_nose'],L-p['dash_from_nose'],L-p['ped_from_nose']
    sx=p['seat_x']
    inst=[{"name":"seat_pilot","part":"crew_seat","anchor":[-sx,sy,0]},{"name":"seat_copilot","part":"crew_seat","anchor":[sx,sy,0]},
          {"name":"dash_pilot","part":"dash_station","anchor":[-sx,dy,0]},{"name":"dash_copilot","part":"dash_station","anchor":[sx,dy,0]},
          {"name":"dash_centre","part":"dash_centre","anchor":[0,dy,0]},
          {"name":"yoke_pilot","part":"yoke","anchor":[-sx,dy-.45,0]},{"name":"yoke_copilot","part":"yoke","anchor":[sx,dy-.45,0]},
          {"name":"pedestal","part":"throttle_pedestal","anchor":[0,py,0]},
          {"name":"side_port","part":"side_console","anchor":[-(Wd/2-.3),1.15,0]},{"name":"side_stbd","part":"side_console","anchor":[(Wd/2-.3),1.15,0]}]
    return parts,inst
