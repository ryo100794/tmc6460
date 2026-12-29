import pcbnew as p,json,sys,hashlib
def xy(v):return [p.ToMM(v.x),p.ToMM(v.y)]
def ring(c):return [xy(c.CPoint(j))for j in range(c.PointCount())]
L=[p.F_Cu,p.In1_Cu,p.In2_Cu,p.In3_Cu,p.In4_Cu,p.B_Cu]
def snap(path):
 b=p.LoadBoard(path);r={'tracks':{},'vias':{},'footprints':{},'zones':[]}
 for t in b.GetTracks():
  k=t.m_Uuid.AsString()
  if isinstance(t,p.PCB_VIA):r['vias'][k]=dict(net=t.GetNetname(),pos=xy(t.GetPosition()),drill=t.GetDrillValue(),width=[t.GetWidth(l) for l in L],flash=[b.GetLayerName(l) for l in L if t.FlashLayer(l)])
  else:r['tracks'][k]=dict(net=t.GetNetname(),layer=b.GetLayerName(t.GetLayer()),start=xy(t.GetStart()),end=xy(t.GetEnd()),width=p.ToMM(t.GetWidth()),locked=t.IsLocked())
 for f in b.GetFootprints():
  r['footprints'][f.GetReference()]=dict(pos=xy(f.GetPosition()),angle=f.GetOrientationDegrees(),value=f.GetValue(),lib=str(f.GetFPID().GetLibItemName()),pads={a.m_Uuid.AsString():dict(num=a.GetNumber(),net=a.GetNetname(),pos=xy(a.GetPosition()),size=xy(a.GetSize()),angle=a.GetOrientationDegrees(),drill=xy(a.GetDrillSize())) for a in f.Pads()})
 for z in b.Zones():
  if z.GetIsRuleArea():continue
  for l in L:
   if not z.IsOnLayer(l):continue
   ps=z.GetFilledPolysList(l);coords=[]
   for i in range(ps.OutlineCount()):
    a=ring(ps.COutline(i));h=[ring(ps.CHole(i,j))for j in range(ps.HoleCount(i))]
    if len(a)>=3:coords.append([a,h])
   r['zones'].append(dict(id=z.m_Uuid.AsString(),layer=b.GetLayerName(l),net=z.GetNetname(),ps=coords))
 return r
for path,name in [('../A254_doc/CAD/TMC6460_R2_01.kicad_pcb','base'),('../A255_CAD/TMC6460_R2_01.kicad_pcb','new')]:
 d=snap(path);open('../A255_evidence/'+name+'_native_extract.json','w').write(json.dumps(d,separators=(',',':')))
