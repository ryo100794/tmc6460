#!/usr/bin/python3
"""Update only the closed non-electrical local hand-stencil guide on Dwgs.User."""
import argparse,json,uuid
from pathlib import Path
import pcbnew as k
from stencil_outline import proposal,xy
p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
b=k.LoadBoard(str(args.input));v=lambda p:k.VECTOR2I(k.FromMM(p[0]),k.FromMM(p[1]));prop=proposal(b);new=prop['contour']
segs=[]
for d in b.GetDrawings():
 if isinstance(d,k.PCB_SHAPE) and d.GetLayer()==k.Dwgs_User and d.GetShape()==k.SHAPE_T_SEGMENT:segs.append((tuple(xy(d.GetStart())),tuple(xy(d.GetEnd())),d))
loops=[]
while segs:
 a,z,d=segs.pop(0);pts=[a,z];objs=[d]
 while pts[-1]!=pts[0]:
  i=next((i for i,(a,z,_) in enumerate(segs) if pts[-1] in (a,z)),None)
  if i is None:break
  a,z,d=segs.pop(i);pts.append(z if a==pts[-1] else a);objs.append(d)
 if len(pts)>3 and pts[0]==pts[-1]:loops.append((pts[:-1],objs))
def inside(p,poly):
 x,y=p;odd=False
 for (a,c),(z,d) in zip(poly,poly[1:]+poly[:1]):
  if (c>y)!=(d>y) and x<(z-a)*(y-c)/(d-c)+a:odd=not odd
 return odd
selected=[(pts,objs) for pts,objs in loops if inside((11,13),pts)]
assert len(selected)==1,('stencil closed contour candidates',len(selected))
pts,objs=selected[0];assert min(x for x,y in pts)==6.8 and max(x for x,y in pts)==15.2
removed=[str(d.m_Uuid.AsString()) for d in objs]
# Edit only the top-level drawing blocks in the source text. All other blocks,
# including footprints, silk, copper, filled polygons and stackup stay byte-identical.
def top_blocks(text):
 out=[];depth=0;quoted=False;escaped=False;start=None
 for i,c in enumerate(text):
  if escaped:escaped=False;continue
  if quoted and c=='\\':escaped=True;continue
  if c=='"':quoted=not quoted;continue
  if quoted:continue
  if c=='(':
   depth+=1
   if depth==2:start=i
  elif c==')':
   if depth==2:out.append((start,i+1))
   depth-=1
 return out
text=args.input.read_text();blocks=top_blocks(text)
remove_spans=[(a,z) for a,z in blocks if text[a:z].startswith('(gr_line') and any('(uuid "'+ident+'")' in text[a:z] for ident in removed)]
assert len(remove_spans)==len(removed)
new_blocks=[];new_ids=[]
for i,(a,z) in enumerate(zip(new,new[1:]+new[:1])):
 ident=str(uuid.uuid5(uuid.UUID('472babd1-40bc-4976-b9d8-38bb7143c9ed'),'notch_guide_'+str(i)));new_ids.append(ident)
 new_blocks.append(f'(gr_line\n\t\t(start {a[0]:.6f} {a[1]:.6f})\n\t\t(end {z[0]:.6f} {z[1]:.6f})\n\t\t(stroke (width 0.08) (type default))\n\t\t(layer "Dwgs.User")\n\t\t(uuid "{ident}")\n\t)')
new_text=text
for index,(a,z) in reversed(list(enumerate(remove_spans))):new_text=new_text[:a]+('\n\t'.join(new_blocks) if index==0 else '')+new_text[z:]
original_other=[text[a:z] for a,z in blocks if (a,z) not in remove_spans]
new_other=[new_text[a:z] for a,z in top_blocks(new_text) if not (new_text[a:z].startswith('(gr_line') and any('(uuid "'+ident+'")' in new_text[a:z] for ident in new_ids))]
assert original_other==new_other, 'An unrelated top-level source block changed.'
args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(new_text)
check=k.LoadBoard(str(args.output));assert len(check.GetFootprints())==len(b.GetFootprints())
import hashlib
Path(__file__).with_name('outline_patch.json').write_text(json.dumps({'source':str(args.input),'output':str(args.output),'source_sha256':hashlib.sha256(text.encode()).hexdigest(),'output_sha256':hashlib.sha256(new_text.encode()).hexdigest(),'removed_uuids':removed,'added_uuids':new_ids,'local_contour_board_mm':new,'layer':'Dwgs.User','electrical_changes':False,'all_other_top_level_blocks_byte_identical':True,'other_top_level_block_count':len(original_other),'reason':'T1 retains west and southeast reliefs, derives southeast from the remaining R205, and adds a shallow south notch around the already soldered C202 north pad; all U2 aperture extents are preserved.','proposal':prop},indent=2))
print(json.dumps({'output':str(args.output),'sha256':hashlib.sha256(new_text.encode()).hexdigest(),'all_other_blocks_identical':True}))
