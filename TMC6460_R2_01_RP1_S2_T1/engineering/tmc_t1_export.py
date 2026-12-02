#!/usr/bin/python3
"""Export and validate TMC T1 changes over the verified RP1/S2 baseline.

Requires KiCad 9 pcbnew, kicad-cli, Inkscape and Pillow. This script never
changes the source PCB. Run only after PCB and schematic writers finish.
"""
from pathlib import Path
from collections import Counter
from itertools import combinations
import argparse, copy, csv, hashlib, json, math, re, shutil, subprocess, zipfile
import xml.etree.ElementTree as ET
import pcbnew as k
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
REV = 'R2-01 RP1 S2 T1'
PREFIX = 'TMC6460_R2_01_RP1_S2_T1'
PCB = ROOT/'cad/TMC6460_R2_01.kicad_pcb'
OUT = ROOT/'review/tmc_t1_root'
OUT.mkdir(parents=True,exist_ok=True)

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write_json(p,j): Path(p).write_text(json.dumps(j,ensure_ascii=False,indent=2))
def xy(p): return [round(k.ToMM(p.x),6),round(k.ToMM(p.y),6)]
def top_blocks(text):
 depth=0;quoted=False;escaped=False;start=None;out=[]
 for i,ch in enumerate(text):
  if quoted:
   if escaped: escaped=False
   elif ch=='\\': escaped=True
   elif ch=='"':quoted=False
   continue
  if ch=='"':quoted=True;continue
  if ch=='(':
   if depth==1:start=i
   depth+=1
  elif ch==')':
   depth-=1
   if depth==1 and start is not None:out.append(text[start:i+1]);start=None
 return out
def tokens(s):return re.findall(r'"(?:\\.|[^"\\])*"|[^\s()]+|[()]',s)
def canonical(s): return ' '.join(tokens(s))
def read_board(path):
 b=k.LoadBoard(str(path));fps={}
 for fp in b.GetFootprints():
  pads=[]
  for p in fp.Pads():
   pads.append({'uuid':str(p.m_Uuid.AsString()),'number':p.GetNumber(),'net':p.GetNetname(),
    'xy':xy(p.GetPosition()),'size':xy(p.GetSize()),'drill':xy(p.GetDrillSize()),
    'shape':int(p.GetShape()),'rotation':round(p.GetOrientationDegrees(),6),
    'paste_front':p.IsOnLayer(k.F_Paste),'paste_back':p.IsOnLayer(k.B_Paste),
            'mask_expansion_mm':round(k.ToMM(p.GetSolderMaskExpansion(k.F_Mask)),6)})
  fps[fp.GetReference()]={'uuid':str(fp.m_Uuid.AsString()),'xy':xy(fp.GetPosition()),
   'rotation':round(fp.GetOrientationDegrees(),6),'side':b.GetLayerName(fp.GetLayer()),
            'value':fp.GetValue(),'library':str(fp.GetFPID().GetLibNickname())+':'+str(fp.GetFPID().GetLibItemName()),
   'pads':sorted(pads,key=lambda x:x['uuid'])}
 tracks={}
 for t in b.GetTracks():
  d={'net':t.GetNetname(),'layer':b.GetLayerName(t.GetLayer())}
  if isinstance(t,k.PCB_VIA):d.update(kind='via',xy=xy(t.GetPosition()),diameter=round(k.ToMM(t.GetWidth(k.F_Cu)),6),drill=round(k.ToMM(t.GetDrillValue()),6),layers=[b.GetLayerName(t.TopLayer()),b.GetLayerName(t.BottomLayer())])
  else:d.update(kind='track',start=xy(t.GetStart()),end=xy(t.GetEnd()),width=round(k.ToMM(t.GetWidth()),6))
  tracks[str(t.m_Uuid.AsString())]=d
 graphics={};setup=None
 for block in top_blocks(Path(path).read_text()):
  typ=re.match(r'\(([^\s()]+)',block).group(1)
  if typ=='setup':setup=canonical(block)
  if typ.startswith('gr_'):
   uid=re.search(r'\(uuid\s+"?([a-fA-F0-9-]+)',block)
   if uid:graphics[uid.group(1)]={'type':typ,'body':canonical(block)}
 return {'source_sha256':sha(path),'footprints':fps,'tracks':tracks,'graphics':graphics,
  'setup':setup,'copper_layers':b.GetCopperLayerCount(),'aux_origin':xy(b.GetDesignSettings().GetAuxOrigin())}

def compare(before,after):
 errors=[];changes={'moved_footprints':[],'changed_board_graphics':[]}
 if set(before['footprints'])!=set(after['footprints']):errors.append('footprint inventory changed')
 for ref,a in before['footprints'].items():
  b=after['footprints'][ref]
  if (a['xy'],a['rotation'],a['side'])!=(b['xy'],b['rotation'],b['side']):
   changes['moved_footprints'].append({'ref':ref,'before':{x:a[x] for x in ['xy','rotation','side']},'after':{x:b[x] for x in ['xy','rotation','side']}})
  pa={(x['uuid'],x['number'],x['net']) for x in a['pads']};pb={(x['uuid'],x['number'],x['net']) for x in b['pads']}
  if pa!=pb:errors.append(ref+' pin/net assignment changed')
  if a['value']!=b['value']:errors.append(ref+' value changed')
  if ref in ['TP1','TP2','TP3','TP4','J1','U1'] and a!=b:errors.append(ref+' protected footprint changed')
 for uid,a in before['graphics'].items():
  if after['graphics'].get(uid)!=a:
   changes['changed_board_graphics'].append(uid)
   if a['type']=='gr_poly':errors.append('protected polygon/swan artwork changed: '+uid)
   if 'Edge.Cuts' in a['body']:errors.append('protected board outline changed: '+uid)
 protected={'USB_DP','USB_DM','RP_USB_DP','RP_USB_DM','VREG_LX','XIN','XOUT','XTAL_OUT','SWCLK','SWDIO'}
 for suffix in sorted(protected):
  a={u:t for u,t in before['tracks'].items() if t['net'].split('/')[-1]==suffix}
  b={u:t for u,t in after['tracks'].items() if t['net'].split('/')[-1]==suffix}
  if a!=b:errors.append('protected RP/USB/debug routing changed: '+suffix)
 if before['setup']!=after['setup']:errors.append('board setup/stackup changed')
 changes['removed_track_uuids']=sorted(set(before['tracks'])-set(after['tracks']))
 changes['added_track_uuids']=sorted(set(after['tracks'])-set(before['tracks']))
 changes['changed_track_uuids']=sorted(u for u in set(before['tracks'])&set(after['tracks']) if before['tracks'][u]!=after['tracks'][u])
 changes['errors']=errors
 return changes

def physical_review(board,baseline_geom):
 fps={f.GetReference():f for f in board.GetFootprints()};out={}
 for ref,g in baseline_geom.items():
  if ref not in fps:continue
  fp=fps[ref];ox,oy,oa=g['position'];nx,ny=xy(fp.GetPosition());na=fp.GetOrientationDegrees()
  d=math.radians(oa-na);co,si=math.cos(d),math.sin(d)
  def move_rect(box):
   if box is None:return None
   pts=[(x-ox,y-oy) for x in [box[0],box[2]] for y in [box[1],box[3]]]
   ps=[(nx+co*x-si*y,ny+si*x+co*y) for x,y in pts]
   return [min(p[0] for p in ps),min(p[1] for p in ps),max(p[0] for p in ps),max(p[1] for p in ps)]
  h=copy.deepcopy(g);h['position']=[nx,ny,na];h['side']=board.GetLayerName(fp.GetLayer())
  for name in ['nominal_body','review_body']:h[name]=move_rect(g.get(name))
  h['pads']=[]
  for p in fp.Pads():
   bb=p.GetBoundingBox()
   h['pads'].append({'number':p.GetNumber(),'net':p.GetNetname(),'xy':xy(p.GetPosition()),'front':p.IsOnLayer(k.F_Cu),'back':p.IsOnLayer(k.B_Cu),
    'rect':[k.ToMM(bb.GetX()),k.ToMM(bb.GetY()),k.ToMM(bb.GetRight()),k.ToMM(bb.GetBottom())]})
  out[ref]=h
 def intersection(a,b):return min(a[2],b[2])-max(a[0],b[0]),min(a[3],b[3])-max(a[1],b[1])
 bodies=[];foreign=[];near=[]
 for a,b in combinations(out,2):
  aa=out[a].get('review_body');bb=out[b].get('review_body')
  if aa is None or bb is None or out[a]['side']!=out[b]['side']:continue
  dx,dy=intersection(aa,bb)
  if dx>1e-5 and dy>1e-5:bodies.append({'a':a,'b':b,'overlap_mm':[dx,dy]})
  else:
   gap=math.hypot(max(0,-dx),max(0,-dy))
   if gap<=0.15001:near.append({'a':a,'b':b,'gap_mm':round(gap,6)})
 for a,h in out.items():
  aa=h.get('review_body')
  if aa is None:continue
  for b,j in out.items():
   if a==b:continue
   for p in j['pads']:
    if not p['front' if h['side']=='F.Cu' else 'back']:continue
    dx,dy=intersection(aa,p['rect'])
    if dx>1e-5 and dy>1e-5:foreign.append({'body':a,'pad':b+'.'+p['number'],'overlap_mm':[dx,dy]})
 return out,{'body_intersections':bodies,'body_other_pad_intersections':foreign,'clearances_at_or_below_0p15mm':near,
  'method':'Transform the verified RP1/S2 conservative body envelopes with native new placements; compare independently to actual native pad bounding boxes. Placement/process tolerance is not certified.'}

def run(cmd):
 p=subprocess.run(cmd,capture_output=True,text=True)
 if p.returncode:raise RuntimeError('Command failed: '+repr(cmd)+'\n'+p.stdout+p.stderr)
 return p.stdout+p.stderr

def export_assembly(board,parts):
 fps={f.GetReference():f for f in board.GetFootprints()};out=ROOT/'assembly'
 pop=sorted((p for p in parts if p.get('assembly')=='JLCPCB'),key=lambda x:x['ref'])
 assert len(parts)==84 and len(pop)==75
 for p in parts:
  ref=p['ref'];fp=fps[ref]
  for pad in fp.Pads():
   if p['assembly']!='JLCPCB':assert not pad.IsOnLayer(k.F_Paste) and not pad.IsOnLayer(k.B_Paste),ref
 for kind,head in [('BOM',['Comment','Designator','Footprint','LCSC Part #']),('CPL',['Designator','Mid X','Mid Y','Layer','Rotation'])]:
  with (out/(PREFIX+'_'+kind+'.csv')).open('w',newline='',encoding='utf-8-sig') as f:
   w=csv.writer(f);w.writerow(head)
   for p in pop:
    fp=fps[p['ref']];x,y=xy(fp.GetPosition());rot=fp.GetOrientationDegrees()%360
    assert fp.GetLayer()==k.F_Cu and p.get('jlc')
    if kind=='BOM':w.writerow([p.get('mpn',p['value']),p['ref'],fp.GetFPID().GetLibItemName(),p['jlc']])
    else:w.writerow([p['ref'],f'{x:.4f}mm',f'{32-y:.4f}mm','Top',f'{rot:.4f}'])
 with (out/(PREFIX+'_all_components.csv')).open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.writer(f);w.writerow(['Reference','Value','MPN','LCSC','Assembly','Footprint','X_mm','Y_mm_from_top','Rotation_KiCad_deg'])
  for p in parts:
   fp=fps[p['ref']];x,y=xy(fp.GetPosition())
   w.writerow([p['ref'],p['value'],p.get('mpn',''),p.get('jlc',''),p['assembly'],p['footprint'],x,y,fp.GetOrientationDegrees()])
 # Preserve the separately updated catalog-rotation review, while recomputing
 # every XY and native angle from the final board. No factory acceptance exists.
 offsets={'D101':180,'D401':180,'J4':180,'J5':180,'Q101':180,'U3':180,'U5':270,'U6':270,'U7':270}
 with (out/(PREFIX+'_CPL.csv')).open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
 candidates=copy.deepcopy(rows)
 for row in candidates:
  ref=row['Designator'];row['Rotation']=f'{(float(row["Rotation"])+offsets.get(ref,0))%360:.4f}'
 with (out/(PREFIX+'_CPL_ROTATION_REVIEW_NOT_FOR_UPLOAD.csv')).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(candidates)
 write_json(OUT/'cpl_rotation_integration.json',{'source':'sources/cpl_rotation_review_rp1_s2/',
  'source_drive_id':'1NkfdxbBXEqKWCu2vVHyOZu8t13aF8-KM','source_modified_utc':'2026-11-30T03:48:11.750Z',
  'source_zip_sha256':'6d62c94b08588baf3ab4c3184702dd2ee0406eea8e3a4b1457cb058b5cb6c837',
  'rotation_offsets_from_native_degrees':offsets,'all_xy_reexported_from_current_native_board':True,
  'J1_body_center_preserved':True,'Q301_electrode_mapping_and_factory_preview':'pending',
  'factory_accepted':False})
 (out/'README_assembly_ja.txt').write_text('TMC6460 R2-01 RP1 S2 T1 実装座標・検討用\n\n'
  'BOMは表面実装75部品。CPL.csvは最終KiCad基板の基準点・回転を出力した監査用の原値です。\n'
  'CPL_ROTATION_REVIEW_NOT_FOR_UPLOAD.csvはDriveの03:48Z回転監査に基づき9部品の角度候補を引き継ぎ、全XYを最終配置から再計算した検討用です。\n'
  '9部品はD101/D401/J4/J5/Q101/U3/U5/U6/U7です。機械で使う部品中心・極性・Q301の電極対応と工場プレビューは未確認です。\n'
  'J1は本体中心と現座標を保持し、EasyEDAの原点に合わせた+1.427503 mmの移動を行っていません。\n'
  'TMC6460と端子台は手実装のためBOM/CPLから除外しています。\n'
  '原点は基板左下。KiCadの(0,32) mmに対応し、X右向き・Y上向きです。\n'
  '元RP1 S2の監査資料はsources/cpl_rotation_review_rp1_s2/に履歴として保存しています。\n'
  'これらは製造承認済みCPLではありません。旧座標表や旧Gerberと混在させないでください。\n')

def export_manufacturing():
 base=ROOT/'manufacturing';plot=base/(PREFIX+'_REVIEW_NOT_FOR_FAB');plot.mkdir(exist_ok=True)
 tmp=OUT/'export_snapshot';tmp.mkdir(exist_ok=True)
 snapshot=tmp/(PREFIX+'_REVIEW_NOT_FOR_FAB.kicad_pcb');shutil.copy2(PCB,snapshot)
 logs=[]
 logs.append(run(['kicad-cli','pcb','export','gerbers','--output',str(plot)+'/',
  '--layers','F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste,Edge.Cuts',
  '--use-drill-file-origin','--no-netlist','--subtract-soldermask',str(snapshot)]))
 logs.append(run(['kicad-cli','pcb','export','drill','--output',str(plot)+'/',
  '--format','excellon','--drill-origin','plot','--excellon-units','mm','--excellon-separate-th',str(snapshot)]))
 (OUT/'manufacturing_export_log.txt').write_text('\n'.join(logs))
 readme=(base/'README_manufacturing.txt').read_text().split('\nT1:')[0].rstrip()+'\n'
 readme=readme.replace('R2-01 RP1 S2 /','R2-01 RP1 S2 T1 /')
 readme=re.sub(r'PCB SHA256: [a-f0-9]+','PCB SHA256: '+sha(PCB),readme)
 readme+='\nT1: U2 soldermask expansion is +0.05 mm per side. Use current CPL after TMC passive relocation.\n'
 readme+='Manual EP stencil windows have R0.05 mm corners; coverage is 64.7484%. The four-pattern sheet remains separate.\n'
 readme+='Additional 0.40/0.20 mm vias in/touching pads require resin fill, planarization and copper capping:\n'
 readme+='  C201.2 GND (7.600,17.350), C202.2 GND (10.725,18.400), R201.2 GND (8.400,16.325), C208.1 VCP (7.000,7.900).\n'
 readme+='These coordinates are native PCB top-view mm, not lower-left CPL coordinates.\n'
 (base/'README_manufacturing.txt').write_text(readme)
 (plot/'README_NOT_FOR_FAB.txt').write_text(readme)
 zpath=base/(PREFIX+'_REVIEW_NOT_FOR_FAB_gerber.zip')
 with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as z:
  for p in sorted(plot.iterdir()):z.write(p,p.name)
 with zipfile.ZipFile(zpath) as z:assert z.testzip() is None
 return plot,zpath

def export_previews():
 ns='http://www.w3.org/2000/svg';ET.register_namespace('',ns)
 render=OUT/'native_svg';render.mkdir(exist_ok=True)
 for side in ['front','back']:
  prefix='F' if side=='front' else 'B'
  svg=ET.Element('{'+ns+'}svg',{'version':'1.1','width':'22mm','height':'32mm','viewBox':'0 0 22 32'})
  ET.SubElement(svg,'{'+ns+'}title').text=PREFIX+' '+side+' direct view'
  ET.SubElement(svg,'{'+ns+'}desc').text='Exact native mask and silkscreen paths. Board outline 22 x 32 mm.'
  ET.SubElement(svg,'{'+ns+'}rect',{'x':'0','y':'0','width':'22','height':'32','fill':'#174b3d'})
  group=ET.SubElement(svg,'{'+ns+'}g',{'transform':'translate(22 0) scale(-1 1)' if side=='back' else 'translate(0 0)'})
  for layer,color in [(prefix+'.Mask','#d9b65d'),(prefix+'.Silkscreen','#f6f8f7')]:
   raw=render/(side+'_'+layer.replace('.','_')+'.svg')
   run(['kicad-cli','pcb','export','svg','--output',str(raw),'--layers',layer,'--page-size-mode','1',
    '--exclude-drawing-sheet','--black-and-white','--drill-shape-opt','0','--mode-single',str(PCB)])
   tree=ET.fromstring(raw.read_text())
   for g in list(tree):
    if g.tag.endswith(('title','desc')):continue
    for el in g.iter():
     for attr,val in list(el.attrib.items()):
      if attr in ['style','fill','stroke']:el.set(attr,val.replace('#000000',color))
    group.append(g)
  path=ROOT/'review'/(PREFIX+'_'+side+'.svg');ET.ElementTree(svg).write(path,encoding='UTF-8',xml_declaration=True)
  png=path.with_suffix('.png')
  run(['inkscape',str(path),'--export-type=png','--export-filename='+str(png),'--export-width=990'])
 a=Image.open(ROOT/'review'/(PREFIX+'_front.png')).convert('RGB');b=Image.open(ROOT/'review'/(PREFIX+'_back.png')).convert('RGB')
 im=Image.new('RGB',(2200,1710),'#f4f7fa');d=ImageDraw.Draw(im)
 font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
 big=ImageFont.truetype(font,40);small=ImageFont.truetype(font,25)
 d.text((70,25),'TMC6460  R2-01 RP1 S2 T1',font=big,fill='#17384e')
 d.text((70,85),'22 x 32 mm / 6 layers / side USB-C / four rear SWD contacts',font=small,fill='#526776')
 d.text((80,132),'FRONT',font=small,fill='#17384e');d.text((1130,132),'BACK (direct view)',font=small,fill='#17384e')
 im.paste(a,(70,180));im.paste(b,(1130,180))
 d.text((70,1645),'Native mask + silkscreen. RP1 circuitry and S2 swan retained. Review before manufacture.',font=small,fill='#526776')
 im.save(ROOT/(PREFIX+'_preview.png'))

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--capture-baseline',type=Path);ap.add_argument('--export',action='store_true');args=ap.parse_args()
 baselinefile=ROOT/'sources/baseline_rp1_s2_semantics.json'
 if args.capture_baseline:
  snap=read_board(args.capture_baseline/'cad/TMC6460_R2_01.kicad_pcb')
  snap['source_package_sha256']='178372056047a522bf2db6a4f9974030c475edd00f73427fd8f7c31828df6dc6'
  snap['source_drive_id']='1vUtQ9U_cX1gnlm8huZm_3ewIpXdtKDlm'
  write_json(baselinefile,snap)
  shutil.copy2(args.capture_baseline/'review/final_physical_geometry.json',ROOT/'sources/baseline_rp1_s2_body_geometry.json')
  shutil.copy2(args.capture_baseline/'review/components.json',ROOT/'sources/baseline_rp1_s2_components.json')
  print('Baseline captured',snap['source_sha256']);return
 before=json.loads(baselinefile.read_text());after=read_board(PCB);comparison=compare(before,after)
 write_json(OUT/'preservation_check.json',comparison)
 assert not comparison['errors'],comparison['errors']
 b=k.LoadBoard(str(PCB));parts=json.loads((ROOT/'review/components.json').read_text())
 oldparts=json.loads((ROOT/'sources/baseline_rp1_s2_components.json').read_text())
 assert parts==oldparts,'Component/BOM content changed; review explicitly before export'
 geom,physical=physical_review(b,json.loads((ROOT/'sources/baseline_rp1_s2_body_geometry.json').read_text()))
 write_json(OUT/'physical_geometry.json',geom);write_json(OUT/'physical_review.json',physical)
 assert not physical['body_intersections'],physical['body_intersections']
 assert not physical['body_other_pad_intersections'],physical['body_other_pad_intersections']
 assert after['aux_origin']==[0.0,32.0] and after['copper_layers']==6
 if args.export:
  export_assembly(b,parts);plot,zpath=export_manufacturing();export_previews()
  write_json(ROOT/'review/export_manifest.json',{'revision':REV,'release_status':'engineering_review_not_fabrication_release',
   'outline_mm':[22,32],'copper_layers':6,'component_count':84,'jlc_placements':75,'bom_cpl_rows':75,
   'assembly_counts':dict(Counter(p['assembly'] for p in parts)),
   'source_pcb_sha256':sha(PCB),'source_components_sha256':sha(ROOT/'review/components.json'),
   'gerber_files':[p.name for p in sorted(plot.iterdir())],'gerber_zip_sha256':sha(zpath),'no_order_placed':True})
 assert sha(PCB)==after['source_sha256'],'Source board changed during export'
 print(json.dumps({'preserved':not comparison['errors'],'moved_footprints':comparison['moved_footprints'],
  'physical_errors':len(physical['body_intersections'])+len(physical['body_other_pad_intersections']),
  'source_board_sha256':after['source_sha256'],'exported':args.export},ensure_ascii=False))

if __name__=='__main__':main()
