#!/usr/bin/python3
"""Independent native, geometry and Gerber checks; does not import the generator."""
from pathlib import Path
import argparse,collections,json,math,re,hashlib,zipfile,subprocess
import pcbnew as k
P=argparse.ArgumentParser();P.add_argument('--out',type=Path,default=Path(__file__).resolve().parent/'output');a=P.parse_args();out=a.out;name='TMC6460_R2_01_manual_stencil';g=json.loads((out/(name+'_geometry.json')).read_text());source=out/'source_snapshot.kicad_pcb';source_hash=hashlib.sha256(source.read_bytes()).hexdigest();checks={};check=lambda n,v:checks.update({n:bool(v)})
old=json.loads(Path(__file__).with_name('baseline_stencil_geometry.json').read_text())
check('all_38_canonical_periphery_apertures_unchanged',[d for d in g['pattern_apertures'] if d['kind']=='peripheral']==[d for d in old['pattern_apertures'] if d['kind']=='peripheral'])
check('all_152_sheet_periphery_apertures_unchanged',[d for d in g['apertures'] if d['kind']=='peripheral']==[d for d in old['apertures'] if d['kind']=='peripheral'])
epw=[d for d in g['pattern_apertures'] if d['kind']=='ep_window'];oldw=[d for d in old['pattern_apertures'] if d['kind']=='ep_window']
check('nine_EP_windows_retain_centres_extents_rotation',len(epw)==9 and all(all(a[k]==b[k] for k in ['number','kind','center_board_mm','size_mm','angle_deg']) for a,b in zip(epw,oldw)))
check('all_36_EP_windows_are_R0_05_roundrect',all(d['shape']=='roundrect' and abs(d['corner_radius_mm']-.05)<1e-10 for d in g['apertures'] if d['kind']=='ep_window'))
window_area=.95*1.55-(4-math.pi)*.05**2;window_perimeter=2*(.95+1.55)-(8-2*math.pi)*.05
check('exact_window_area_from_independent_formula',all(abs(d['area_mm2']-window_area)<1e-10 for d in epw))
check('exact_window_area_ratio_from_independent_formula',all(abs(d['area_ratio']-window_area/(.1*window_perimeter))<1e-10 for d in epw))
check('exact_EP_coverage_including_rounded_corners',abs(g['ep_coverage_percent']-100*9*window_area/g['ep_copper_area_mm2'])<1e-10)
check('EP_coverage_50_to_80_percent_and_all_area_ratios_above_0_66',50<g['ep_coverage_percent']<80 and all(d['area_ratio']>.66 for d in g['apertures']))
check('exact_four_centres_and_0_10mm_foil',g['pattern_centers_sheet_mm']==[[25,25],[75,25],[25,75],[75,75]] and g['foil_thickness_mm']==.1)
check('one_sheet_four_identical_patterns_and_no_registration_holes',g['sheet_quantity']==1 and g['pattern_count']==4 and g['registration_hole_count']==0)
for pat in g['patterns']:
 shift=[pat['center_sheet_mm'][i]-g['tmc_center_board_mm'][i] for i in range(2)];expected=[]
 for d in g['pattern_apertures']:expected.append({**d,'number':pat['id']+'_'+d['number'],'source_number':d['number'],'pattern_id':pat['id'],'center_sheet_mm':[round(d['center_board_mm'][i]+shift[i],6) for i in range(2)]})
 check(pat['id']+'_is_pure_translation_of_canonical_pattern',[d for d in g['apertures'] if d['pattern_id']==pat['id']]==expected)

rounds=lambda vs:tuple(round(float(v),6) for v in vs);xy=lambda p:(p.x/1e6,p.y/1e6)
def pad_sig(p):return rounds((*xy(p.GetPosition()),*xy(p.GetSize()),p.GetOrientationDegrees(),k.ToMM(p.GetRoundRectCornerRadius()) if p.GetShape()==k.PAD_SHAPE_ROUNDRECT else 0))+('roundrect' if p.GetShape()==k.PAD_SHAPE_ROUNDRECT else 'rect',)
def geo_sig(d,loc='center_sheet_mm'):return rounds((*d[loc],*d['size_mm'],d['angle_deg'],d['corner_radius_mm']))+(d['shape'],)
b=k.LoadBoard(str(out/(name+'.kicad_pcb')));pads=list(b.GetPads());check('188_native_apertures',len(pads)==188);check('native_matches_all_sheet_apertures',collections.Counter(map(pad_sig,pads))==collections.Counter(geo_sig(d) for d in g['apertures']));check('native_paste_only_no_drills_or_tracks',not list(b.GetTracks()) and all(list(p.GetLayerSet().Seq())==[k.F_Paste] and p.GetDrillSize().x==p.GetDrillSize().y==0 for p in pads))
def edge_sig(board,layer):return collections.Counter(tuple(sorted((rounds(xy(s.GetStart())),rounds(xy(s.GetEnd()))))) for s in board.GetDrawings() if isinstance(s,k.PCB_SHAPE) and s.GetLayer()==layer)
def contour_sig(poly):return collections.Counter(tuple(sorted((rounds(x),rounds(y)))) for x,y in zip(poly,poly[1:]+poly[:1]))
check('stock_outline_is_100x100_only',edge_sig(b,k.Edge_Cuts)==contour_sig([[0,0],[100,0],[100,100],[0,100]]));expected=collections.Counter()
for pat in g['patterns']:expected.update(contour_sig(pat['local_contour_sheet_mm']))
check('four_fourteen_vertex_guides',edge_sig(b,k.Dwgs_User)==expected and all(len(p['local_contour_sheet_mm'])==14 for p in g['patterns']))
local=out/'local_cut_review'/Path(g['local_cut_review']['native']).name;lb=k.LoadBoard(str(local));check('local_has_exact_47_current_apertures',collections.Counter(map(pad_sig,lb.GetPads()))==collections.Counter(geo_sig(d,'center_board_mm') for d in g['pattern_apertures']));check('local_metal_outline_matches_fourteen_vertices',edge_sig(lb,k.Edge_Cuts)==contour_sig(g['local_contour_board_mm']))
def dims(d):
 w,h=d['size_mm'];return (h,w) if round(d['angle_deg']/90)%2 else (w,h)
def gerber_flashes(path,origin):
 text=path.read_text();defs={}
 for code,shape,st in re.findall(r'%ADD(\d+)([A-Za-z]+),([^*]+)\*%',text):
  v=[float(x) for x in st.split('X')]
  if shape=='RoundRect':r=v[0];defs[int(code)]=('roundrect',max(v[1:9:2])-min(v[1:9:2])+2*r,max(v[2:9:2])-min(v[2:9:2])+2*r,r)
  elif shape=='R':defs[int(code)]=('rect',v[0],v[1],0)
  else:raise RuntimeError(('unexpected aperture',shape))
 active=None;flashes=[]
 for line in text.splitlines():
  m=re.fullmatch(r'D(\d+)\*',line)
  if m:active=int(m[1])
  m=re.fullmatch(r'X(-?\d+)Y(-?\d+)D03\*',line)
  if m:
   shape,w,h,r=defs[active];flashes.append(rounds((int(m[1])/1e6+origin[0],origin[1]-int(m[2])/1e6,w,h,r))+(shape,))
 return collections.Counter(flashes),text
sheet_paste=out/'gerbers'/(name+'-F_Paste.gtp');sf,st=gerber_flashes(sheet_paste,[0,100]);expected=collections.Counter(rounds((*d['center_sheet_mm'],*dims(d),d['corner_radius_mm']))+(d['shape'],) for d in g['apertures']);check('all_188_sheet_gerber_flashes_exact',sf==expected);check('sheet_gerber_no_cutting_guides_or_regions','%TF.FileFunction,Paste,Top*%' in st and not re.search(r'D01\*|G36\*',st))
lpaste=next(local.parent.glob('*-F_Paste.gtp'));lf,lt=gerber_flashes(lpaste,[6.8,16.2]);expected=collections.Counter(rounds((*d['center_board_mm'],*dims(d),d['corner_radius_mm']))+(d['shape'],) for d in g['pattern_apertures']);check('all_47_local_gerber_flashes_exact',lf==expected)
dxf=(out/'local_cut_review'/Path(g['local_cut_review']['outline_dxf']).name).read_text().splitlines();vertices=[]
for i in range(0,len(dxf)-3,2):
 if dxf[i]=='10' and dxf[i+2]=='20':vertices.append([float(dxf[i+1]),float(dxf[i+3])])
check('dxf_mm_closed_fourteen_vertex_outline','\n9\n$INSUNITS\n70\n4\n' in '\n'+ '\n'.join(dxf)+'\n' and vertices==[[round(x-6.8,6),round(16.2-y,6)] for x,y in g['local_contour_board_mm']])
def seg_dist(p,a,z):
 dx=z[0]-a[0];dy=z[1]-a[1];t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy)));return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)
def boundary_distance(poly,other):return min([seg_dist(p,a,z) for p in poly for a,z in zip(other,other[1:]+other[:1])]+[seg_dist(p,a,z) for p in other for a,z in zip(poly,poly[1:]+poly[:1])])
def inside(p,poly):
 x,y=p;odd=False
 for (a,c),(z,d) in zip(poly,poly[1:]+poly[:1]):
  if (c>y)!=(d>y) and x<(z-a)*(y-c)/(d-c)+a:odd=not odd
 return odd
poly=g['local_contour_board_mm'];borders=[];all_inside=True
for d in g['pattern_apertures']:
 x,y=d['center_board_mm'];w,h=dims(d);r=[[x-w/2,y-h/2],[x+w/2,y-h/2],[x+w/2,y+h/2],[x-w/2,y+h/2]];borders.append(boundary_distance(r,poly));all_inside &= all(inside(p,poly) for p in r)
check('all_openings_inside_new_metal',all_inside);check('minimum_border_independently_matches',abs(min(borders)-g['minimum_aperture_to_local_trim_mm'])<1e-6);check('positive_metal_border_recalculated_from_actual_outline',min(borders)>0)
def rect(center,size,angle):
 a=math.radians(angle);c=math.cos(a);ss=math.sin(a);x,y=center;w,h=size
 return [[x+c*u+ss*v,y-ss*u+c*v] for u,v in [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]]
def poly_sig(p):return tuple(sorted(rounds(v) for v in p))
def cross(a,b,c,d):
 def o(p,q,r):return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
 return o(a,b,c)*o(a,b,d)<-1e-12 and o(c,d,a)*o(c,d,b)<-1e-12
def overlaps(a,b):return any(inside(p,b) for p in a) or any(inside(p,a) for p in b) or any(cross(p,q,r,s) for p,q in zip(a,a[1:]+a[:1]) for r,s in zip(b,b[1:]+b[:1]))
source_board=k.LoadBoard(str(source));source_fps={f.GetReference():f for f in source_board.GetFootprints()}
expected_refs={ref for ref,f in source_fps.items() if ref not in ('U2','J2','J3') and not ref.startswith('TP') and f.GetLayer()==k.F_Cu and not(f.GetAttributes()&k.FP_DNP)}
all_ob=g['all_fitted_obstacles'];check('every_fitted_front_component_has_body_and_pad_envelopes',{o['reference'] for o in all_ob}==expected_refs)
obstacle_clearances={};positions_ok=True;pads_ok=True;bodies_ok=True;fillets_ok=True
for ob in all_ob:
 ref=ob['reference'];fp=source_fps[ref]
 positions_ok &= rounds(ob['position_mm'])==rounds(xy(fp.GetPosition())) and abs(ob['rotation_deg']-fp.GetOrientationDegrees())<1e-6
 if ob['body_size_mm'] is not None:
  expected_body=rect(xy(fp.GetPosition()),ob['body_size_mm'],fp.GetOrientationDegrees())
 else:
  layers=k.LSET();layers.AddLayer(k.F_CrtYd);bb=fp.GetLayerBoundingBox(layers);x0,y0,x1,y1=[v/1e6 for v in (bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom())];expected_body=[[x0,y0],[x1,y0],[x1,y1],[x0,y1]]
 bodies_ok &= poly_sig(expected_body)==poly_sig(ob['body_polygon'])
 expected_pads=collections.Counter((p.GetNumber(),poly_sig(rect(xy(p.GetPosition()),xy(p.GetSize()),p.GetOrientationDegrees()))) for p in fp.Pads() if p.IsOnLayer(k.F_Cu))
 pads_ok &= expected_pads==collections.Counter((p['number'],poly_sig(p['polygon'])) for p in ob['pads'])
 expected_fillets=collections.Counter((p.GetNumber(),poly_sig(rect(xy(p.GetPosition()),[v+.2 for v in xy(p.GetSize())],p.GetOrientationDegrees()))) for p in fp.Pads() if p.IsOnLayer(k.F_Cu))
 fillets_ok &= expected_fillets==collections.Counter((p['number'],poly_sig(p['assumed_fillet_polygon'])) for p in ob['pads'])
 dist=boundary_distance(poly,expected_body);pd=min((boundary_distance(poly,p['polygon']) for p in ob['pads']),default=None);fd=min((boundary_distance(poly,p['assumed_fillet_polygon']) for p in ob['pads']),default=None)
 obstacle_clearances[ref]={'body_mm':dist,'minimum_pad_mm':pd,'minimum_assumed_fillet_mm':fd}
 check(ref+'_fitted_body_outside_metal',not overlaps(poly,expected_body) and dist>0)
 check(ref+'_fitted_pads_outside_metal',all(not overlaps(poly,p['polygon']) for p in ob['pads']) and (pd is None or pd>0))
 check(ref+'_assumed_fillet_envelopes_outside_metal',all(not overlaps(poly,p['assumed_fillet_polygon']) for p in ob['pads']) and (fd is None or fd>1e-8))
check('all_envelope_positions_match_source_PCB',positions_ok);check('all_body_envelopes_reconstructed_from_source_positions',bodies_ok);check('all_pad_envelopes_match_actual_source_pads',pads_ok);check('all_fillet_envelopes_are_exact_pad_plus_0_10mm',fillets_ok)
check('Samsung_max_body_dimensions_used',all(next(o for o in all_ob if o['reference']==r)['body_size_mm']==[1.7,.9] for r in ['C201','C202','C208','C209']))
check('TE_CPF0402_max_body_dimensions_used',next(o for o in all_ob if o['reference']=='R201')['body_size_mm']==[1.05,.55])
check('all_reported_body_pad_and_fillet_margins_match_independent_geometry',all(all((d[k] is None and g['fitted_part_clearances'][ref][k] is None) or abs(d[k]-g['fitted_part_clearances'][ref][k])<1e-6 for k in ['body_mm','minimum_pad_mm','minimum_assumed_fillet_mm']) for ref,d in obstacle_clearances.items()))
check('reported_minimum_fillet_clearance_matches',abs(min(d['minimum_assumed_fillet_mm'] for d in obstacle_clearances.values() if d['minimum_assumed_fillet_mm'] is not None)-g['minimum_assumed_fillet_clearance_mm'])<1e-6)
check('D303_max_body_at_least_0_100mm_allowance',obstacle_clearances['D303']['body_mm']>=.1-1e-6)
check('C202_pad_at_least_0_225mm_allowance',obstacle_clearances['C202']['minimum_pad_mm']>=.225-1e-6)
check('R205_pad_at_least_0_150mm_allowance',obstacle_clearances['R205']['minimum_pad_mm']>=.15-1e-6)

source_board=k.LoadBoard(str(source));u2=next(f for f in source_board.GetFootprints() if f.GetReference()=='U2');check('factory_tmc_stays_no_paste',all(not p.IsOnLayer(k.F_Paste) for p in u2.Pads()));check('source_hash_matches',source_hash==g['source_pcb_sha256']);check('U2_copper_and_peripheral_area_ratio_preserved',all(g[key]==old[key] for key in ['ep_copper','minimum_peripheral_area_ratio']));check('nine_GND_thermal_vias_and_fill_cap_required',len(g['thermal_vias_currently_under_EP'])==9 and all(v['net']=='GND' for v in g['thermal_vias_currently_under_EP']) and 'copper cap' in g['thermal_via_process_required'])
finished_dxf=out/Path(g['local_cut_review']['finished_panel_dxf']).name;dx=finished_dxf.read_text().splitlines();pairs=list(zip(dx[::2],dx[1::2]));entities=[];current=None;px=None
for code,val in pairs:
 if code=='0' and val=='LWPOLYLINE':
  if current:entities.append(current)
  current={'points':[],'layer':None,'closed':False,'declared_count':None}
 elif code=='0' and current:
  entities.append(current);current=None
 elif current is not None:
  if code=='8':current['layer']=val
  elif code=='70':current['closed']=bool(int(val)&1)
  elif code=='90':current['declared_count']=int(val)
  elif code=='10':px=float(val)
  elif code=='20':current['points'].append([px,float(val)])
if current:entities.append(current)
expected_cuts=[[[round(x,6),round(100-y,6)] for x,y in pat['local_contour_sheet_mm']] for pat in g['patterns']]
check('finished_panel_DXF_four_closed_14_vertex_contours_in_mm',len(entities)==4 and all(e['layer']=='FINISHED_CUT' and e['closed'] and e['declared_count']==14 for e in entities) and ('9','$INSUNITS') in pairs and ('70','4') in pairs)
check('all_four_finished_DXF_contours_match_current_notches',[e['points'] for e in entities]==expected_cuts)
check('cut_delivery_scope_inherited_without_old_rectangle_geometry',g['delivered_piece_quantity_requested']==4 and g['sheet_quantity']==1 and all(len(c)==14 for c in expected_cuts) and 'CUT-QUOTE-C1' in g['cut_quote_scope_provenance']['adopted_from'])
zip_path=next(out.glob('*MANUAL_STENCIL*NOT_FOR_MANUFACTURE.zip'))
with zipfile.ZipFile(zip_path) as z:
 names=z.namelist();check('stock_zip_crc_ok',z.testzip() is None);check('cut_quote_zip_has_seven_required_files',len(names)==7 and sum(n.endswith('.gtp') for n in names)==1 and sum(n.endswith('.gm1') for n in names)==1 and sum(n.endswith('.txt') for n in names)==1 and sum(n.endswith('.pdf') for n in names)==1 and sum(n.endswith('.dxf') for n in names)==1 and sum(n.endswith('.json') for n in names)==2);check('stock_zip_paste_matches',z.read(next(n for n in names if n.endswith('.gtp')))==sheet_paste.read_bytes());check('stock_zip_pdf_matches',z.read(next(n for n in names if n.endswith('.pdf')))==(out/(name+'_review_drawing.pdf')).read_bytes());check('cut_quote_zip_DXF_matches',z.read(finished_dxf.name)==finished_dxf.read_bytes());qm=json.loads(z.read('manifest.json'));check('cut_quote_manifest_hashes_match',all(hashlib.sha256(z.read(f['path'])).hexdigest()==f['sha256'] and len(z.read(f['path']))==f['size_bytes'] for f in qm['files']))
with zipfile.ZipFile(out/Path(g['local_cut_review']['review_zip']).name) as z:
 check('separate_local_cut_zip_crc_ok',z.testzip() is None)
 check('all_local_cut_zip_entries_match_current_files',all(z.read(n)==(local.parent/n).read_bytes() for n in z.namelist()))
 check('local_cut_zip_paste_has_current_rounded_EP_windows',z.read(lpaste.name)==lpaste.read_bytes())
info=subprocess.run(['pdfinfo',str(out/(name+'_review_drawing.pdf'))],capture_output=True,text=True,check=True).stdout;check('review_pdf_has_three_pages',bool(re.search(r'Pages:\s+3\b',info)));check('source_unchanged_during_validation',hashlib.sha256(source.read_bytes()).hexdigest()==source_hash)
if all(checks.values()):
 qdir=out/zip_path.stem;qv=json.loads((qdir/'verification.json').read_text());qv.update({'status':'PASS: independent native, Gerber, four-piece DXF, source and clearance checks completed','validator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'source_pcb_sha256':source_hash,'supplier_quote_obtained':False,'order_placed':False});(qdir/'verification.json').write_text(json.dumps(qv,indent=2)+'\n')
 qm=json.loads((qdir/'manifest.json').read_text());qm['files']=[{'path':p.name,'size_bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(qdir.iterdir()) if p.is_file() and p.name!='manifest.json'];(qdir/'manifest.json').write_text(json.dumps(qm,indent=2)+'\n')
 with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for p in sorted(qdir.iterdir()):
   if p.is_file():z.write(p,p.name)
 with zipfile.ZipFile(zip_path) as z:check('final_verified_cut_quote_zip_matches_all_current_files',z.testzip() is None and all(z.read(n)==(qdir/n).read_bytes() for n in z.namelist()))
result={'status':'PASS' if all(checks.values()) else 'FAIL','checks':checks,'source_pcb':g['source_pcb'],'source_snapshot':str(source),'source_sha256':source_hash,'minimum_metal_border_mm':min(borders),'nominal_obstacle_clearances':obstacle_clearances,'minimum_border_note':'Conservative rectangle bounds; minimum falls on a straight aperture edge. No combination of assembly, cutting or manual alignment tolerances is claimed.','pdf_visual_review':'Pending final-source render review','peripheral_apertures_unchanged':True,'EP_windows_rounded_to_R0_05_mm':True,'exact_EP_coverage_percent':g['ep_coverage_percent'],'orders_placed':False};(out/'validation.json').write_text(json.dumps(result,indent=2));print(json.dumps({'status':result['status'],'checks':len(checks),'failed':[n for n,v in checks.items() if not v],'nominal_obstacle_clearances':obstacle_clearances},indent=2))
if not all(checks.values()):raise SystemExit(1)
