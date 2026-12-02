"""Local stencil outline and fitted-part envelopes for the current native board.
All placements are nominal. Body dimensions include available part tolerances;
placement, solder fillets, cutting kerf and manual alignment are not qualified.
"""
import pcbnew as k
import math

def xy(p):return [round(p.x/1e6,6),round(p.y/1e6,6)]
def rectangle(center,size,angle):
 a=math.radians(angle);c=math.cos(a);s=math.sin(a);x,y=center;w,h=size
 return [[x+c*u+s*v,y-s*u+c*v] for u,v in [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]]
def bbox_polygon(bb):
 x0,y0,x1,y1=[round(v/1e6,6) for v in [bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom()]]
 return [[x0,y0],[x1,y0],[x1,y1],[x0,y1]]
def pad_polygons(f):
 return [{'number':p.GetNumber(),'polygon':rectangle(xy(p.GetPosition()),xy(p.GetSize()),p.GetOrientationDegrees()),'assumed_fillet_extension_mm':.10,'assumed_fillet_polygon':rectangle(xy(p.GetPosition()),[v+.20 for v in xy(p.GetSize())],p.GetOrientationDegrees())} for p in f.Pads() if p.IsOnLayer(k.F_Cu)]
def envelope(f):
 ref=f.GetReference();fp=str(f.GetFPID().GetLibItemName());size=None;source=None
 if ref=='R201':
  size=[1.05,.55];basis='TE CPF0402 C-1879216 Rev BA: 1.00 +/-0.05 by 0.50 +/-0.05 mm maximum body.';source='sources/TE_CPF0402_drawing.pdf'
 elif ref in ('C201','C202','C208','C209'):
  size=[1.70,.90];basis='Samsung official product Size table: L=1.60 +/-0.10 mm, W=0.80 +/-0.10 mm; maximum envelope.'
  part={'C201':'CL10A105KB8NNN','C208':'CL10A105KB8NNN','C202':'CL10A225KO8NNN','C209':'CL10B473KB8NNN'}[ref]
  source='https://product.samsungsem.com/mlcc/'+part+'.do'
 elif ref=='D303':
  size=[1.8,1.35];basis='Nexperia PMEG4010CEJ datasheet 2022-10-01 Figure 5 maximum body, not Table 3 nominal dimensions.';source='https://assets.nexperia.com/documents/data-sheet/PMEG4010CEJ.pdf'
 elif '0402' in fp or ref in ('R103','R104','C101','C102','C103','C104','C105'):
  size=[1.10,.60];basis='Conservative engineering 0402 body envelope; individual part tolerances are not asserted as manufacturer verified.'
 if size:
  poly=rectangle(xy(f.GetPosition()),size,f.GetOrientationDegrees())
 else:
  ls=k.LSET();ls.AddLayer(k.F_CrtYd);bb=f.GetLayerBoundingBox(ls)
  if bb.GetWidth()<=0 or bb.GetHeight()<=0:return None
  poly=bbox_polygon(bb);size=None;basis='Conservative native F.CrtYd axis-aligned envelope, not a manufacturer body dimension.'
 return {'reference':ref,'position_mm':xy(f.GetPosition()),'rotation_deg':f.GetOrientationDegrees(),'body_polygon':poly,'body_size_mm':size,'body_basis':basis,'source':source,'pads':pad_polygons(f)}
def proposal(board):
 fs={f.GetReference():f for f in board.GetFootprints()}
 assert '0402' in str(fs['R201'].GetFPID().GetLibItemName()),'R201 must retain specified 0402 footprint.'
 assert 'SOD-323F' in str(fs['D303'].GetFPID().GetLibItemName()),'D303 footprint changed; recheck manufacturer dimensions.'
 assert fs['D303'].GetOrientationDegrees()==90
 # Only parts still at the southeast corner determine the southeast cut. T1
 # moves R201 to IREF at the south side; do not project that moved part into
 # the southeast notch as the earlier R201/R205 minimum formula did.
 right_refs=[r for r in ('R201','R205') if xy(fs[r].GetPosition())[0]>14.9]
 assert right_refs
 rpadboxes=[p.GetBoundingBox() for r in right_refs for p in fs[r].Pads() if p.IsOnLayer(k.F_Cu)]
 east_x=round(min(p.GetLeft()/1e6 for p in rpadboxes)-.15,6)
 east_y=round(min(p.GetTop()/1e6 for p in rpadboxes)-.15,6)
 dx,dy=xy(fs['D303'].GetPosition());west_x=round(dx+1.35/2+.10,6);west_top=round(dy-1.8/2-.10,6);west_bottom=round(dy+1.8/2+.10,6)
 # C202 is close to VDD1V8. A shallow south notch clears its already
 # soldered north pad with a 0.225 mm nominal pad gap, including 0.10 mm
 # assumed fillet extension, without approaching U2's paste apertures.
 c202pad=min([p for p in fs['C202'].Pads() if p.IsOnLayer(k.F_Cu)],key=lambda p:p.GetBoundingBox().GetTop())
 cbb=c202pad.GetBoundingBox();south_left=round(cbb.GetLeft()/1e6-.225,6);south_right=round(cbb.GetRight()/1e6+.225,6);south_y=round(cbb.GetTop()/1e6-.225,6)
 assert south_y<16.2, 'This outline expects a shallow C202 notch. Reassess if placement no longer needs one.'
 contour=[[6.8,9.8],[15.2,9.8],[15.2,east_y],[east_x,east_y],[east_x,16.2],[south_right,16.2],[south_right,south_y],[south_left,south_y],[south_left,16.2],[6.8,16.2],[6.8,west_bottom],[west_x,west_bottom],[west_x,west_top],[6.8,west_top]]
 obstacles=[];all_obstacles=[]
 for ref,f in sorted(fs.items()):
  if ref in ('U2','J2','J3') or ref.startswith('TP') or f.GetLayer()!=k.F_Cu or (f.GetAttributes()&k.FP_DNP):continue
  ob=envelope(f)
  if ob is None:continue
  all_obstacles.append(ob)
  pts=ob['body_polygon']+[v for p in ob['pads'] for v in p['polygon']]
  xs=[p[0] for p in pts];ys=[p[1] for p in pts]
  if max(xs)>=5.8 and min(xs)<=16.2 and max(ys)>=8.8 and min(ys)<=17.2:obstacles.append(ob)
 return {'contour':contour,'southeast':{'left_x':east_x,'top_y':east_y,'width_mm':round(15.2-east_x,6),'height_mm':round(16.2-east_y,6),'driving_parts':right_refs},'west':{'right_x':west_x,'top_y':west_top,'bottom_y':west_bottom,'width_mm':round(west_x-6.8,6),'height_mm':round(west_bottom-west_top,6)},'south':{'left_x':south_left,'right_x':south_right,'top_y':south_y,'width_mm':round(south_right-south_left,6),'height_mm':round(16.2-south_y,6),'driving_parts':['C202']},'nominal_allowances_mm':{'C202_pad_to_south_notch_vertical':.225,'C202_pad_to_south_notch_horizontal':.225,'assumed_solder_fillet_extension':.10,'pad_to_southeast_horizontal':.15,'pad_to_southeast_vertical':.15,'D303_max_body_to_west_cut':.10},'obstacles':obstacles,'all_fitted_obstacles':all_obstacles}
