#!/usr/bin/python3
"""Build a REVIEW / COST-ONLY manual stencil from the current native PCB.

Run with /usr/bin/python3. Reads U2 copper and the closed Dwgs.User local trim
contour. The revised local plate spans 8.4 x 6.4 mm and has southeast, west and south notches for nearby fitted components.
Never edits the source PCB, its project, or its factory paste layer. Generates
a separate 100 x 100 mm source-panel stencil with four identical patterns.
Quotation scope includes four fully separated local pieces: one use + three spares.
"""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import csv
import hashlib
import json
import math
import shutil
import subprocess
import zipfile
import pcbnew as k
from stencil_outline import proposal
from augment_stencil import augment
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm as PTMM
from xml.sax.saxutils import escape

pdfmetrics.registerFont(TTFont('OpenSans','/usr/share/fonts/truetype/open-sans/OpenSans-Regular.ttf'))
pdfmetrics.registerFont(TTFont('OpenSans-Bold','/usr/share/fonts/truetype/open-sans/OpenSans-Bold.ttf'))

ROOT=Path(__file__).resolve().parent
HERE=Path(__file__).resolve().parent
BASE='TMC6460_R2_01'
PREFIX=BASE+'_MANUAL_STENCIL_100x100_COST_ONLY_NOT_FOR_MANUFACTURE'
THICKNESS=0.10
SHEET=100.0
EP_WINDOW_LOCAL=(0.95,1.55)
EP_WINDOW_CORNER_RADIUS=0.05
EP_WINDOW_GAP=0.30
LOCAL_PLATE_SIZE=(8.4,6.4)
PATTERN_CENTERS=((25.0,25.0),(75.0,25.0),(25.0,75.0),(75.0,75.0))

def vec(x,y):return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def xy(p):return (round(k.ToMM(p.x),6),round(k.ToMM(p.y),6))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rotate(x,y,a):
    a=math.radians(a)
    return x*math.cos(a)+y*math.sin(a), -x*math.sin(a)+y*math.cos(a)
def rectangle(center,size,angle):
    x,y=center;w,h=size
    return [(x+u,y+v) for u,v in [rotate(i*w/2,j*h/2,angle) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]]
def inside(p,poly):
    x,y=p;odd=False
    for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]):
        if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a:odd=not odd
    return odd
def segment_distance(p,a,b):
    px,py=p;ax,ay=a;bx,by=b
    dx,dy=bx-ax,by-ay
    t=max(0,min(1,((px-ax)*dx+(py-ay)*dy)/(dx*dx+dy*dy))) if dx or dy else 0
    return math.hypot(px-ax-t*dx,py-ay-t*dy)
def boundary_distance(p,poly):
    return min(segment_distance(p,a,b) for a,b in zip(poly,poly[1:]+poly[:1]))
def shape_boundary(d,n=64):
    x,y=d['center_board_mm'];w,h=d['size_mm'];a=d['angle_deg']
    if d['shape']=='circle':
        return [(x+w/2*math.cos(2*math.pi*i/n),y+h/2*math.sin(2*math.pi*i/n)) for i in range(n)]
    if d['shape']=='oval':
        # Capsule with straight central segment, then local->world transform.
        pts=[]
        if w>=h:
            r=h/2;shift=(w-h)/2
            for off,start in [(shift,-math.pi/2),(-shift,math.pi/2)]:
                pts += [(off+r*math.cos(start+math.pi*i/(n//2)),r*math.sin(start+math.pi*i/(n//2))) for i in range(n//2+1)]
        else:
            r=w/2;shift=(h-w)/2
            for off,start in [(shift,0),(-shift,math.pi)]:
                pts += [(r*math.cos(start+math.pi*i/(n//2)),off+r*math.sin(start+math.pi*i/(n//2))) for i in range(n//2+1)]
        return [(x+u,y+v) for u,v in [rotate(px,py,a) for px,py in pts]]
    return rectangle((x,y),(w,h),a)
def intersect(a,b,c,d):
    def orient(p,q,r):return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
    return orient(a,b,c)*orient(a,b,d)<-1e-12 and orient(c,d,a)*orient(c,d,b)<-1e-12
def polygon_intersects(a,b):
    return (any(inside(x,b) for x in a) or any(inside(x,a) for x in b)
            or any(intersect(p,q,r,s) for p,q in zip(a,a[1:]+a[:1]) for r,s in zip(b,b[1:]+b[:1])))

def get_contour(board,center):
    segs=[]
    for shape in board.GetDrawings():
        if shape.GetLayer()==k.Dwgs_User and shape.GetClass()=='PCB_SHAPE' and shape.GetShape()==k.SHAPE_T_SEGMENT:
            segs.append((xy(shape.GetStart()),xy(shape.GetEnd())))
    loops=[]
    while segs:
        a,b=segs.pop(0);poly=[a,b]
        while poly[-1]!=poly[0]:
            found=next((i for i,(p,q) in enumerate(segs) if poly[-1] in (p,q)),None)
            if found is None:break
            p,q=segs.pop(found);poly.append(q if p==poly[-1] else p)
        if len(poly)>3 and poly[0]==poly[-1]:loops.append(poly[:-1])
    candidates=[p for p in loops if inside(center,p)]
    if len(candidates)!=1:raise RuntimeError('Expected one closed Dwgs.User local stencil contour enclosing U2; got '+str(len(candidates)))
    return candidates[0]

def shape_name(value):
    return {k.PAD_SHAPE_RECT:'rect',k.PAD_SHAPE_ROUNDRECT:'roundrect',k.PAD_SHAPE_OVAL:'oval',k.PAD_SHAPE_CIRCLE:'circle'}[value]

def aperture(number,kind,center,size,angle,shape='rect',radius=0):
    w,h=size
    if shape=='circle':area=math.pi*w*h/4;perimeter=math.pi*w
    elif shape=='oval':
        m=min(w,h);area=m*(max(w,h)-m)+math.pi*m*m/4;perimeter=2*(max(w,h)-m)+math.pi*m
    else:area=w*h-(4-math.pi)*radius**2;perimeter=2*(w+h)-(8-2*math.pi)*radius
    return {'number':str(number),'kind':kind,'center_board_mm':list(center),'size_mm':list(size),'angle_deg':angle,
            'shape':shape,'corner_radius_mm':radius,'area_mm2':area,'area_ratio':area/(perimeter*THICKNESS),
            'aspect_ratio':min(size)/THICKNESS}

def add_shape_line(board,a,b,layer,width=0.05):
    s=k.PCB_SHAPE();s.SetShape(k.SHAPE_T_SEGMENT);s.SetStart(vec(*a));s.SetEnd(vec(*b));s.SetWidth(k.FromMM(width));s.SetLayer(layer);board.Add(s)

def add_text(board,text,x,y,layer=k.Dwgs_User,size=1):
    t=k.PCB_TEXT(board);t.SetText(text);t.SetPosition(vec(x,y));t.SetTextSize(vec(size,size));t.SetTextThickness(k.FromMM(0.15));t.SetLayer(layer);board.Add(t)

def run(cmd):
    r=subprocess.run(cmd,capture_output=True,text=True)
    if r.returncode:raise RuntimeError(' '.join(cmd)+'\n'+r.stdout+r.stderr)
    return r.stdout+r.stderr

def pdf_pattern(c,aps,offset,scale,view_origin,contour=None,ep=None,courtyards=None):
    # Coordinates are unmirrored top view, source PCB y down. Drawing canvas y up.
    ox,oy=offset;vx,vy=view_origin
    def p(x,y):return ((ox+(x-vx)*scale)*PTMM,(oy-(y-vy)*scale)*PTMM)
    if courtyards:
        c.setStrokeColor(colors.HexColor('#d3d7dc'));c.setFillColor(colors.HexColor('#f7f8f9'));c.setLineWidth(.3)
        for box in courtyards:
            pts=box['polygon'];path=c.beginPath();path.moveTo(*p(*pts[0]))
            for q in pts[1:]:path.lineTo(*p(*q))
            path.close();c.drawPath(path,stroke=1,fill=1)
    if ep:
        pts=rectangle(ep['center_board_mm'],ep['size_mm'],ep['angle_deg'])
        c.setStrokeColor(colors.HexColor('#999999'));c.setLineWidth(.5);path=c.beginPath();path.moveTo(*p(*pts[0]))
        for q in pts[1:]:path.lineTo(*p(*q))
        path.close();c.drawPath(path,stroke=1,fill=0)
    for d in aps:
        x,y=p(*d['center_board_mm']);w,h=[n*scale*PTMM for n in d['size_mm']]
        c.saveState();c.translate(x,y);c.rotate(d['angle_deg'])
        c.setFillColor(colors.HexColor('#c53030') if d['kind']=='registration' else colors.black)
        if d['shape']=='circle':c.ellipse(-w/2,-h/2,w/2,h/2,fill=1,stroke=0)
        elif d['shape']=='oval':c.roundRect(-w/2,-h/2,w,h,min(w,h)/2,fill=1,stroke=0)
        elif d['shape']=='roundrect':c.roundRect(-w/2,-h/2,w,h,d['corner_radius_mm']*scale*PTMM,fill=1,stroke=0)
        else:c.rect(-w/2,-h/2,w,h,fill=1,stroke=0)
        c.restoreState()
    if contour:
        c.setStrokeColor(colors.HexColor('#1e5db7'));c.setLineWidth(.7);c.setDash(2,1)
        path=c.beginPath();path.moveTo(*p(*contour[0]))
        for q in contour[1:]:path.lineTo(*p(*q))
        path.close();c.drawPath(path,stroke=1,fill=0);c.setDash()

def render_drawing(path,data):
    c=canvas.Canvas(str(path),pagesize=landscape(A4));W,H=landscape(A4)
    c.setTitle(BASE+' manual stencil - review and quotation geometry')
    c.setFont('OpenSans-Bold',17);c.drawString(14*PTMM,194*PTMM,'TMC6460 R2-01 / manual stencil')
    c.setFont('OpenSans-Bold',10);c.setFillColor(colors.HexColor('#b42318'));c.drawString(14*PTMM,186*PTMM,'REVIEW / COST ONLY - NOT FOR MANUFACTURE')
    c.setFillColor(colors.black);c.setFont('OpenSans',9)
    c.drawString(14*PTMM,179*PTMM,'One source panel; FOUR SEPARATED PIECES requested: one use + three spares. Top view, not mirrored.')
    c.setFont('OpenSans-Bold',10);c.drawString(15*PTMM,167*PTMM,'100 x 100 mm source panel / 1:1 drawing')
    c.setStrokeColor(colors.black);c.setLineWidth(.5);c.rect(15*PTMM,57*PTMM,100*PTMM,100*PTMM)
    for pattern in data['patterns']:
        sx,sy=pattern['center_sheet_mm']
        pdf_pattern(c,data['pattern_apertures'],(15+sx,157-sy),1,data['tmc_center_board_mm'],contour=data['local_contour_board_mm'])
        c.setFont('OpenSans',7.5);c.setFillColor(colors.HexColor('#1e5db7'))
        c.drawCentredString((15+sx)*PTMM,(157-sy-9)*PTMM,pattern['id']+' / '+pattern['role'])
    c.setFillColor(colors.black)
    c.setFont('OpenSans',8);c.drawString(15*PTMM,51*PTMM,'Foil: 0.10 mm stainless steel; four cut pieces requested.')
    c.drawString(15*PTMM,46*PTMM,'47 openings per pattern; 188 openings per sheet.')
    c.drawString(15*PTMM,41*PTMM,'Blue outlines: finished cuts; separate DXF defines them.')
    c.setFont('OpenSans-Bold',10);c.drawString(132*PTMM,167*PTMM,'Local plate and apertures / 8:1 detail')
    contour=data['local_contour_board_mm'];xs=[p[0] for p in contour];ys=[p[1] for p in contour]
    mid=((min(xs)+max(xs))/2,(min(ys)+max(ys))/2)
    pdf_pattern(c,data['pattern_apertures'],(208,130),8,mid,contour=contour,ep=data['ep_copper'])
    # Pin 1 marker is drawing-only and is deliberately not a laser aperture.
    p1=next(d for d in data['pattern_apertures'] if d['number']=='1' and d['kind']=='peripheral')
    p1x=208+(p1['center_board_mm'][0]-mid[0])*8;p1y=130-(p1['center_board_mm'][1]-mid[1])*8
    c.setFillColor(colors.HexColor('#1e5db7'));c.setFont('OpenSans-Bold',8);c.drawString((p1x-2)*PTMM,(p1y-8)*PTMM,'1')
    c.setFillColor(colors.black);c.setFont('OpenSans',9)
    lines=[
        'Black: paste apertures. No pin-registration holes.' if not data['registration_hole_count'] else 'Black: paste apertures. Red: registration holes.',
        'Blue dashed: required finished cut contour for quotation.',
        '38 perimeter apertures: 0.25 x 0.75 mm, R0.05, 1:1.',
        f"EP: nine 1.55 x 0.95 mm windows, R{EP_WINDOW_CORNER_RADIUS:.2f}; 0.30 mm webs.",
        f"EP coverage: {data['ep_coverage_percent']:.2f}%; foil t = 0.10 mm.",
        f"Minimum peripheral area ratio: {data['minimum_peripheral_area_ratio']:.3f}.",
        f"Window area ratio: {data['window_area_ratio']:.3f}; aspect ratio: 9.5.",
        f"Local outline span: {max(xs)-min(xs):.2f} x {max(ys)-min(ys):.2f} mm.",
        f"Minimum aperture-to-trim border: {data['minimum_aperture_to_local_trim_mm']:.3f} mm.",
        f"Three notches: SE, west and C202 south (y{data['notch_mm']['south']['top_y']:.3f}).",
    ]
    for i,line in enumerate(lines):c.drawString(132*PTMM,(90-i*5)*PTMM,line)
    c.setFillColor(colors.HexColor('#b42318'));c.setFont('OpenSans-Bold',9)
    c.drawString(15*PTMM,34*PTMM,'ALIGNMENT / HOLDING UNDER REVIEW: microscope alignment and an external holder are required.')
    c.setFont('OpenSans',8.5)
    c.drawString(15*PTMM,28*PTMM,'No alignment ears or PCB pin holes. Fixture support and repeatability are not yet established.')
    c.drawString(15*PTMM,23*PTMM,'Supplier to fully separate, edge-finish and protect FOUR notched pieces. Exact-cut quotation/acceptance is pending.')
    c.drawString(15*PTMM,18*PTMM,'EP thermal vias require epoxy fill, planarization and copper caps. Generic plugging or tenting is not sufficient.')
    c.setFillColor(colors.HexColor('#555555'));c.setFont('OpenSans',7)
    c.drawString(15*PTMM,10*PTMM,'Source SHA256 '+data['source_pcb_sha256'][:20]+'... / Geometry snapshot '+data['generated_utc'])
    c.showPage()
    c.setFont('OpenSans-Bold',15);c.setFillColor(colors.black);c.drawString(15*PTMM,193*PTMM,'Manufacturing notes and geometry review')
    entries=[
      ('Quotation only', 'Quote one 100 x 100 x 0.10 mm source panel and deliver FOUR fully separated notched pieces. Include finished-contour cutting, edge finishing and protective packing. The previous USD 3.10 panel indication is historical; the new full total is pending.'),
      ('Aperture processing', 'Preserve all four patterns and 188 F.Paste apertures at 1:1, including R0.05 EP corners. Do not rearrange, mirror, shrink, extend or repartition them.'),
      ('Alignment', 'No pin-registration holes. Align the apertures to the PCB pads under a microscope, then hold the local plate with an external holder.'),
      ('Outer shape', 'Edge.Cuts defines only the 100 x 100 mm source panel. The separate FINISHED_CUT DXF contains four required notched finished outlines. Dimensions refer to retained pieces; the supplier must compensate kerf.'),
      ('Local plates', f"Each plate spans 8.4 x 6.4 mm, with southeast, west and south notches. The recalculated minimum aperture border is {data['minimum_aperture_to_local_trim_mm']:.3f} mm; precision cutting review is required."),
      ('Foil handling', 'Include complete separation, edge finishing and protective packing. Identify pieces on packaging only. Do not substitute an uncut panel or retained tabs. Burrs, flatness and holder repeatability need process acceptance.'),
      ('Paste window design', f"Nine R{EP_WINDOW_CORNER_RADIUS:.2f} rounded windows cover {data['ep_coverage_percent']:.4f}% of EP copper. The rounded-corner area is subtracted exactly. This is a process design, not a solder-joint qualification."),
      ('Via process', 'The PCB thermal vias under EP require nonconductive epoxy fill, planarization and copper caps. Do not substitute mask plugging or tenting.'),
      ('Via review', f"This source snapshot has {len(data['thermal_vias_currently_under_EP'])} via centers in EP. No via apertures are generated; verify the specified fill/cap finish before printing."),
      ('Assembly', 'This hand stencil is separate from the factory PCBA stencil. U2 has no factory paste openings. A second reflow needs a measured component/paste thermal profile.'),
    ]
    y=180
    for heading,body in entries:
        c.setFont('OpenSans-Bold',9);c.drawString(15*PTMM,y*PTMM,heading)
        c.setFont('OpenSans',8.5)
        # Fixed-width word wrap, keeping line lengths comfortably on A4 landscape.
        words=body.split();lines=[];line=''
        for word in words:
            if c.stringWidth(line+' '+word,'OpenSans',8.5)>235*PTMM:
                lines.append(line);line=word
            else:line=(line+' '+word).strip()
        if line:lines.append(line)
        for i,line in enumerate(lines):c.drawString(15*PTMM,(y-4-i*4)*PTMM,line)
        y-=max(13,9+len(lines)*4)
    c.setFont('OpenSans-Bold',9);c.drawString(15*PTMM,41*PTMM,'Source guidance (general process guidance; not a TMC6460-specific stencil qualification)')
    c.setFont('OpenSans',7)
    source_labels=['Nexperia PMEG4010CEJ maximum body','Samsung CL10A105KB8NNN dimensions','Samsung CL10A225KO8NNN dimensions','Samsung CL10B473KB8NNN dimensions','Analog Devices QFN assembly / stencil guidance','JLCPCB: stencil opening process','JLCPCB: stencil order instructions','JLCPCB: stencil manufacturing capability','JLCPCB: filled / capped via-in-pad process','JLCPCB: stencil additional charges','JLCPCB: multiple designs on one stencil']
    for i,item in enumerate(data['sources']):
        x=15+(i%2)*134;y=36-(i//2)*4
        label=str(i+1)+'. '+source_labels[i]
        c.setFillColor(colors.HexColor('#1e5db7'));c.drawString(x*PTMM,y*PTMM,label)
        c.linkURL(item['url'],(x*PTMM,(y-1)*PTMM,(x+125)*PTMM,(y+3)*PTMM),relative=0,thickness=0)
    c.save()

def render_svg(path,data):
    # Exact millimetre canvas; all four unmirrored patterns on one stock sheet.
    cx,cy=data['tmc_center_board_mm']
    lines=['<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="100mm" viewBox="0 0 100 100">',
           '<title>TMC6460 R2 manual stencil - REVIEW / COST ONLY</title>',
           '<rect x="0.025" y="0.025" width="99.95" height="99.95" fill="white" stroke="black" stroke-width="0.05"/>']
    for d in data['apertures']:
        x,y=d['center_sheet_mm'];w,h=d['size_mm'];radius=d['corner_radius_mm']
        if d['shape'] in ('oval','circle'):radius=min(w,h)/2
        color='#c53030' if d['kind']=='registration' else '#000000'
        lines.append(f'<rect x="{-w/2:.6f}" y="{-h/2:.6f}" width="{w:.6f}" height="{h:.6f}" rx="{radius:.6f}" fill="{color}" transform="translate({x:.6f} {y:.6f}) rotate({-d["angle_deg"]:.6f})"/>')
    for pattern in data['patterns']:
        sx,sy=pattern['center_sheet_mm']
        points=' '.join(f'{x:.6f},{y:.6f}' for x,y in pattern['local_contour_sheet_mm'])
        lines.append(f'<polygon points="{points}" fill="none" stroke="#1e5db7" stroke-width="0.08" stroke-dasharray="0.4 0.25"/>')
        lines.append(f'<text x="{sx:.6f}" y="{sy+9:.6f}" text-anchor="middle" font-family="sans-serif" font-size="2" fill="#1e5db7">{escape(pattern["id"]+" / "+pattern["role"])}</text>')
    lines.append('</svg>');path.write_text('\n'.join(lines)+'\n')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--board',type=Path,required=True);ap.add_argument('--out',type=Path,default=ROOT/'output');args=ap.parse_args()
    out=args.out.resolve();out.mkdir(parents=True,exist_ok=True);gdir=out/'gerbers';gdir.mkdir(exist_ok=True)
    source_bytes=args.board.read_bytes();source_hash=hashlib.sha256(source_bytes).hexdigest()
    # Loading this read-only snapshot also prevents a concurrent save from giving
    # us a mixture of source revisions. No KiCad CLI touches the active project.
    snapshot=out/'source_snapshot.kicad_pcb';snapshot.write_bytes(source_bytes)
    board=k.LoadBoard(str(snapshot));fps={fp.GetReference():fp for fp in board.GetFootprints()};tmc=fps['U2']
    center=xy(tmc.GetPosition());contour=get_contour(board,center);pads={p.GetNumber():p for p in tmc.Pads()}
    outline_proposal=proposal(board)
    edge_set=lambda pts:{frozenset((tuple(a),tuple(z))) for a,z in zip(pts,pts[1:]+pts[:1])}
    assert edge_set(contour)==edge_set(outline_proposal['contour']), 'Board guide does not match the placed components; re-run apply_stencil_outline.py.'
    contour_size=[round(max(p[i] for p in contour)-min(p[i] for p in contour),6) for i in (0,1)]
    assert len(contour)==14 and all(abs(a-b)<1e-6 for a,b in zip(contour_size,LOCAL_PLATE_SIZE)), 'Expected revised 8.4 x 6.4 mm local outline with fourteen-point southeast, west and south notches.'
    assert all(a[0]==b[0] or a[1]==b[1] for a,b in zip(contour,contour[1:]+contour[:1])), 'Local cut guide must have axis-aligned edges.'
    assert not any(ref in fps for ref in ('H1','H2')), 'Final R2 optical stencil must not contain legacy pin-registration holes.'
    assert set(pads)=={str(n) for n in range(1,40)},'Expected verified 39-pad TMC6460 footprint.'
    assert all(not p.GetLayerSet().Contains(k.F_Paste) for p in pads.values()),'Factory TMC F.Paste must remain absent.'
    ep_pad=pads['39'];ep=aperture('39','copper',xy(ep_pad.GetPosition()),xy(ep_pad.GetSize()),ep_pad.GetOrientationDegrees(),shape_name(ep_pad.GetShape()),k.ToMM(ep_pad.GetRoundRectCornerRadius()))
    assert all(abs(a-b)<1e-5 for a,b in zip(ep['size_mm'],[3.65,5.60])),'Unexpected EP dimensions.'
    aps=[]
    for n in range(1,39):
        p=pads[str(n)];size=xy(p.GetSize());assert sorted(size)==[0.25,0.75],(n,size)
        assert p.GetShape()==k.PAD_SHAPE_ROUNDRECT and abs(k.ToMM(p.GetRoundRectCornerRadius())-.05)<1e-6, 'Unexpected peripheral pad rounding.'
        aps.append(aperture(n,'peripheral',xy(p.GetPosition()),size,p.GetOrientationDegrees(),shape_name(p.GetShape()),k.ToMM(p.GetRoundRectCornerRadius())))
    for row in range(3):
        for col in range(3):
            lx=(col-1)*(EP_WINDOW_LOCAL[0]+EP_WINDOW_GAP);ly=(row-1)*(EP_WINDOW_LOCAL[1]+EP_WINDOW_GAP)
            dx,dy=rotate(lx,ly,ep['angle_deg']);ex,ey=ep['center_board_mm']
            aps.append(aperture('39_'+str(row*3+col+1),'ep_window',(ex+dx,ey+dy),EP_WINDOW_LOCAL,ep['angle_deg'],'roundrect',EP_WINDOW_CORNER_RADIUS))
    # Keep the 47-feature canonical pattern in PCB coordinates. Each full-sheet
    # copy is a pure translation; no rotation, mirroring or rescaling is allowed.
    patterns=[];sheet_aps=[]
    for index,sheet_center in enumerate(PATTERN_CENTERS,1):
        pattern_id='P'+str(index)
        shift=lambda p:[round(p[i]-center[i]+sheet_center[i],6) for i in (0,1)]
        patterns.append({'id':pattern_id,'role':'USE' if index==1 else 'SPARE '+str(index-1),
                         'center_sheet_mm':list(sheet_center),
                         'local_contour_sheet_mm':[shift(p) for p in contour],
                         'paste_aperture_count':len(aps)})
        for d in aps:
            sheet_aps.append({**d,'number':pattern_id+'_'+d['number'],
                              'source_number':d['number'],'pattern_id':pattern_id,
                              'center_sheet_mm':shift(d['center_board_mm'])})
    assert len(aps)==47 and len(sheet_aps)==188
    contained=all(inside(p,contour) for d in aps for p in shape_boundary(d))
    assert contained,'At least one aperture is outside the current local trim contour.'
    registration=[d for d in aps if d['kind']=='registration']
    for d in registration:
        d['minimum_ligament_to_local_trim_mm']=min(boundary_distance(p,contour) for p in shape_boundary(d))
    byref={}  # Inspect every fitted front-side footprint independently of BOM paths.
    courtyards=[];collision=[]
    for ref,fp in fps.items():
        if ref=='U2' or ref.startswith('TP') or fp.GetLayer()!=k.F_Cu:continue
        courtyard_layers=k.LSET();courtyard_layers.AddLayer(k.F_CrtYd)
        bb=fp.GetLayerBoundingBox(courtyard_layers)
        if bb.GetWidth()<=0 or bb.GetHeight()<=0:continue
        x,y=xy(bb.GetPosition());w,h=xy(bb.GetSize());poly=[(x,y),(x+w,y),(x+w,y+h),(x,y+h)]
        # Layer bounding boxes are conservative for rotated/nonrectangular parts.
        item={'ref':ref,'polygon':poly,'conservative_axis_aligned_bbox':True}
        if polygon_intersects(contour,poly):collision.append(ref)
        if min(math.hypot(px-center[0],py-center[1]) for px,py in poly)<12:courtyards.append(item)
    vias=[]
    for track in board.GetTracks():
        if track.GetClass()!='PCB_VIA':continue
        p=xy(track.GetPosition())
        if inside(p,rectangle(ep['center_board_mm'],ep['size_mm'],ep['angle_deg'])):
            vias.append({'center_mm':p,'drill_mm':k.ToMM(track.GetDrillValue()),'copper_diameter_mm':k.ToMM(track.GetWidth(k.F_Cu)),'net':track.GetNetname()})
    wins=[d for d in aps if d['kind']=='ep_window'];peripheral=[d for d in aps if d['kind']=='peripheral']
    for v in vias:
        drill=aperture('via','check',v['center_mm'],[v['drill_mm']]*2,0,'circle')
        v['paste_window_overlaps']=[w['number'] for w in wins if polygon_intersects(shape_boundary(drill),shape_boundary(w))]
    courtyard_distances=[]
    for item in courtyards:
        dist=min(boundary_distance(p,item['polygon']) for p in contour)
        dist=min(dist,min(boundary_distance(p,contour) for p in item['polygon']))
        courtyard_distances.append({'ref':item['ref'],'distance_mm':round(dist,6)})
    courtyard_distances.sort(key=lambda item:(item['distance_mm'],item['ref']))
    def polygon_distance(a,b):
        return min(min(boundary_distance(p,b) for p in a),min(boundary_distance(p,a) for p in b))
    fitted_clearances={}
    for ob in outline_proposal['all_fitted_obstacles']:
        body=ob['body_polygon'];pads_obs=[d['polygon'] for d in ob['pads']];fillets=[d['assumed_fillet_polygon'] for d in ob['pads']]
        fitted_clearances[ob['reference']]={'body_mm':polygon_distance(contour,body),
           'minimum_pad_mm':min((polygon_distance(contour,p) for p in pads_obs),default=None),
           'body_intersection':polygon_intersects(contour,body),
           'pad_intersection':any(polygon_intersects(contour,p) for p in pads_obs),
           'assumed_fillet_extension_mm':.10,'minimum_assumed_fillet_mm':min((polygon_distance(contour,p) for p in fillets),default=None),'assumed_fillet_intersection':any(polygon_intersects(contour,p) for p in fillets),
           'body_basis':ob['body_basis']}
    assert not any(c['body_intersection'] or c['pad_intersection'] or c['assumed_fillet_intersection'] for c in fitted_clearances.values()), 'Local stencil overlaps a fitted component body, pad, or assumed 0.10 mm fillet envelope.'
    assert all(c['body_mm']>0 and (c['minimum_pad_mm'] is None or c['minimum_pad_mm']>0) for c in fitted_clearances.values()), 'No positive physical margin to fitted bodies/pads.'
    quote_source=ROOT/'review/jlc_catalog_estimate.json'
    quote=json.loads(quote_source.read_text()) if quote_source.exists() else {}
    manual_quote=next((item for item in quote.get('line_items',[]) if item['item']=='1 shipped manual TMC stencil'),{})
    data={'status':'REVIEW / COST ONLY - NOT FOR MANUFACTURE','order_authorized':False,'generated_utc':datetime.now(timezone.utc).isoformat(),
       'source_pcb':str(args.board.resolve()),'source_pcb_sha256':source_hash,'native_tmc_orientation_deg':tmc.GetOrientationDegrees(),
       'baseline':'RP1 S2 plus T1 manufacturer-review corrections; source U2 copper is unchanged, EP paste windows now have R0.05 mm corners, and the local outline follows the current source PCB.',
       'foil_size_mm':[100,100],'foil_thickness_mm':THICKNESS,'material':'stainless steel; frameless',
       'sheet_quantity':1,'delivered_piece_quantity_requested':4,'delivery_scope':'Four completely separated notched local plates from one source panel; cutting, edge finishing and protective packing requested for quotation.','cut_quote_scope_provenance':json.loads((HERE/'cut_quote_scope.json').read_text()),'pattern_count':len(patterns),'unique_design_count':1,'spare_pattern_count':3,
       'top_view_unmirrored':True,'tmc_center_board_mm':center,'pattern_centers_sheet_mm':[list(p) for p in PATTERN_CENTERS],
       'patterns':patterns,'pattern_apertures':aps,
       'factory_tmc_has_paste':False,'peripheral_aperture_count':38*len(patterns),'ep_window_count':9*len(patterns),
       'pattern_peripheral_aperture_count':38,'pattern_ep_window_count':9,'pattern_aperture_count':len(aps),
       'registration_hole_count':len(registration)*len(patterns),
       'total_laser_feature_count':len(sheet_aps)+len(patterns),'paste_laser_feature_count':len(sheet_aps),'finished_cut_contour_count':len(patterns),'laser_feature_count_note':'188 paste apertures plus four finished local outlines; source-stock outer edge is not included.','paste_aperture_count':len(sheet_aps),'ep_copper':ep,
       'ep_coverage_percent':100*sum(d['area_mm2'] for d in wins)/ep['area_mm2'],
       'local_geometry_metrics_scope':'One canonical pattern on the source PCB; repeated by translation only at four sheet centers.',
       'peripheral_aperture_area_mm2':peripheral[0]['area_mm2'],'ep_copper_area_mm2':ep['area_mm2'],
       'pattern_ep_window_open_area_mm2':sum(d['area_mm2'] for d in wins),
       'ep_window_total_open_area_mm2':len(patterns)*sum(d['area_mm2'] for d in wins),
       'pattern_paste_open_area_mm2':sum(d['area_mm2'] for d in aps),
       'total_paste_open_area_mm2':sum(d['area_mm2'] for d in sheet_aps),
       'minimum_peripheral_area_ratio':min(d['area_ratio'] for d in peripheral),'window_area_ratio':wins[0]['area_ratio'],
       'minimum_peripheral_aspect_ratio':min(d['aspect_ratio'] for d in peripheral),'window_aspect_ratio':wins[0]['aspect_ratio'],
       'ep_window_corner_radius_mm':EP_WINDOW_CORNER_RADIUS,'ep_window_area_formula':'w*h - (4-pi)*r^2','ep_window_gap_mm':EP_WINDOW_GAP,'ep_window_pitch_local_mm':[d+EP_WINDOW_GAP for d in EP_WINDOW_LOCAL],
       'ep_window_to_ep_copper_border_local_mm':[(ep['size_mm'][i]-3*EP_WINDOW_LOCAL[i]-2*EP_WINDOW_GAP)/2 for i in (0,1)],
       'local_plate_size_mm':contour_size,'local_plate_cut_tolerance_mm':None,
       'local_contour_board_mm':contour,'local_contour_source':'closed Dwgs.User polygon in current PCB',
       'minimum_registration_ligament_mm':min((d['minimum_ligament_to_local_trim_mm'] for d in registration),default=None),
       'minimum_aperture_to_local_trim_mm':min(boundary_distance(p,contour) for d in aps if d['kind']!='registration' for p in shape_boundary(d)),
       'all_openings_inside_local_contour':contained,'conservative_courtyard_intersections':collision,'nearby_courtyards':courtyards,
       'closest_courtyard_bbox_distances_mm':courtyard_distances[:8],
       'courtyard_distance_interpretation':'Footprint courtyard-box clearance is not a tolerance-qualified component body or holder clearance.',
       'thermal_vias_currently_under_EP':vias,'thermal_via_process_required':'Nonconductive epoxy fill, planarization and copper cap for all EP thermal vias; mask plugging/tenting is not a substitute.',
       'thermal_via_process_confirmed_on_manufactured_board':False,
       'price_observation':{'base_sheet_usd':None,'basis':'Requote required for revised notch; earlier quote is historical only','source_file':str(quote_source),'date_utc':quote.get('date_utc'),
           'four_pattern_price_status':'Updated file review and custom notched-outline quote pending; do not reuse the previous price as an accepted manufacturing quote.',
           'aperture_surcharge_threshold':5000,'expected_aperture_surcharge_usd':None,
           'expected_customer_panelization_surcharge_usd':None,'quoted_supply':'Four fully separated notched pieces from one 100x100 source panel; supplier response pending','historical_uncut_panel_indication_usd':3.10,
           'custom_cutout_acceptance_confirmed':False,'custom_cutout_surcharge_usd':None,'includes_factory_pcba_stencil':False},
       'custom_outline_accepted':False,'revision':'RP1_S2_T1_ROUNDED_EP_NOTCHED_LOCAL_PLATE',
       'notch_mm':{'southeast':outline_proposal['southeast'],'west':outline_proposal['west'],'south':outline_proposal['south']},
       'nearby_actual_obstacles':outline_proposal['obstacles'],'all_fitted_obstacles':outline_proposal['all_fitted_obstacles'],'fitted_part_clearances':fitted_clearances,'minimum_fitted_body_clearance_mm':min(c['body_mm'] for c in fitted_clearances.values()),'minimum_fitted_pad_clearance_mm':min(c['minimum_pad_mm'] for c in fitted_clearances.values() if c['minimum_pad_mm'] is not None),'assumed_fillet_extension_mm':.10,'minimum_assumed_fillet_clearance_mm':min(c['minimum_assumed_fillet_mm'] for c in fitted_clearances.values() if c['minimum_assumed_fillet_mm'] is not None),'fillet_model_note':'Rectangular pad envelopes are expanded by 0.10 mm per edge for a conservative nominal fillet allowance. This is an engineering assumption, not a measured or supplier-guaranteed fillet limit.',
       'notch_nominal_clearances_mm':{'U2_aperture_13_to_cut':round(outline_proposal['southeast']['top_y']-14.625,6),'R201_pad_to_cut':round(fitted_clearances['R201']['minimum_pad_mm'],6),'R205_pad_to_cut':round(fitted_clearances['R205']['minimum_pad_mm'],6),'D303_max_body_to_cut':round(fitted_clearances['D303']['body_mm'],6),'C202_pad_to_cut':round(fitted_clearances['C202']['minimum_pad_mm'],6),'C202_assumed_fillet_to_cut':round(fitted_clearances['C202']['minimum_assumed_fillet_mm'],6),'TMC_left_aperture_to_cut':round(7.205-outline_proposal['west']['right_x'],6)},
       'notch_clearance_definition':'Part and aperture distances are shortest Euclidean distances to the complete local contour, not only a chosen straight edge. Nominal notch design offsets are separately recorded.','nominal_notch_design_offsets_mm':outline_proposal['nominal_allowances_mm'],'notch_allowance_note':'These are nominal geometric distances, not guaranteed manufacturing or alignment margins. PCB component placement, solder fillets, foil cutting, flatness and manual alignment tolerances have not been combined.','alignment_method':'Microscope alignment, held by an external holder; repeatability unqualified.','apertures':sheet_aps,
       'sources':[
         {'url':'https://assets.nexperia.com/documents/data-sheet/PMEG4010CEJ.pdf','use':'D303 SOD323F maximum body envelope for the west notch.'},
         {'url':'https://product.samsungsem.com/mlcc/CL10A105KB8NNN.do','use':'C201/C208 maximum body 1.70 x 0.90 mm from stated dimensional tolerances.'},
         {'url':'https://product.samsungsem.com/mlcc/CL10A225KO8NNN.do','use':'C202 maximum body 1.70 x 0.90 mm.'},
         {'url':'https://product.samsungsem.com/mlcc/CL10B473KB8NNN.do','use':'C209 maximum body 1.70 x 0.90 mm.'},
         {'url':'https://www.analog.com/en/resources/app-notes/smt-assembly-and-pcb-design-guidelines-for-maxims-standard-wirebonded-quad-flatpack.html','use':'General QFN recommendation: rounded EP windows, 50-80% coverage, approximately 4 mil foil with 1:1 perimeter apertures and area ratio greater than 0.66.'},
         {'url':'https://jlcpcb.com/help/article/opening-process-standard-of-stencil','use':'Default aperture changes require an explicit exact-paste-geometry remark.'},
         {'url':'https://jlcpcb.com/help/article/instructions-for-stencil-order','use':'0.10 mm thickness and customized frameless size are offered; special local outline still requires review.'},
         {'url':'https://jlcpcb.com/capabilities/pcb-stencil-manufacturing','use':'Official stencil thickness and aperture tolerances; the local metal border and manual alignment still require process qualification.'},
         {'url':'https://jlcpcb.com/help/article/via-in-pad-pofv-guide','use':'Epoxy-filled, planarized and copper-capped via-in-pad process; not generic mask plugging.'},
         {'url':'https://jlcpcb.com/help/article/when-will-additional-charges-apply-to-smt-stencils','use':'No aperture-count surcharge up to 5000 openings; customer panel up to four designs free; cutting is extra. Updated 2026-11-27.'},
         {'url':'https://jlcpcb.com/help/article/combine-multiple-pcb-designs-onto-one-smt-stencil','use':'Customer-arranged panel and preservation of supplied layout. Updated 2026-10-19.'}],
       'open_issues':['External holder and optical alignment process remain under review; repeatability is not specified.',
                      'Full 100 x 100 sheet cannot lie flush on this populated board. Use the newly notched local outline; supplier precision cutting acceptance is required.',
                      'Final board must retain epoxy-filled, planarized and copper-capped EP thermal vias; confirm the manufactured finish before paste printing.',
                      'The old raw-sheet quote does not confirm the revised southeast notch, its narrow border, cutting tolerance or cost.',
                      'Final aperture/window solder-print process requires inspection and validation.']}
    if collision:data['open_issues'].append('Conservative courtyard overlap candidates: '+', '.join(collision)+'. Check actual body clearance and jig contact before release.')
    stencil=k.BOARD();stencil.SetCopperLayerCount(2);stencil.GetDesignSettings().SetBoardThickness(k.FromMM(THICKNESS));stencil.GetDesignSettings().SetAuxOrigin(vec(0,100))
    footprint=k.FOOTPRINT(stencil);footprint.SetReference('STENCIL');footprint.SetValue('MANUAL_STENCIL_COST_ONLY');footprint.SetPosition(vec(0,0));footprint.Reference().SetVisible(False);footprint.Value().SetVisible(False)
    for d in sheet_aps:
        pad=k.PAD(footprint);pad.SetNumber(d['number']);pad.SetAttribute(k.PAD_ATTRIB_SMD)
        pad.SetShape({'rect':k.PAD_SHAPE_RECT,'roundrect':k.PAD_SHAPE_ROUNDRECT,'oval':k.PAD_SHAPE_OVAL,'circle':k.PAD_SHAPE_CIRCLE}[d['shape']]);pad.SetSize(vec(*d['size_mm']));pad.SetPosition(vec(*d['center_sheet_mm']));pad.SetOrientation(k.EDA_ANGLE(d['angle_deg'],k.DEGREES_T))
        if d['shape']=='roundrect':pad.SetRoundRectRadiusRatio(d['corner_radius_mm']/min(d['size_mm']))
        layers=k.LSET();layers.AddLayer(k.F_Paste);pad.SetLayerSet(layers);footprint.Add(pad)
    stencil.Add(footprint)
    square=[(0,0),(100,0),(100,100),(0,100)]
    for a,b in zip(square,square[1:]+square[:1]):add_shape_line(stencil,a,b,k.Edge_Cuts)
    for pattern in patterns:
        shifted=pattern['local_contour_sheet_mm']
        for a,b in zip(shifted,shifted[1:]+shifted[:1]):add_shape_line(stencil,a,b,k.Dwgs_User,0.08)
        sx,sy=pattern['center_sheet_mm']
        add_text(stencil,pattern['id']+' / '+pattern['role'],sx,sy+9,size=1)
    add_text(stencil,'COST ONLY / NOT FOR MANUFACTURE',50,10,size=1.3)
    add_text(stencil,'100 x 100 mm / 0.10 mm FOIL / TOP VIEW',50,13,size=1)
    add_text(stencil,'4 IDENTICAL PATTERNS / 188 APERTURES / 4 CUT PIECES REQUESTED',50,48,size=1)
    add_text(stencil,'LOCAL CONTOURS AND LABELS ARE DRAWING GUIDES ONLY',50,51,size=1)
    native=out/(BASE+'_manual_stencil.kicad_pcb');k.SaveBoard(str(native),stencil)
    log=run(['kicad-cli','pcb','export','gerbers','--output',str(gdir)+'/', '--layers','F.Paste,Edge.Cuts,Dwgs.User','--use-drill-file-origin','--no-netlist',str(native)])
    (out/'export_log.txt').write_text(log)
    # Clear quote names keep stencil geometry separate from PCB fabrication Gerbers.
    paste=next(gdir.glob('*-F_Paste.gtp'));edge=next(gdir.glob('*-Edge_Cuts.gm1'));guide=next(gdir.glob('*-User_Drawings.gbr'))
    quote_dir=out/PREFIX;quote_dir.mkdir(exist_ok=True)
    shutil.copy2(paste,quote_dir/(PREFIX+'_F_Paste.gtp'));shutil.copy2(edge,quote_dir/(PREFIX+'_100x100_SHEET_Edge_Cuts.gm1'))
    shutil.copy2(guide,out/(BASE+'_LOCAL_TRIM_GUIDE_NOT_APERTURE.gbr'))
    (out/(BASE+'_manual_stencil_geometry.json')).write_text(json.dumps(data,indent=2)+'\n')
    with (out/(BASE+'_manual_stencil_apertures.csv')).open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['Feature','Pattern','Source pad/window','Kind','Board X mm','Board Y mm','Sheet X mm','Sheet Y mm','Local width mm','Local height mm','KiCad angle deg','Shape','Corner R mm','Area mm2','Area ratio'])
        for d in sheet_aps:w.writerow([d['number'],d['pattern_id'],d['source_number'],d['kind'],*d['center_board_mm'],*d['center_sheet_mm'],*d['size_mm'],d['angle_deg'],d['shape'],d['corner_radius_mm'],d['area_mm2'],d['area_ratio']])
    drawing=out/(BASE+'_manual_stencil_review_drawing.pdf');render_drawing(drawing,data)
    svg=out/(BASE+'_manual_stencil_100x100_review.svg');render_svg(svg,data)
    data['local_cut_review']=augment(out,data,board)
    run(['pdftoppm','-f','3','-singlefile','-scale-to','1800','-png',str(drawing),str(out/(BASE+'_manual_stencil_preview'))])
    (out/(BASE+'_manual_stencil_geometry.json')).write_text(json.dumps(data,indent=2)+'\n')
    readme=f'''TMC6460 R2-01 / RP1 S2 T1 / CUT-QUOTE-T1 / 2026-11-30
QUOTATION AND FEASIBILITY REVIEW ONLY - NOT FOR MANUFACTURE - NOT AN ORDER

REQUIRED QUOTE SCOPE
Quote ONE 100 x 100 mm frameless stainless-steel source panel, t=0.10 mm,
with four identical top-side patterns. Include supplier cutting and delivery
of FOUR FULLY SEPARATED NOTCHED PIECES, each with an 8.40 x 6.40 mm bounding
span: one for use and three spares. Include edge finishing and protective
packing. Preserve orientation, dimensions and customer arrangement; no mirroring.
This adopts the 03:45 UTC CUT-QUOTE-C1 delivery intent while replacing that
attachment's older rectangular contours with the current T1 notched contours.
Do not substitute an uncut panel, rectangles or retained tabs as fulfillment.

CUT INSTRUCTIONS
Use {Path(data['local_cut_review']['finished_panel_dxf']).name} for finished outside contours.
DXF units are mm, lower-left origin identical to the paste Gerber; X right, Y up.
The FINISHED_CUT layer has FOUR closed {len(contour)}-vertex polygons and no paste apertures.
Each piece has southeast, west and C202 south notches. The bounding span is
8.40 x 6.40 mm. Piece centres in lower-left coordinates are:
P1 (25,75) USE; P2 (75,75) SPARE 1; P3 (25,25) SPARE 2; P4 (75,25) SPARE 3.
From the upper-left the centres are (25,25), (75,25), (25,75), (75,75).
Dimensions refer to RETAINED PIECES. Supplier to compensate laser kerf and
state finished-outline tolerance, edge quality and flatness. Fully separate
all four pieces, remove burrs and protect them from bending in shipment.
Identify each piece on PACKAGING ONLY; add no text, fiducials, holes or tabs.
If the exact tiny notched pieces cannot be accepted, state the limitation and
quote a proposed alternative separately. Do not silently change the geometry.

QUOTE LINE ITEMS AND PRICE STATUS
1. Source panel and 188 paste openings: previous indicative USD 3.10 for an
   uncut panel is historical only; reconfirm for this exact cut-delivery scope.
2. Finished notched-outline cutting: FOUR pieces, PRICE TO BE QUOTED.
3. Edge finishing and protective packing: state price or inclusion.
4. State lead time, shipping/taxes and the complete total where applicable.
Unanswered charges are not zero. No file-reviewed supplier quote is obtained.
The inherited C1 price reference lists USD 1 per 5 x 5 cm piece, USD 2 per
10 x 10 cm piece and USD 3 per larger piece. It does not quote these 8.40 x
6.40 mm NOTCHED pieces. USD 4 cutting applies only IF the supplier accepts the
USD 1 tier for all four; USD 7.10 is NOT a confirmed total. The 188 openings
remain below the 5,000-opening surcharge threshold cited in that reference.

FILE INTERPRETATION
{PREFIX}_F_Paste.gtp
  Current rounded-aperture Gerber: 188 openings, four identical patterns.
{PREFIX}_100x100_SHEET_Edge_Cuts.gm1
  Source-panel boundary ONLY. It is not the finished-piece contour.
{Path(data['local_cut_review']['finished_panel_dxf']).name}
  Required four finished NOTCHED outlines for cutting feasibility/quotation.
{BASE}_manual_stencil_review_drawing.pdf
  Dimensioned review, component clearances and quotation notes, three pages.
manifest.json and verification.json
  Package file identity and independent-geometry verification summary.
Text, arrows and labels are not laser apertures. Use CAD geometry; do not use
printed PDF graphics as a scaled laser toolpath.

APERTURES AND EXACT AREA
Each pattern contains 38 unchanged perimeter apertures and nine EP windows.
The perimeter apertures are 0.25 x 0.75 mm, R0.05, at 1:1.
Each EP window retains 0.95 x 1.55 mm bounds in its local axes and now has
R0.05 mm rounded corners. Webs are 0.30 mm. The exact EP open area per pattern is
9 * [0.95 * 1.55 - (4 - pi) * 0.05^2] = {data['pattern_ep_window_open_area_mm2']:.9f} mm2.
Against the actual rounded EP copper area {data['ep_copper_area_mm2']:.9f} mm2,
coverage is {data['ep_coverage_percent']:.4f}%. Minimum peripheral area ratio is
{data['minimum_peripheral_area_ratio']:.6f}; EP-window area ratio is {data['window_area_ratio']:.6f} at 0.10 mm foil.
The old rectangular windows and 64.843% figure are superseded. Preserve all
supplied dimensions/corner radii; no default IC optimization, shrinking,
extension or EP repartitioning. There are zero registration holes and no ears.

CLEARANCE AND ASSEMBLY
The current minimum aperture-to-cut metal border is
{data['minimum_aperture_to_local_trim_mm']:.3f} mm, recomputed from this source PCB and these notches.
This is not a qualified gripping allowance. Use microscope alignment and an
external holder. Do not place the full source panel over assembled components.
All fitted bodies and pads are checked against the local metal. Pads additionally
receive a +0.10 mm per-edge assumed fillet envelope; its remaining minimum gap
is {data['minimum_assumed_fillet_clearance_mm']:.3f} mm, set by R205. For C202 separately, the pad-to-cut minimum
is {data['notch_nominal_clearances_mm']['C202_pad_to_cut']:.3f} mm and assumed-fillet-to-cut minimum is
{data['notch_nominal_clearances_mm']['C202_assumed_fillet_to_cut']:.3f} mm. These are shortest distances to the complete contour,
not distances to just a selected straight edge. The fillet envelope is an
engineering assumption, not a measured or supplier-guaranteed solder-fillet limit. Placement, cutting, flatness and
manual-alignment tolerances are not combined or qualified by these drawings.
U2 has no factory paste openings; factory PCBA stencil and this hand stencil
are separate. A second reflow requires a measured component/paste temperature
profile. All EP thermal vias require nonconductive epoxy filling, planarization
and copper caps; mask plugging/tenting is not a substitute. This snapshot has
{len(vias)} GND via centres inside EP; no dedicated via apertures are generated.
Verify the manufactured fill/cap surface before printing. No solder-joint,
thermal or printing qualification is implied.

PROVENANCE
T1 integrates current RP1 S2 placement with manufacturer-review corrections.
Only the 38 peripheral apertures retain the original exact geometry; EP
corners and finished cutting geometry have intentionally changed.
Geometry generated UTC: {data['generated_utc']}
Current source PCB SHA256: {source_hash}
Inherited C1 quote-scope archive SHA256:
{data['cut_quote_scope_provenance']['source_archive_sha256']}
No vendor message, order, payment or manufacturing release is made here.

SOURCES
'''+''.join(s['url']+'\n' for s in data['sources'])
    (quote_dir/(PREFIX+'_README.txt')).write_text(readme)
    shutil.copy2(drawing,quote_dir/drawing.name)
    finished_dxf=Path(data['local_cut_review']['finished_panel_dxf']);shutil.copy2(finished_dxf,quote_dir/finished_dxf.name)
    quote_verify={'status':'GEOMETRY GENERATED; independent validation must pass before release','source_pcb_sha256':source_hash,'source_panel_count':1,'separated_pieces_requested':4,'finished_vertices_per_piece':len(contour),'apertures':len(sheet_aps),'EP_corner_radius_mm':EP_WINDOW_CORNER_RADIUS,'EP_coverage_percent':data['ep_coverage_percent'],'minimum_metal_border_mm':data['minimum_aperture_to_local_trim_mm'],'minimum_assumed_fillet_clearance_mm':data['minimum_assumed_fillet_clearance_mm'],'supplier_quote_obtained':False,'order_placed':False}
    (quote_dir/'verification.json').write_text(json.dumps(quote_verify,indent=2)+'\n')
    quote_manifest={'revision':'CUT-QUOTE-T1','source_pcb_sha256':source_hash,'scope':data['delivery_scope'],'inherited_quote_scope':data['cut_quote_scope_provenance'],'files':[{'path':p.name,'size_bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(quote_dir.iterdir()) if p.is_file() and p.name!='manifest.json']}
    (quote_dir/'manifest.json').write_text(json.dumps(quote_manifest,indent=2)+'\n')
    archive=out/(PREFIX+'.zip')
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p in sorted(quote_dir.iterdir()):
            if p.is_file():z.write(p,p.name)
    with zipfile.ZipFile(archive) as z:assert z.testzip() is None
    (out/(BASE+'_manual_stencil_README.txt')).write_text(readme)
    shared=out  # Deliverable persistence is handled by the project integrator.
    data['deliverables']=[str(native),str(archive),str(drawing),str(svg)]
    data['shared_quote_zip']=str(archive)
    (out/'manifest.json').write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps({key:data[key] for key in ['status','sheet_quantity','pattern_count','pattern_aperture_count','paste_aperture_count','registration_hole_count','ep_coverage_percent','minimum_peripheral_area_ratio','minimum_registration_ligament_mm','conservative_courtyard_intersections','deliverables','shared_quote_zip']},indent=2))

if __name__=='__main__':main()
