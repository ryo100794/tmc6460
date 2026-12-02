import csv, json, math, re, zipfile, hashlib, pathlib, collections, pcbnew
P=pathlib.Path('TMC6460_R2_01_RP1_S2')
rows=lambda x:list(csv.DictReader(next((P/'assembly').glob(x)).open(encoding='utf-8-sig',newline='')))
cpl=rows('*CPL.csv'); bom=rows('*BOM.csv'); allr=rows('*all_components.csv')
pcb=next((P/'cad').glob('*.kicad_pcb'))
board=pcbnew.LoadBoard(str(pcb)); footprints={f.GetReference():f for f in board.GetFootprints()}
origin=board.GetDesignSettings().GetAuxOrigin()
assert (origin.x,origin.y)==(0,32000000)
m=json.loads((P/'manifest.json').read_text())
manifest_err=[a['path'] for a in m['files'] if hashlib.sha256((P/a['path']).read_bytes()).hexdigest()!=a['sha256'] or (P/a['path']).stat().st_size!=a['bytes']]
assert not manifest_err,manifest_err
assert hashlib.sha256(pcb.read_bytes()).hexdigest()==m['source_pcb_sha256']
def readg(pattern):
 with zipfile.ZipFile(next((P/'manufacturing').glob('*gerber.zip'))) as z:
  return z.read(next(n for n in z.namelist() if n.endswith(pattern))).decode()
edge=readg('Edge_Cuts.gm1')
edgepoints=set(tuple(map(int,p)) for p in re.findall(r'X(-?\d+)Y(-?\d+)D0[12]\*',edge))
assert edgepoints=={(0,0),(0,32000000),(22000000,0),(22000000,32000000)},edgepoints
paste=readg('F_Paste.gtp')
pasteflashes=collections.Counter(tuple(map(int,p)) for p in re.findall(r'X(-?\d+)Y(-?\d+)D03\*',paste))
cand=[x['Designator'] for x in cpl]; bb=[x['Designator'] for x in bom]
assert len(cand)==len(set(cand))==len(bb)==len(set(bb))==75
assert set(cand)==set(bb)=={x['Reference'] for x in allr if x['Assembly']=='JLCPCB'}
parts={x['Designator']:x for x in bom}
non=[{k:x[k] for k in ('Reference','MPN','Assembly')} for x in allr if x['Reference'] not in cand]
out=[]
for row in cpl:
 ref=row['Designator']; f=footprints[ref]; pos=f.GetPosition()
 x=(pos.x-origin.x)/1e6; y=(origin.y-pos.y)/1e6; rot=f.GetOrientationDegrees()%360
 a=[float(row['Mid X'].removesuffix('mm')),float(row['Mid Y'].removesuffix('mm')),float(row['Rotation'])]
 assert 0<=x<=22 and 0<=y<=32 and row['Layer']=='Top' and f.GetLayer()==pcbnew.F_Cu
 fcp=[p for p in f.Pads() if p.IsOnLayer(pcbnew.F_Paste)]
 points=[(p.GetPosition().x-origin.x,origin.y-p.GetPosition().y) for p in fcp]
 missing=[p.GetNumber() for p,(x0,y0) in zip(fcp,points) if not any((x0+u,y0+v) in pasteflashes for u in range(-2,3) for v in range(-2,3))]
 out.append(dict(ref=ref,mpn=parts[ref]['Comment'],lcsc=parts[ref]['LCSC Part #'],pcb_anchor_x_mm=x,pcb_anchor_y_mm=y,cpl_rotation_deg=a[2],pcb_rotation_deg=rot,delta_X_um=round((a[0]-x)*1000,4),delta_Y_um=round((a[1]-y)*1000,4),rotation_delta_deg=(a[2]-rot+180)%360-180,top_paste_pads=len(points),center_flash_matches=len(points)-len(missing),missing_paste_flash_pads=' '.join(missing)))
with open('RP1_S2_CPL_coordinate_audit.csv','w',encoding='utf-8-sig',newline='') as w:
 c=csv.DictWriter(w,fieldnames=out[0]); c.writeheader();c.writerows(out)
summary=dict(manifest_verified=len(m['files']),components=len(footprints),assembly_rows=len(out),catalog_part_count=len({a['lcsc'] for a in out}),max_cpl_pcb_anchor_delta_um=max(max(abs(a['delta_X_um']),abs(a['delta_Y_um'])) for a in out),native_rotation_matches=sum(not a['rotation_delta_deg'] for a in out),top_paste_native_pad_count=sum(a['top_paste_pads'] for a in out),top_paste_center_matches=sum(a['center_flash_matches'] for a in out),missing=[a for a in out if a['missing_paste_flash_pads']],excluded=non)
print(json.dumps(summary,ensure_ascii=False,indent=2))
pathlib.Path('RP1_S2_CPL_coordinate_audit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
