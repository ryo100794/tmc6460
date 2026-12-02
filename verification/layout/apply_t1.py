from pathlib import Path
import pcbnew as k,json,hashlib,shutil,math
ROOT=Path('/workspace/scratch/36ac7ea94f55/tmc6460_r2_rp1_s2_t1/working');OUT=ROOT/'review/tmc_t1';FILE=ROOT/'cad/TMC6460_R2_01.kicad_pcb';BASE=OUT/'baseline.kicad_pcb'
if not BASE.exists():shutil.copy2(FILE,BASE)
assert hashlib.sha256(BASE.read_bytes()).hexdigest()=='0e23f17045c149e17de456d6ce9314fd2f7409a04c16d66e4181f65647b13643'
PRO=FILE.with_suffix('.kicad_pro');pro_bytes=PRO.read_bytes();shutil.copy2(BASE,FILE)
b=k.LoadBoard(str(FILE));fps={f.GetReference():f for f in b.GetFootprints()}
def V(x,y):return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def xy(p):return [round(k.ToMM(p.x),6),round(k.ToMM(p.y),6)]
def close(a,c):return math.hypot(a[0]-c[0],a[1]-c[1])<.00002
removed=[];added=[];moved={};keep_removed=[]
def remove(t):removed.append({'uuid':t.m_Uuid.AsString(),'net':t.GetNetname(),'kind':'via' if isinstance(t,k.PCB_VIA) else 'track'});b.Remove(t);keep_removed.append(t)
def addtrack(net,points,width=.15,layer=k.F_Cu):
 nc=b.FindNet(net).GetNetCode() if isinstance(net,str) else net
 for a,c in zip(points,points[1:]):
  t=k.PCB_TRACK(b);t.SetStart(V(*a));t.SetEnd(V(*c));t.SetLayer(layer);t.SetWidth(k.FromMM(width));t.SetNetCode(nc);b.Add(t);added.append({'uuid':t.m_Uuid.AsString(),'net':t.GetNetname(),'kind':'track','start':a,'end':c,'width':width,'layer':b.GetLayerName(layer)})
def via(net,x,y,d=.4,h=.2):
 nc=b.FindNet(net).GetNetCode() if isinstance(net,str) else net
 t=k.PCB_VIA(b);t.SetPosition(V(x,y));t.SetWidth(k.F_Cu,k.FromMM(d));t.SetDrill(k.FromMM(h));t.SetViaType(k.VIATYPE_THROUGH);t.SetLayerPair(k.F_Cu,k.B_Cu);t.SetNetCode(nc);b.Add(t);added.append({'uuid':t.m_Uuid.AsString(),'net':t.GetNetname(),'kind':'via','xy':[x,y],'diameter':d,'drill':h})
def pnet(ref,num):return next(p.GetNetname() for p in fps[ref].Pads() if p.GetNumber()==str(num))
private=[pnet('C202',1),pnet('C208',1),pnet('C209',1),pnet('C209',2),pnet('R201',1)]
for t in list(b.GetTracks()):
 if t.GetNetname() in private:remove(t)
# Remove only the old local 3V3 pad4/C201/R202 branches. Shared RP1 ground network is retained.
pairs=[((9.75,16.375),(9.75,15.44)),((8.825,17.3),(9.75,16.375)),((8.825,17.3),(7.51,17.3)),((7.51,17.3),(7.0,17.81))]
for t in list(b.GetTracks()):
 if isinstance(t,k.PCB_VIA) or t.GetNetname()!='+3V3' or t.GetLayer()!=k.F_Cu:continue
 a=xy(t.GetStart());c=xy(t.GetEnd())
 if any((close(a,p) and close(c,q)) or (close(a,q) and close(c,p)) for p,q in pairs):remove(t)
# Remove only the obsolete C202 GND stub; retain all shared RP1 ground routing.
for t in list(b.GetTracks()):
 if isinstance(t,k.PCB_VIA) or t.GetNetname()!='GND' or t.GetLayer()!=k.F_Cu:continue
 a=xy(t.GetStart());c=xy(t.GetEnd())
 if any(close(a,p) or close(c,p) for p in [(10.175,18.45),(10.315,18.45)]):remove(t)
for t in list(b.GetTracks()):
 if t.m_Uuid.AsString() in ['acf1c6ed-166e-4a24-b952-fcd2a25c7d01','51bd6384-0c34-4df2-85a8-37469fab6e78','a93659bd-4764-41d0-bf7b-4f52da6ee569','2f7bc304-5563-431b-a558-399e01c46cfa']:remove(t)
placements={'C201':(8.7,17.65,180),'C202':(10.55,17.45,-90),'R201':(8.6,16.7,180),'C208':(7,7.125,90),'C209':(7.375,8.975,180),'C206':(9.75,7.30,0),'C205':(10.025,8.925,0),'C204':(12.65,8.95,0),'C203':(14.78,9.0,0)}
oldpad={}
for ref,(x,y,ang) in placements.items():
 f=fps[ref];oldpad[ref]={p.GetNumber():xy(p.GetPosition()) for p in f.Pads()};oldpos=xy(f.GetPosition());oldang=f.GetOrientationDegrees()
 f.SetPosition(V(x,y));f.SetOrientationDegrees(ang)
 moved[ref]={'uuid':f.m_Uuid.AsString(),'before':{'position':oldpos,'rotation':oldang},'after':{'position':xy(f.GetPosition()),'rotation':f.GetOrientationDegrees()},'pads_after':{p.GetNumber():xy(p.GetPosition()) for p in f.Pads()}}
# Shorten existing bulk-cap terminal leads, and update C208's VM terminal lead.
for ref,nums in [('C206',['1','2']),('C208',['2']),('C205',['1','2']),('C204',['1','2']),('C203',['1','2'])]:
 f=fps[ref]
 for p in f.Pads():
  if p.GetNumber() not in nums:continue
  old=oldpad[ref][p.GetNumber()];new=xy(p.GetPosition())
  for t in b.GetTracks():
   if isinstance(t,k.PCB_VIA) or t.GetNetname()!=p.GetNetname() or t.GetLayer()!=k.F_Cu:continue
   if close(xy(t.GetStart()),old):t.SetStart(V(*new))
   if close(xy(t.GetEnd()),old):t.SetEnd(V(*new))
for t in b.GetTracks():
 if isinstance(t,k.PCB_VIA) and t.GetNetname()=='+3V3' and close(xy(t.GetPosition()),(8.825,17.3)):
  t.SetWidth(k.F_Cu,k.FromMM(.4))
# ADI exposed-pad/terminal solder-mask clearance: explicit 0.05 mm per side.
for p in fps['U2'].Pads():p.SetLocalSolderMaskMargin(k.FromMM(.05))
addtrack('+3V3',[(9.75,15.44),(9.75,17.375),(9.475,17.65)],.23)
addtrack('+3V3',[(8.825,17.3),(9.125,17.3),(9.475,17.65)],.23)
# R202 remains in place; restore its supply branch on B.Cu via its pad.
via('+3V3',6.15,16.95)
addtrack('+3V3',[(7,17.81),(7,18.25),(5.825,18.25),(5.825,16.95),(6.15,16.95)],.23)
addtrack('+3V3',[(6.15,16.95),(7.4,16.95),(7.675,16.675),(7.85,16.675)],.23,k.In3_Cu)
addtrack(pnet('C202',1),[(10.25,15.44),(10.25,16.375),(10.55,16.675)],.23)
addtrack(pnet('R201',1),[(9.25,15.44),(9.25,16.56),(9.11,16.7)],.15)
via('GND',7.6,17.35);addtrack('GND',[(7.925,17.65),(7.6,17.35)],.23)
via('GND',10.725,18.4);addtrack('GND',[(10.55,18.225),(10.725,18.4)],.23)
via('GND',8.4,16.325);addtrack('GND',[(8.09,16.7),(8.4,16.39),(8.4,16.325)],.23)
via(pnet('C208',1),7,7.9)
via(pnet('C208',1),8.35,10.025)
addtrack(pnet('C208',1),[(7,7.9),(8.35,10.025)],.2,k.In3_Cu)
addtrack(pnet('C208',1),[(8.35,10.025),(8.25,10.125),(8.25,10.56)],.2)
addtrack(pnet('C209',1),[(8.15,8.975),(7.7,9.425),(7.7,11.1),(7.58,11.5)],.15)
addtrack(pnet('C209',2),[(6.6,8.975),(6.65,9.025),(6.65,11.8),(6.85,12),(7.58,12)],.15)
# Direct same-side replenishment path between the bulk capacitor and the VS29 local bypass.
addtrack('VM',[(8.275,7.30),(9.25,7.30),(9.25,8.925)],.4)
# Local VM feed dogleg keeps its0.4mm width and clears the near-pin VCP via.
for t in list(b.GetTracks()):
 if t.m_Uuid.AsString()=='2456c550-9437-4549-aa35-c932e496c9c4':remove(t)
addtrack('VM',[(6.85,11.425),(7.85,11.425),(8.95,10.325),(8.95,9.7)],.4,k.In3_Cu)
# Update only moved TMC reference text position by the footprint transform; preserve S2 graphics.
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(FILE),b);PRO.write_bytes(pro_bytes)
(OUT/'edit_operations.json').write_text(json.dumps({'moved':moved,'removed':removed,'added':added,'baseline_sha256':hashlib.sha256(BASE.read_bytes()).hexdigest(),'pcb_sha256':hashlib.sha256(FILE.read_bytes()).hexdigest()},indent=2))
print('saved',len(removed),'removed',len(added),'added')
print(json.dumps(moved,indent=2))
