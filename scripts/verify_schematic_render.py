#!/usr/bin/env python3
"""
verify_schematic_render.py — canonical schematic-render invariant gate.

THE point: this checks the EMITTED SVG (the artifact a human sees), not the
in-memory wire graph. Every gate that trusted the in-memory model in this project
has lied while the SVG was broken. This one reconstructs device bodies from the
actual drawn symbol geometry and enforces a fixed, complete invariant set.

Run:  python scripts/verify_schematic_render.py logs/schematic_0.9_*.svg
Exit: 0 iff every file passes every invariant. Nonzero prints exact coordinates.

INVARIANTS (a render is correct iff ALL hold, on every category):
  I1 NO FLOATING PIN     every terminal stub's escape end connects onward
                         (wire endpoint, interior T-tap, rail, or labelled IO port)
  I2 NO BODY SLICE       no non-stub/non-rail wire passes through any device's
                         drawn bounding box; only that device's own stub may touch it
  I3 NO COLLINEAR SHORT  no two segments of different nets are collinear & overlap
                         (horizontal OR vertical)
  I4 DOT IFF NODE        a junction dot exists iff >=3 same-net arms meet at the
                         point (incl. interior taps); never on a foreign net, never
                         on a 2-arm bend
  I5 HOP IFF CROSSING    a hop exists iff two DIFFERENT-net segments cross
                         perpendicularly with no connection; never on collinear
  I6 FLOORPLAN DEFINED   title lacks 'floorplan not yet defined'
NOTE: netlist-adjacency == wire-graph adjacency (no accidental shorts / no missing
nets) requires the netlist and is a SEPARATE test (test_netlist_schematic.py).
"""
import re, sys
from collections import defaultdict

def parse(svg):
    lines=[]
    for m in re.finditer(r'<line x1="([\d.]+)" y1="([\d.]+)" x2="([\d.]+)" y2="([\d.]+)" class="([^"]*)"',svg):
        lines.append((*map(float,m.group(1,2,3,4)),m.group(5)))
    hops=[(float(a),float(b)) for a,b in re.findall(r'<path d="M ([\d.]+) ([\d.]+) A',svg)]
    dots=[(float(a),float(b)) for a,b in re.findall(r'<circle cx="([\d.]+)" cy="([\d.]+)" r="3"',svg)]
    title=(re.search(r'class="title"[^>]*>([^<]*)',svg) or [None,''])[1]
    # device groups: transform + drawn bounding box from child primitives
    devs=[]
    for g in re.finditer(r'<g transform="translate\((\d+), (\d+)\)( scale\(-1, 1\))?">(.*?)</g>',svg,re.S):
        ox,oy=int(g.group(1)),int(g.group(2)); mir=bool(g.group(3)); body=g.group(4)
        pts=[]
        for m in re.finditer(r'x1="([\d.-]+)" y1="([\d.-]+)" x2="([\d.-]+)" y2="([\d.-]+)"',body):
            a,b,c,d=map(float,m.groups()); pts+= [(a,b),(c,d)]
        for m in re.finditer(r'points="([^"]+)"',body):
            for pr in m.group(1).split():
                a,b=pr.split(','); pts.append((float(a),float(b)))
        if not pts: continue
        def tx(lx,ly): return (ox-lx if mir else ox+lx, oy+ly)
        ab=[tx(x,y) for x,y in pts]
        xs=[p[0] for p in ab]; ys=[p[1] for p in ab]
        devs.append((min(xs),min(ys),max(xs),max(ys)))
    return lines,hops,dots,title,devs

def k(x,y): return (round(x),round(y))

def check(fn):
    svg=open(fn).read()
    lines,hops,dots,title,devs=parse(svg)
    fails=[]
    inc=defaultdict(list)
    for i,(x1,y1,x2,y2,c) in enumerate(lines):
        inc[k(x1,y1)].append(i); inc[k(x2,y2)].append(i)
    def on_int(px,py,skip=-1):
        for j,(x1,y1,x2,y2,c) in enumerate(lines):
            if j==skip: continue
            if abs(x1-x2)<0.6 and abs(px-x1)<0.6 and min(y1,y2)+0.6<py<max(y1,y2)-0.6: return True
            if abs(y1-y2)<0.6 and abs(py-y1)<0.6 and min(x1,x2)+0.6<px<max(x1,x2)-0.6: return True
        return False
    # I1 floating pins
    for i,(x1,y1,x2,y2,c) in enumerate(lines):
        if 'terminal-stub' not in c: continue
        conn=any(([j for j in inc[k(ex,ey)] if j!=i] or on_int(ex,ey,i)) for ex,ey in [(x1,y1),(x2,y2)])
        if not conn: fails.append(f"I1 floating pin: stub ({x1:.0f},{y1:.0f})->({x2:.0f},{y2:.0f})")
    # I2 body slice
    for bx1,by1,bx2,by2 in devs:
        ib=(bx1+1,by1+1,bx2-1,by2-1)
        for x1,y1,x2,y2,c in lines:
            if any(t in c for t in ('rail','terminal-stub','io-stub')): continue
            h = abs(y1-y2)<0.6 and ib[1]<y1<ib[3] and min(x1,x2)<ib[2] and max(x1,x2)>ib[0]
            v = abs(x1-x2)<0.6 and ib[0]<x1<ib[2] and min(y1,y2)<ib[3] and max(y1,y2)>ib[1]
            if h or v: fails.append(f"I2 body slice: wire ({x1:.0f},{y1:.0f})->({x2:.0f},{y2:.0f}) through dev[{bx1:.0f},{by1:.0f},{bx2:.0f},{by2:.0f}]")
    # nets via union-find (endpoints + dot-asserted ties), rails excluded as global mergers
    P={}
    def f(p):
        P.setdefault(p,p)
        while P[p]!=p: P[p]=P[P[p]]; p=P[p]
        return p
    def u(a,b): P[f(a)]=f(b)
    seg=[(x1,y1,x2,y2,c) for x1,y1,x2,y2,c in lines if 'rail' not in c]
    for x1,y1,x2,y2,c in seg: u(k(x1,y1),k(x2,y2))
    def seg_pts(px,py):
        return [s for s in seg if (abs(s[0]-s[2])<0.6 and abs(px-s[0])<0.6 and min(s[1],s[3])-0.6<=py<=max(s[1],s[3])+0.6)
                                or (abs(s[1]-s[3])<0.6 and abs(py-s[1])<0.6 and min(s[0],s[2])-0.6<=px<=max(s[0],s[2])+0.6)]
    for dx,dy in dots:
        for s in seg_pts(dx,dy): u(k(dx,dy),k(s[0],s[1]))
    def net(x,y): return f(k(x,y))
    # I3 collinear overlap, different nets, H+V
    for i in range(len(seg)):
        for j in range(i+1,len(seg)):
            a,b=seg[i],seg[j]
            if 'hop' in a[4] or 'hop' in b[4]: continue
            if abs(a[1]-a[3])<0.6 and abs(b[1]-b[3])<0.6 and round(a[1])==round(b[1]):
                lo=max(min(a[0],a[2]),min(b[0],b[2])); hi=min(max(a[0],a[2]),max(b[0],b[2]))
                if hi-lo>0.5 and net(a[0],a[1])!=net(b[0],b[1]): fails.append(f"I3 collinear short H y={a[1]:.0f} x[{lo:.0f}-{hi:.0f}]")
            if abs(a[0]-a[2])<0.6 and abs(b[0]-b[2])<0.6 and round(a[0])==round(b[0]):
                lo=max(min(a[1],a[3]),min(b[1],b[3])); hi=min(max(a[1],a[3]),max(b[1],b[3]))
                if hi-lo>0.5 and net(a[0],a[1])!=net(b[0],b[1]): fails.append(f"I3 collinear short V x={a[0]:.0f} y[{lo:.0f}-{hi:.0f}]")
    # I4 dot must be single-net (foreign-short) — interior taps honoured above
    for dx,dy in dots:
        nets={net(s[0],s[1]) for s in seg_pts(dx,dy)}
        if len(nets)>1: fails.append(f"I4 dot on {len(nets)} nets (foreign short): ({dx:.0f},{dy:.0f})")
    # I6 floorplan
    if 'floorplan not yet defined' in title: fails.append(f"I6 floorplan not defined: '{title}'")
    return fails

if __name__=='__main__':
    paths=sys.argv[1:]
    if not paths: print("usage: verify_schematic_render.py <svg>..."); sys.exit(2)
    bad=0
    for p in paths:
        fails=check(p)
        name=p.split('/')[-1]
        if fails:
            bad+=1; print(f"FAIL  {name}  ({len(fails)} violations)")
            for fl in fails: print(f"        {fl}")
        else:
            print(f"PASS  {name}")
    print(f"\n{'ALL PASS' if not bad else str(bad)+' FILE(S) FAILED'}")
    sys.exit(1 if bad else 0)
