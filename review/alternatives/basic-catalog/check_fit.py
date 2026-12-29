import pcbnew,glob,pathlib,math,shutil
source=pathlib.Path(glob.glob('repo/*/design/kicad/TMC6460.kicad_pcb')[0])
refs=['C307','C309','C201','C208','C311']
for ref in refs:
 target=pathlib.Path('results')/ref
 target.mkdir(exist_ok=True)
 for p in source.parent.glob('*.kicad_pro'):shutil.copy(p,target)
 # Native DRC also checks other copper. This is a diagnostic geometry, not a deliverable.
 b=pcbnew.LoadBoard(str(source))
 f=next(f for f in b.GetFootprints() if f.GetReference()==ref)
 c=f.GetPosition()
 for p in f.Pads():
  pos=p.GetPosition(); dx,dy=pos.x-c.x,pos.y-c.y
  n=math.hypot(dx,dy)
  p.SetPosition(pcbnew.VECTOR2I(round(c.x+dx/n*999998),round(c.y+dy/n*999998)))
  p.SetSize(pcbnew.VECTOR2I(1410005,1350010))
  p.SetShape(pcbnew.PAD_SHAPE_RECT)
 pcbnew.SaveBoard(str(target/'TMC6460.kicad_pcb'),b)
