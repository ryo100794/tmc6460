import pcbnew,glob,math,itertools,json
import numpy as np
b=pcbnew.LoadBoard(glob.glob('repo/*/design/kicad/TMC6460.kicad_pcb')[0])
origin=np.array([19.195,18.515]); rad=3.0
def box(bb):return np.array([bb.GetX(),bb.GetY(),bb.GetRight(),bb.GetBottom()])/1e6
def near(q):return np.all(q[:2] < origin+rad+2) and np.all(q[2:] > origin-rad-2)
def disjoint(a,bb,delta=0):return (a[2]+delta<bb[0])or(a[0]-delta>bb[2])or(a[3]+delta<bb[1])or(a[1]-delta>bb[3])
courts=[];cu=[]
for f in b.GetFootprints():
 if f.GetLayer()==pcbnew.F_Cu:
  ss=[box(s.GetBoundingBox()) for s in f.GraphicalItems() if s.GetLayer()==pcbnew.F_CrtYd]
  if ss:
   q=np.array([min(x[0] for x in ss),min(x[1] for x in ss),max(x[2] for x in ss),max(x[3] for x in ss)])
   if near(q):courts.append((f.GetReference(),q))
 for p in f.Pads():
  if p.IsOnLayer(pcbnew.F_Cu):
   q=box(p.GetBoundingBox())
   if near(q):cu.append(q)
for t in b.GetTracks():
 if t.IsOnLayer(pcbnew.F_Cu):
  q=box(t.GetBoundingBox())
  if near(q):cu.append(q)
# Conservative foreign copper bounding boxes, not fill polygons or mechanical qualification.
cu=np.array(cu); courts0=np.array([q for _,q in courts])
def nohit(aa,bb,delta):
 return bool(np.all((aa[2]+delta<bb[:,0])|(aa[0]-delta>bb[:,2])|(aa[3]+delta<bb[:,1])|(aa[1]-delta>bb[:,3])))
cand=[]
for x in np.arange(origin[0]-rad,origin[0]+rad+.000001,.05):
 for y in np.arange(origin[1]-rad,origin[1]+rad+.000001,.05):
  for rot in (0,90):
   sz=(.955,.495) if rot==0 else (.495,.955)
   rect=np.array([x-sz[0],y-sz[1],x+sz[0],y+sz[1]])
   if not nohit(rect,courts0,0):continue
   centers=[(x+d,y) if rot==0 else (x,y+d) for d in (-.51,.51)]
   hw,hh=(.27,.32) if rot==0 else (.32,.27)
   pads=[np.array([px-hw,py-hh,px+hw,py+hh]) for px,py in centers]
   if not all(nohit(p,cu,.20) for p in pads):continue
   cand.append((float(x),float(y),rot,rect.tolist()))
pairs=[]
for a,b0 in itertools.combinations(cand,2):
 if not disjoint(a[3],b0[3],.02):continue
 # Adjacent body gap check; pad clearance between components is guaranteed by .02 courtyard gap for these rectangles.
 score=sum(np.linalg.norm(np.array(q[:2])-origin) for q in (a,b0))+np.linalg.norm(np.array(a[:2])-np.array(b0[:2]))
 pairs.append((float(score),a[:3],b0[:3]))
pairs.sort()
r={'radius_mm':rad,'grid_mm':.05,'orientations':[0,90],'candidate_count':len(cand),'pair_count':len(pairs),'trials':121*121*2,'copper_bboxes':len(cu),'courtyards':len(courts),'best_pairs':pairs[:15],'limitations':'Conservative rectangular AABB; no zones or net-aware routing, no full DRC. Original R120 fixed; unused footprints only.'}
print(json.dumps(r,indent=2));json.dump(r,open('results/split_screen.json','w'),indent=2)
