import pcbnew as p,uuid,math,json
from pathlib import Path
f=Path('../A255_CAD/TMC6460_R2_01.kicad_pcb')
b=p.LoadBoard(str(f))
tracks={t.m_Uuid.AsString()[:8]:t for t in b.GetTracks()}
def P(x,y):return p.VECTOR2I(p.FromMM(x),p.FromMM(y))
# These two segments are completely within same-net SMD copper; removal changes no physical copper.
for id in ['44119042','cf69e7d2']:b.Remove(tracks[id])
# D303 same-net pad interior. End each incoming route independently inside the pad, no physical copper change.
t=tracks['a24fb8df'];t.SetEnd(P(4.23,11.48))
# Q301 exposed launch: two 45-degree corners replacing right angle, equal .40 mm width.
a=tracks['96534842'];c=tracks['e1185782'];n=p.PCB_TRACK(b);n.SetWidth(a.GetWidth());n.SetLayer(a.GetLayer());n.SetNet(a.GetNet())
a.SetStart(P(5.9125,17.875));c.SetStart(P(5.7125,18.075));n.SetStart(P(5.9125,17.875));n.SetEnd(P(5.7125,18.075));b.Add(n)
p.SaveBoard(str(f),b)
print('PCB start/end changes, 2 redundant segments removed plus 1 chamfer added', n.m_Uuid.AsString())
