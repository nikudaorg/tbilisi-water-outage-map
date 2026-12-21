"""Hex binning of street geometries. Flat-top hex grid in a local equirectangular metre projection around Tbilisi."""
import math
LAT0=41.72; LON0=44.80
KX=111320*math.cos(math.radians(LAT0)); KY=110574
def to_xy(lon,lat): return ((lon-LON0)*KX,(lat-LAT0)*KY)
def to_ll(x,y): return (x/KX+LON0,y/KY+LAT0)
def hex_of(x,y,size):
    # pointy-top axial coords
    q=(math.sqrt(3)/3*x-1/3*y)/size; r=(2/3*y)/size
    return _round(q,r)
def _round(q,r):
    x,z=q,r; y=-x-z
    rx,ry,rz=round(x),round(y),round(z)
    dx,dy,dz=abs(rx-x),abs(ry-y),abs(rz-z)
    if dx>dy and dx>dz: rx=-ry-rz
    elif dy>dz: ry=-rx-rz
    else: rz=-rx-ry
    return (int(rx),int(rz))
def hex_center(q,r,size):
    x=size*(math.sqrt(3)*q+math.sqrt(3)/2*r); y=size*(1.5*r); return x,y
def hex_polygon(q,r,size):
    cx,cy=hex_center(q,r,size); pts=[]
    for i in range(6):
        a=math.radians(60*i-30); x,y=cx+size*math.cos(a),cy+size*math.sin(a)
        lon,lat=to_ll(x,y); pts.append([round(lon,6),round(lat,6)])
    pts.append(pts[0]); return pts
def hexes_for_lines(ways,size,step=None):
    """All hex cells touched by a list of polylines (lon/lat), sampled every `step` metres."""
    step=step or size/2; cells=set()
    for w in ways:
        pts=[to_xy(lon,lat) for lon,lat in w]
        for (x1,y1),(x2,y2) in zip(pts,pts[1:]):
            d=math.hypot(x2-x1,y2-y1); n=max(1,int(d/step))
            for k in range(n+1):
                t=k/n; cells.add(hex_of(x1+(x2-x1)*t,y1+(y2-y1)*t,size))
    return cells
def hexes_for_point(lon,lat,size,radius=0):
    x,y=to_xy(lon,lat); cells={hex_of(x,y,size)}
    if radius:
        for i in range(12):
            a=math.radians(30*i); cells.add(hex_of(x+radius*math.cos(a),y+radius*math.sin(a),size))
    return cells
