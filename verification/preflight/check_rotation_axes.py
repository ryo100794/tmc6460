import json, math, pathlib as P, re, sys, csv, hashlib
base=P.Path(__file__).resolve().parents[2]
import os
os.chdir(base)
api_dir=P.Path(sys.argv[1])
exec((base/'verification/preflight/parser.py').read_text())
pcb=base/'design/kicad/TMC6460_R2_01.kicad_pcb'
assert hashlib.sha256(pcb.read_bytes()).hexdigest()=='e121c63e72ccad46862cfa1d41bcd7a0433a62090d60d0cbd14f3b550c9ba827'
b=parse(pcb.read_text())
ox,oy=map(float,get(get(b,'setup'),'aux_axis_origin')[1:])
field=['Designator','Mid X','Mid Y','Layer','Rotation']
def read(p): return {r['Designator']:r for r in csv.DictReader(open(p,encoding='utf-8-sig'))}
quote=read('quote/inputs/cpl.csv')
template=read(next((base/'assembly').glob('*_CPL_ROTATION_REVIEW_NOT_FOR_UPLOAD.csv')))
catalog={r['ref']:r for r in csv.DictReader(open('design/analysis/placement/RP1_S2_catalog_geometry_fit.csv',encoding='utf-8-sig'))}
fps={next(p[2] for p in sub(f,'property') if p[1]=='Reference'):f for f in sub(b,'footprint')}
def pad_positions(f,x,y,a):
 out={}
 for p in sub(f,'pad'):
  if not p[1] or 'F.Cu' not in get(p,'layers')[1:]: continue
  px,py=map(float,get(p,'at')[1:3]); tx,ty=spin(px,-py,a)
  out.setdefault(p[1],[]).append((x+tx,y+ty))
 return out
def compare_catalog(code, pp):
 s=json.loads((api_dir/(code+'.json')).read_text())['result']['packageDetail']['dataStr']
 h=s['head']; hx,hy=h['x'],h['y']; p={}
 for shape in s['shape']:
  t=shape.split('~')
  if t[0]=='PAD':p[t[8]]=((float(t[2])-hx)*.254,(hy-float(t[3]))*.254)
 # Fit all numbered signal pads, omitting duplicated physical electrodes on Q301 pad 1/4.
 nums={'C51025839':['2','3','5','6'],'C5143489':[str(i) for i in range(1,9)],'C594379':['1','2','3']}[code]
 fits=[]
 for a in range(0,360,90):
  diff=[tuple(j-k for j,k in zip(pp[n][0],spin(*p[n],a))) for n in nums]
  dx,dy=[sum(t)/len(t) for t in zip(*diff)]
  err=math.sqrt(sum((x-dx)**2+(y-dy)**2 for x,y in diff)/len(diff))
  fits.append((err,a,dx,dy))
 fits.sort(); rms,a,dx,dy=fits[0]
 body=next(t.split('~')[3] for t in s['shape'] if t.startswith('SOLIDREGION~99'))
 pairs=list(zip(*[iter(map(float,re.findall(r'-?\d+(?:\.\d+)?',body)))]*2))
 xb,yb=[(min(c)+max(c))/2 for c in zip(*pairs)]
 tx,ty=spin((xb-hx)*.254,(hy-yb)*.254,a)
 if code=='C51025839':
  maps={'1':'1','2':'2','3':'3','4':'4','5':'5','6':'6','7':'4','8':'1'}
 else:
  maps={n:n if n in nums else 'MP' for n in p}
 error=[]
 for n,target in maps.items():
  tx1,ty1=spin(*p[n],a); ideal=(tx1+dx,ty1+dy)
  error.append(min(math.dist(ideal,pos) for pos in pp[target]))
 return a, (dx,dy), (tx+dx,ty+dy),rms,fits[1][0],max(error)
angles={'D101':270,'D401':270,'J4':90,'J5':180,'Q101':90,'U3':180,'U5':0,'U6':90,'U7':0}
codes={'J4':'C5143489','J5':'C594379','Q301':'C51025839'}
proof=[]
centroid_adjustments={'J4':(20.1000,12.0000),'J5':(18.9000,1.9500)}
for n, row in quote.items():
 f=fps[n]; at=get(f,'at');xx,yy=map(float,at[1:3]); a=float(at[3])%360 if len(at)>3 else 0
 x,y=xx-ox,oy-yy
 readxy=lambda i:float(row[i].removesuffix('mm'))
 assert math.dist((x,y),(readxy('Mid X'),readxy('Mid Y'))) < .000002,(n,x,y,row)
 assert row['Layer']=='Top' and get(f,'layer')[1]=='F.Cu'
 assert float(row['Rotation'])%360==a or n=='Q301'
 if n in codes:
  vals=compare_catalog(codes[n],pad_positions(f,x,y,a))
  assert vals[0]==angles.get(n,270) and vals[3] < .004
  assert vals[-1] < .05
  print(n, vals)
  pno='1'
 elif n=='J1': pno='A1'
 else:pno='1' if n=='R201' else ''
 co=catalog.get(n,{}) if n!='Q301' else {}
 baseangle=angles.get(n,int(float(row['Rotation'])))
 if n in angles: assert int(float(template[n]['Rotation']))==baseangle==int(co['fit_angle_deg'])
 pinlist=pad_positions(f,x,y,a).get(pno,[]) if pno else []
 pin=pinlist[0] if pinlist else None
 body={'J1':(3.5999972,7.2799746)}.get(n)
 ref=None
 if n in codes: ref,body=vals[1],vals[2]
 elif n=='J1':ref=(5.027503,7.280000)
 status=('alternate_catalog_axis_check' if n=='Q301' else 'catalog_numbered_pad_angle_axis_check' if n in ('J4','J5') else 'catalog_numbered_pad_angle_review_land_difference' if n in angles else 'gct_body_axis_and_a1' if n=='J1' else 'nonpolar_symmetric_0402_catalog_axis_unavailable' if n=='R201' else 'native_axis_checked_catalog_geometry_not_readopted')
 cx,cy=centroid_adjustments.get(n,(x,y))
 if n in centroid_adjustments: assert math.dist((cx,cy),body) < .003
 proof.append([n,codes.get(n,co.get('code','')),f'{x:.4f}',f'{y:.4f}',f'{a:.4f}',row['Rotation'],f'{baseangle:.4f}',*[f'{v:.6f}' if v is not None else '' for pair in ((ref or (None,None)),(body or (None,None)),(pin or (None,None))) for v in pair],pno,f'{cx:.4f}',f'{cy:.4f}',status])
 if n in centroid_adjustments: row['Mid X'],row['Mid Y']=f'{cx:.4f}mm',f'{cy:.4f}mm'
 row['Rotation']=f'{baseangle:.4f}'
assert len(quote)==75 and set(quote)==set(template)
assert {'U2','J2','J3'}.isdisjoint(quote)
original=read('quote/inputs/cpl.csv')
assert {n for n,row in quote.items() if row['Rotation'] != original[n]['Rotation']}==set(angles)
assert {n for n,row in quote.items() if (row['Mid X'],row['Mid Y']) != (original[n]['Mid X'],original[n]['Mid Y'])}==set(centroid_adjustments)
with open('quote/inputs/cpl_rotation_checked_NOT_FOR_FAB.csv','w',encoding='utf-8-sig',newline='') as out:
 w=csv.DictWriter(out,field);w.writeheader();w.writerows(quote.values())
with open('verification/preflight/cpl_rotation_axis_readback.csv','w',encoding='utf-8-sig',newline='') as out:
 w=csv.writer(out);w.writerow('ref code prior_cpl_axis_x_mm prior_cpl_axis_y_mm native_deg prior_quote_deg review_deg easyeda_ref_x_mm easyeda_ref_y_mm nominal_catalog_body_x_mm nominal_catalog_body_y_mm cad_pad_x_mm cad_pad_y_mm cad_pad_id review_axis_x_mm review_axis_y_mm status'.split());w.writerows(proof)
