import sys
import numpy as np,csv,json,pathlib as p,pcbnew as k,uuid
root=p.Path(__file__).resolve().parents[3]; pcb=next((root/'design/kicad').glob('*.kicad_pcb')); b=k.LoadBoard(str(pcb))
fs={f.GetReference():f for f in b.GetFootprints()}
G=json.loads((root/'verification/final_physical_geometry.json').read_text())
rows=list(csv.DictReader((root/'verification/preflight/silk/silk_candidate.csv').open()))
def bbox(i):
 a=i.GetBoundingBox();return [v/1e6 for v in (a.GetX(),a.GetY(),a.GetRight(),a.GetBottom())]
def pos(v):return [v.x/1e6,v.y/1e6]
m=[];e=[]
for f in fs.values():
 for q in f.Pads():
  mask=q.IsOnLayer(k.F_Mask)
  if mask or q.GetDrillSize().x>0:
   m.append(bbox(q));e.append(max(q.GetSolderMaskExpansion(k.F_Mask)/1e6,0) if mask else 0)
body=[v['review_body'] for r,v in G.items() if v['review_body'] and r in fs and fs[r].GetLayer()==k.F_Cu and not r.startswith('TP') and r not in ('JBOOT','R403')]
sil=[bbox(q) for q in b.GetDrawings() if q.GetLayer()==k.F_SilkS]
def dis(P,B):
 P=P[:,None,:]; B=np.array(B)[None,:,:]
 return np.linalg.norm(np.maximum(np.maximum(B[:,:,:2]-P,P-B[:,:,2:]),0),axis=2)
marks=[]; suffix=[]
for row in rows:
 r=row['ref'];A=np.array([float(row['pad_x_native_mm']),float(row['pad_y_native_mm'])]); rad=.16
 limit=1.55
 X,Y=np.meshgrid(np.arange(round((A[0]-limit)*40),round((A[0]+limit)*40)+1)/40,np.arange(round((A[1]-limit)*40),round((A[1]+limit)*40)+1)/40)
 P=np.c_[X.flat,Y.flat]; D=np.linalg.norm(P-A,axis=1)
 q=np.unique([pos(p.GetPosition()) for p in fs[r].Pads() if p.GetNumber() and pos(p.GetPosition())!=list(A)],axis=0)
 others=np.linalg.norm(P[:,None,:]-q[None,:,:],axis=2).min(axis=1)-D
 gap=(dis(P,m)-np.array(e)).min(axis=1)-rad
 dbody=dis(P,body).min(axis=1)-rad
 silk=dis(P,sil).min(axis=1)-rad
 ok=(D<=limit)&(others>=.05)&(gap>=.25)&(dbody>=.10)&(silk>=.13)&(P>=rad+.23).all(axis=1)&(P<=np.array([22,32])-rad-.23).all(axis=1)
 for n in marks:ok &= np.linalg.norm(P-n,axis=1)>=.66
 ix=np.where(ok)[0]
 if len(ix):
  aa=D[ix]-.15*np.minimum(others[ix],.30)
  j=ix[np.lexsort((-dbody[ix],-gap[ix],aa))[0]];x,y=P[j];marks.append(P[j])
  row.update(silk_x_native_mm=f'{x:.3f}',silk_y_native_mm=f'{y:.3f}',mask_gap_mm=f'{gap[j]:.5f}',decision='DOT_REVIEW_GAP_GE_0p25')
  u=uuid.uuid5(uuid.NAMESPACE_URL,'tmc6460/t1/pin1-review/'+r)
  suffix.append(f'\t(gr_circle (center {x:.3f} {y:.3f}) (end {x+rad:.3f} {y:.3f}) (stroke (width 0) (type solid)) (fill yes) (layer "F.SilkS") (uuid "{u}"))')
 else:row.update(silk_x_native_mm='',silk_y_native_mm='',mask_gap_mm='',decision='HOLD_NO_GE_0p25')
 print(r,row['silk_x_native_mm'],row['silk_y_native_mm'],row['mask_gap_mm'])
src=pcb.read_text().rstrip()
out=p.Path(sys.argv[1]).resolve(); assert out != pcb.parent.resolve();out.mkdir(exist_ok=True);d=out/pcb.name
d.write_text(src[:-1]+'\n'+'\n'.join(suffix)+'\n)\n')
with open(out/'candidate_025.csv','w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
