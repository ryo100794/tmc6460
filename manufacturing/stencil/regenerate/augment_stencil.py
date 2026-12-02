"""Create a separate exact local-cut proposal and a dimensioned notch review."""
from pathlib import Path
import json,math,subprocess,zipfile,hashlib
import pcbnew as k
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4,landscape
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
for name,file in [('OpenSans','OpenSans-Regular.ttf'),('OpenSans-Bold','OpenSans-Bold.ttf')]:
 if name not in pdfmetrics.getRegisteredFontNames():pdfmetrics.registerFont(TTFont(name,'/usr/share/fonts/truetype/open-sans/'+file))
BASE='TMC6460_R2_01';v=lambda p:k.VECTOR2I(k.FromMM(p[0]),k.FromMM(p[1]))
def run(a):
 r=subprocess.run(a,text=True,capture_output=True)
 if r.returncode:raise RuntimeError(r.stdout+r.stderr)
 return r.stdout+r.stderr

def finished_panel_dxf(path,data):
 # Full source-panel coordinates, lower-left origin identical to paste Gerber.
 lines=['0','SECTION','2','HEADER','9','$ACADVER','1','AC1027','9','$INSUNITS','70','4','0','ENDSEC','0','SECTION','2','ENTITIES']
 for pattern in data['patterns']:
  points=[(x,100-y) for x,y in pattern['local_contour_sheet_mm']]
  lines += ['0','LWPOLYLINE','100','AcDbEntity','8','FINISHED_CUT','100','AcDbPolyline','90',str(len(points)),'70','1']
  for x,y in points:lines += ['10',f'{x:.6f}','20',f'{y:.6f}']
 lines += ['0','ENDSEC','0','EOF'];Path(path).write_text('\n'.join(lines)+'\n')

def augment(out,data,source_board):
 out=Path(out);finished_dxf=out/(BASE+'_CUT-QUOTE-T1_FINISHED_CUT_CONTOURS.dxf');finished_panel_dxf(finished_dxf,data);local=out/'local_cut_review';local.mkdir(exist_ok=True);stem=BASE+'_LOCAL_NOTCHED_CUT_REVIEW'
 b=k.BOARD();b.SetCopperLayerCount(2);b.GetDesignSettings().SetBoardThickness(k.FromMM(.10));b.GetDesignSettings().SetAuxOrigin(v([6.8,16.2]));f=k.FOOTPRINT(b);f.SetReference('STENCIL');f.SetValue('LOCAL_CUT_REVIEW_NOT_RELEASED');f.Reference().SetVisible(False);f.Value().SetVisible(False)
 for d in data['pattern_apertures']:
  p=k.PAD(f);p.SetNumber(d['number']);p.SetAttribute(k.PAD_ATTRIB_SMD);p.SetShape(k.PAD_SHAPE_ROUNDRECT if d['shape']=='roundrect' else k.PAD_SHAPE_RECT);p.SetSize(v(d['size_mm']));p.SetPosition(v(d['center_board_mm']));p.SetOrientationDegrees(d['angle_deg']);layers=k.LSET();layers.AddLayer(k.F_Paste);p.SetLayerSet(layers)
  if d['shape']=='roundrect':p.SetRoundRectRadiusRatio(d['corner_radius_mm']/min(d['size_mm']))
  f.Add(p)
 b.Add(f);poly=data['local_contour_board_mm']
 for a,z in zip(poly,poly[1:]+poly[:1]):
  s=k.PCB_SHAPE();s.SetShape(k.SHAPE_T_SEGMENT);s.SetStart(v(a));s.SetEnd(v(z));s.SetWidth(k.FromMM(.05));s.SetLayer(k.Edge_Cuts);b.Add(s)
 native=local/(stem+'.kicad_pcb');k.SaveBoard(str(native),b)
 run(['kicad-cli','pcb','export','gerbers','--output',str(local)+'/', '--layers','F.Paste,Edge.Cuts','--use-drill-file-origin','--no-netlist',str(native)])
 # DXF millimetres, unmirrored top view, origin at the old rectangle's lower-left.
 dxf=local/(stem+'_outline.dxf');pts=[(x-6.8,16.2-y) for x,y in poly]
 lines=['0','SECTION','2','HEADER','9','$ACADVER','1','AC1027','9','$INSUNITS','70','4','0','ENDSEC','0','SECTION','2','ENTITIES','0','LWPOLYLINE','100','AcDbEntity','8','LOCAL_CUT_OUTLINE','100','AcDbPolyline','90',str(len(pts)),'70','1']
 for x,y in pts:lines += ['10',f'{x:.6f}','20',f'{y:.6f}']
 lines += ['0','ENDSEC','0','EOF'];dxf.write_text('\n'.join(lines)+'\n')
 (local/(stem+'_vertices.csv')).write_text('Vertex,PCB X mm,PCB Y mm,DXF X mm,DXF Y mm\n'+''.join(f'{i},{x:.6f},{y:.6f},{x-6.8:.6f},{16.2-y:.6f}\n' for i,(x,y) in enumerate(poly,1)))
 supplement=out/(BASE+'_notch_detail.pdf');c=canvas.Canvas(str(supplement),pagesize=landscape(A4));c.setTitle('TMC6460 local stencil: three-notch geometry review')
 c.setFont('OpenSans-Bold',16);c.drawString(14*mm,194*mm,'Local hand stencil / revised metal outline')
 c.setFont('OpenSans',9);c.drawString(14*mm,186*mm,'Review geometry only. Black: paste apertures with rounded EP windows. Blue: proposed metal. Orange: fitted-part envelopes/pads.')
 c.setFillColor(colors.HexColor('#b42318'));c.setFont('OpenSans-Bold',9);c.drawString(14*mm,179*mm,'PRECISE CUSTOM CUTTING AND HOLDER VALIDATION ARE STILL REQUIRED.')
 c.setFillColor(colors.black)
 scale=12;ox=20;oy=169;vx=5.2;vy=8.3
 def pt(x,y):return ((ox+(x-vx)*scale)*mm,(oy-(y-vy)*scale)*mm)
 def polygon(points,fill,stroke,width=.5):
  q=c.beginPath();q.moveTo(*pt(*points[0]))
  for p in points[1:]:q.lineTo(*pt(*p))
  q.close();c.setFillColor(colors.HexColor(fill));c.setStrokeColor(colors.HexColor(stroke));c.setLineWidth(width);c.drawPath(q,fill=1,stroke=1)
 # Clip distant fitted parts at the view edge; all geometry is still validated.
 c.saveState();clip=c.beginPath();clip.rect(14*mm,42*mm,178*mm,130*mm);c.clipPath(clip,stroke=0,fill=0)
 # Grid and source-PCB coordinates keep all three notches independently reviewable.
 c.setStrokeColor(colors.HexColor('#e6e9ed'));c.setLineWidth(.2)
 for i in range(11,34):
  x=i/2;c.line(*pt(x,8.5),*pt(x,18.8))
 for i in range(17,39):
  y=i/2;c.line(*pt(5.5,y),*pt(16.5,y))
 for d in data['nearby_actual_obstacles']:
  for pad in d['pads']:polygon(pad['polygon'],'#fff1e4','#c56b20',.45)
  polygon(d['body_polygon'],'#eac5a0','#965322',.55)
 polygon(poly,'#dceafb','#1765a4',1)
 for d in data['pattern_apertures']:
  x,y=pt(*d['center_board_mm']);w,h=[n*scale*mm for n in d['size_mm']];c.saveState();c.translate(x,y);c.rotate(d['angle_deg']);c.setFillColor(colors.black)
  if d['shape']=='roundrect':c.roundRect(-w/2,-h/2,w,h,d['corner_radius_mm']*scale*mm,fill=1,stroke=0)
  else:c.rect(-w/2,-h/2,w,h,fill=1,stroke=0)
  c.restoreState()
 c.setFont('OpenSans-Bold',7);c.setFillColor(colors.HexColor('#965322'))
 for ob in data['nearby_actual_obstacles']:
  px,py=pt(*ob['position_mm']);c.drawCentredString(px,py-.75*mm,ob['reference'])
 c.setFillColor(colors.HexColor('#1765a4'));c.setFont('OpenSans',7)
 for i,(x,y) in enumerate(poly,1):
  px,py=pt(x,y);c.circle(px,py,.5*mm,fill=1,stroke=0)
 c.restoreState()
 c.setFillColor(colors.black);c.setFont('OpenSans-Bold',10);c.drawString(202*mm,167*mm,'Nominal geometry')
 s=data['notch_mm']['southeast'];w=data['notch_mm']['west'];clear=data['notch_nominal_clearances_mm']
 entries=[f"Sheet: 100 x 100 x 0.10 mm",'4 identical patterns / 188 apertures',f"Local: 8.4 x 6.4 mm / 3 notches",f"Rounded EP coverage: {data['ep_coverage_percent']:.4f}%",f"Southeast: x{s['left_x']:.3f}, y{s['top_y']:.3f}",f"West: x{w['right_x']:.3f} / y{w['top_y']:.2f}..{w['bottom_y']:.2f}",f"Minimum metal border: {data['minimum_aperture_to_local_trim_mm']:.3f} mm",f"Minimum body margin: {data['minimum_fitted_body_clearance_mm']:.3f} mm",f"Minimum pad margin: {data['minimum_fitted_pad_clearance_mm']:.3f} mm",f"South cut: y{data['notch_mm']['south']['top_y']:.3f} mm",f"C202 pad to cut: {clear['C202_pad_to_cut']:.3f} mm",f"C202 fillet to cut: {clear['C202_assumed_fillet_to_cut']:.3f} mm",f"All-part fillet min: {data['minimum_assumed_fillet_clearance_mm']:.3f} mm"]
 c.setFont('OpenSans',8.5)
 for i,line in enumerate(entries):c.drawString(202*mm,(159-i*5)*mm,line)
 c.setFont('OpenSans-Bold',9);c.drawString(202*mm,92*mm,'Maximum-body basis')
 notes=['D303 max: 1.80 x 1.35 mm.','R201 max: 1.05 x 0.55 mm.','C201/C202/C208/C209 maximum:','1.70 x 0.90 mm (Samsung tables).','Other parts use conservative bounds.','','Pads also get +0.10 mm fillet bounds.','That allowance is an assumption;','placement/cutting/alignment are unqualified.']
 c.setFont('OpenSans',8)
 for i,line in enumerate(notes):c.drawString(202*mm,(86-i*4.4)*mm,line)
 c.setFont('OpenSans-Bold',8.5);c.drawString(14*mm,39*mm,'Source-PCB coordinates (mm, X right / Y down):')
 c.setFont('OpenSans',8)
 for i,(x,y) in enumerate(poly):
  col=i//7;row=i%7;c.drawString((14+col*75)*mm,(33-row*3.0)*mm,f'{i+1:02d}    ({x:.3f}, {y:.3f})')
 c.setFont('OpenSans',7);c.drawString(172*mm,34*mm,'One-piece DXF/Gerber origin: PCB (6.8, 16.2).')
 c.drawString(172*mm,29*mm,'Local transform: X = PCB X - 6.8; Y = 16.2 - PCB Y.')
 c.drawString(172*mm,24*mm,'Top view, not mirrored. Cut centreline has zero kerf offset.')
 c.drawString(172*mm,19*mm,'Supplier must compensate cutting kerf and verify the thin border.')
 c.setFont('OpenSans',6.7);c.drawString(14*mm,8*mm,'Dimensions: Nexperia Fig.5; TE C-1879216; Samsung Size tables.  |  Source SHA256 '+data['source_pcb_sha256'][:16]+'...')
 c.save()
 final=out/(BASE+'_manual_stencil_review_drawing.pdf');merged=out/'merged_review_drawing.pdf';run(['pdfunite',str(final),str(supplement),str(merged)]);merged.replace(final)
 readme=f'''LOCAL CUT REVIEW PROPOSAL - NOT RELEASED FOR MANUFACTURE

This directory describes one finished local stencil for detailed inspection.
The main quotation package requests four completely separated finished local pieces from
one 100 x 100 mm source panel and includes the four-outline panel-coordinate DXF.
The native PCB and Gerber Edge.Cuts contain the actual fourteen-vertex metal outline.
F.Paste contains exactly one TMC pattern: 38 unchanged perimeter apertures and 9 R0.05 mm rounded EP windows.
EP window bounds remain 0.95 x 1.55 mm; coverage is {data['ep_coverage_percent']:.4f}% with rounded-corner area subtracted.
The DXF contains the same closed metal cut centreline, in millimetres, with no kerf offset.
DXF and Gerber origin: old local rectangle bottom-left, PCB coordinate (6.8,16.2).
Transform is X = PCB X - 6.8, Y = 16.2 - PCB Y; unmirrored top view.
Foil is 0.10 mm stainless steel. Outer bounding span is 8.4 x 6.4 mm.
Minimum metal border to a paste aperture is {data['minimum_aperture_to_local_trim_mm']:.3f} mm.
D303 uses the Figure 5 MAXIMUM 1.8 x 1.35 mm body, not the nominal 1.7 x 1.25 mm table entry.
R201 / C202 / R205 pad clearances are {clear['R201_pad_to_cut']:.3f} / {clear['C202_pad_to_cut']:.3f} / {clear['R205_pad_to_cut']:.3f} mm.
D303 maximum body clearance is {clear['D303_max_body_to_cut']:.3f} mm.
All fitted bodies and pads are tested for geometric overlap. Pads additionally get a 0.10 mm
per-edge assumed fillet envelope; its minimum remaining metal clearance is
{data['minimum_assumed_fillet_clearance_mm']:.3f} mm. The 0.10 mm is an engineering allowance, not a measured
or supplier-guaranteed fillet limit. Placement/cutting/alignment errors remain unqualified.
These are design allowances, not a guarantee after fabrication, placement or optical-alignment errors.
Supplier must review the thin metal border, compensate kerf, confirm precision-cut feasibility,
and quote this exact revised outline. The previous rectangle/cost estimate is not an approval.
Preserve all paste apertures at 1:1; no automatic widening, shrinking or EP repartition.
Do not print paste with the full 100 x 100 sheet over already fitted components.
All TMC thermal vias require epoxy filling, planarization and copper caps.
The local plate requires an external holder; do not assume free-hand registration or ordinary hand shearing.
No order is placed by this file. Source PCB SHA256: {data['source_pcb_sha256']}
'''
 (local/(stem+'_README.txt')).write_text(readme)
 archive=out/(stem+'.zip')
 with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for path in sorted(local.iterdir()):
   if path.suffix in ('.kicad_pcb','.gtp','.gm1','.dxf','.csv','.txt'):z.write(path,path.name)
 return {'finished_panel_dxf':str(finished_dxf),'native':str(native),'outline_dxf':str(dxf),'review_zip':str(archive),'notch_detail_pdf':str(supplement),'cut_coordinate_transform':{'origin_pcb_mm':[6.8,16.2],'X':'PCB_X - 6.8','Y':'16.2 - PCB_Y'},'cut_kerf_compensation_supplied':False}
