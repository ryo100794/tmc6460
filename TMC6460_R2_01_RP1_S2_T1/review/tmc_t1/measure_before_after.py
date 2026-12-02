from pathlib import Path
import pcbnew as k,json,math,hashlib,collections
ROOT=Path('/workspace/scratch/36ac7ea94f55/tmc6460_r2_rp1_s2_t1/working');OUT=ROOT/'review/tmc_t1'
old=Path('/workspace/scratch/36ac7ea94f55/tmc6460_r2/review/manufacturer_audit_20261130/measure_layout_readonly.py').read_text()
prefix=old[:old.index('queries=')]
prefix=prefix.replace("ROOT=Path('/workspace/scratch/36ac7ea94f55/tmc6460_r2')","ROOT=Path('/workspace/scratch/36ac7ea94f55/tmc6460_r2_rp1_s2_t1/working')")
prefix=prefix.replace("FILE=ROOT/'output/cad/TMC6460_R2_01.kicad_pcb'","FILE=Path(board_arg)")
boards={'before':OUT/'baseline.kicad_pcb','after':ROOT/'cad/TMC6460_R2_01.kicad_pcb'}
queries=[('U2.4','C201.1'),('U2.5','C202.1'),('U2.20','C203.1'),('U2.23','C204.1'),('U2.24','C204.1'),('U2.29','C205.1'),('U2.31','C208.1'),('U2.32','C209.1'),('U2.33','C209.2'),('U2.3','R201.1'),('C204.2','U2.21'),('C205.2','U2.26'),('C208.2','U2.29')]
results={}; envs={}
for label,path in boards.items():
 ns={'board_arg':str(path)};exec(compile(prefix,'measurement_core','exec'),ns);envs[label]=ns;pads=ns['pads'];out=[]
 for a,c in queries:out.append(ns['shortest'](pads[a].GetNetname(),a,c))
 results[label]={'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'routes':out}
# Previous return route ends at the exposed-pad boundary; do not use a center-star distance inside EP.
returns=[]
for ref in ['C201','C202']:
 ns=envs['before'];p=ns['shortest']('GND',ref+'.2','U2.39');seq=[]
 for s in p['path']:
  if s.get('pad')=='U2.39':break
  seq.append(s)
 ep=ns['pads']['U2.39'];box=ep.GetBoundingBox();x0,y0=k.ToMM(box.GetX()),k.ToMM(box.GetY());x1,y1=x0+k.ToMM(box.GetWidth()),y0+k.ToMM(box.GetHeight())
 last=seq[-1];a=last['start'];c=last['end']
 def inside(q):return x0<=q[0]<=x1 and y0<=q[1]<=y1
 if not inside(c):a,c=c,a
 # Clip the final approach segment to the first rectangular EP boundary (this approach is away from rounded corners).
 dx=c[0]-a[0];dy=c[1]-a[1];ts=[]
 for edge in [x0,x1]:
  if abs(dx)>1e-12:
   t=(edge-a[0])/dx;q=(edge,a[1]+t*dy)
   if 0<=t<=1 and y0<=q[1]<=y1:ts.append((t,q))
 for edge in [y0,y1]:
  if abs(dy)>1e-12:
   t=(edge-a[1])/dy;q=(a[0]+t*dx,edge)
   if 0<=t<=1 and x0<=q[0]<=x1:ts.append((t,q))
 t,hit=min(ts);length=sum(s['length_mm'] for s in seq)-math.dist(c,hit)
 returns.append({'ref':ref,'before_ground_pad_to_first_EP_boundary_mm':round(length,6),'before_first_EP_contact_mm':hit,'before_trace_width_mm':.23})
new_vias={'C201':(7.6,17.35),'C202':(10.725,18.4),'R201':(8.4,16.325)}
for ref,xy in new_vias.items():
 ns=envs['after'];r=ns['shortest']('GND',ref+'.2',targets={(k.F_Cu,*xy)});results['after']['routes'].append(r)
 if ref in ['C201','C202']:
  item=next(q for q in returns if q['ref']==ref);item.update({'after_ground_pad_to_local_plane_via_center_mm':r['planar_centerline_mm'],'after_via_xy_mm':xy,'after_via_diameter_drill_mm':[.4,.2],'comparison_note':'Before length stops at first EP boundary. After length ends at nearby GND-plane via; not an impedance or equal-terminal path comparison.'})
# Native identity / connectivity changes, independent of textual serialization.
def fingerprint(board):
 fps={}
 for f in board.GetFootprints():
  fps[f.GetReference()]={'uuid':f.m_Uuid.AsString(),'value':f.GetValue(),'layer':f.GetLayerName(),'position_mm':[k.ToMM(f.GetPosition().x),k.ToMM(f.GetPosition().y)],'rotation_deg':f.GetOrientationDegrees(),'fp_id':str(f.GetFPID().GetLibNickname())+':'+str(f.GetFPID().GetLibItemName()),'pads':{p.GetNumber():{'uuid':p.m_Uuid.AsString(),'net':p.GetNetname(),'local_mask_margin_iu':p.GetLocalSolderMaskMargin(),'size_mm':[k.ToMM(p.GetSize().x),k.ToMM(p.GetSize().y)],'position_mm':[k.ToMM(p.GetPosition().x),k.ToMM(p.GetPosition().y)]} for p in f.Pads()}}
 tracks={}
 for t in board.GetTracks():
  if isinstance(t,k.PCB_VIA):entry={'kind':'via','net':t.GetNetname(),'xy_mm':[k.ToMM(t.GetPosition().x),k.ToMM(t.GetPosition().y)],'diameter_mm':k.ToMM(t.GetWidth(k.F_Cu)),'drill_mm':k.ToMM(t.GetDrillValue())}
  else:entry={'kind':'track','net':t.GetNetname(),'start_mm':[k.ToMM(t.GetStart().x),k.ToMM(t.GetStart().y)],'end_mm':[k.ToMM(t.GetEnd().x),k.ToMM(t.GetEnd().y)],'width_mm':k.ToMM(t.GetWidth()),'layer':t.GetLayerName()}
  tracks[t.m_Uuid.AsString()]=entry
 return {'footprints':fps,'tracks':tracks}
f={n:fingerprint(ns['b']) for n,ns in envs.items()};a=f['before'];z=f['after'];delta={'moved_refs':{},'changed_pad_networks':[],'removed_track_uuids':{},'added_track_uuids':{},'modified_tracks':{},'all_reference_ids_preserved':set(a['footprints'])==set(z['footprints'])}
for ref,aa in a['footprints'].items():
 zz=z['footprints'][ref]
 if aa['position_mm']!=zz['position_mm'] or aa['rotation_deg']!=zz['rotation_deg']:delta['moved_refs'][ref]={'before':aa,'after':zz}
 assert aa['value']==zz['value'] and aa['fp_id']==zz['fp_id']
 for n,p in aa['pads'].items():
  if p['net']!=zz['pads'][n]['net']:delta['changed_pad_networks'].append((ref,n,p['net'],zz['pads'][n]['net']))
for uid,t in a['tracks'].items():
 if uid not in z['tracks']:delta['removed_track_uuids'][uid]=t
 elif t!=z['tracks'][uid]:delta['modified_tracks'][uid]={'before':t,'after':z['tracks'][uid]}
for uid,t in z['tracks'].items():
 if uid not in a['tracks']:delta['added_track_uuids'][uid]=t
rows=[]
for br,ar in zip(results['before']['routes'],results['after']['routes'][:len(queries)]):
 rows.append({'start':br['start'],'end':br['end'],'before_mm':br['planar_centerline_mm'],'after_mm':ar['planar_centerline_mm'],'delta_mm':round(ar['planar_centerline_mm']-br['planar_centerline_mm'],6),'before_vias':br['via_count'],'after_vias':ar['via_count']})
results['comparison']=rows;results['ground_return_comparison']=returns;results['method']='Read-only track-centerline graph; physical via vertical length excluded. Straight within-pad links. GND plane spreading is not represented as routing distance; ground comparison stops at an EP boundary or local via center.'
results['important_qualifications']=['C201 supply-side trace is slightly longer; its return path is substantially shorter.','C208 uses two near-terminal vias and a short In3.Cu run; CPO and CPI are now via-free F.Cu routes.','No new electromagnetic/thermal performance claim is inferred from routing geometry.']
(OUT/'before_after_paths.json').write_text(json.dumps(results,indent=2));(OUT/'native_changes.json').write_text(json.dumps(delta,indent=2))
for r in rows:print(r['start'],r['end'],r['before_mm'],'->',r['after_mm'],'vias',r['before_vias'],'->',r['after_vias'])
print('ground',returns)
print('delta',len(delta['moved_refs']),'moved',len(delta['removed_track_uuids']),'removed',len(delta['added_track_uuids']),'added',len(delta['modified_tracks']),'modified','pad net changes',delta['changed_pad_networks'])
