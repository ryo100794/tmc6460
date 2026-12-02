import pathlib as P,json,re,math,collections,csv,sys,hashlib,itertools
here=P.Path(__file__).parent
exec((here/'parser.py').read_text())
root=P.Path(sys.argv[1]); pcb=next(root.glob('cad/*.kicad_pcb')); b=parse(pcb.read_text()); sha=hashlib.sha256(pcb.read_bytes()).hexdigest(); assert sha.startswith('e121c63e72ccad46')
origin=list(map(float,get(get(b,'setup'),'aux_axis_origin')[1:])); cat=json.loads((here/'fresh_catalog_geometry.json').read_text())['records']
refs={'Q301':'C6225451','R201':'C2080681','J1':'C5143397','J4':'C5143489','J5':'C594379'}
cpl={r['Designator']:r for r in csv.DictReader(next(root.glob('assembly/*_CPL.csv')).open(encoding='utf-8-sig'))}
summary=[]; detail=[]
for f in sub(b,'footprint'):
 ref=next(x[2] for x in sub(f,'property') if x[1]=='Reference')
 if ref not in refs:continue
 at=get(f,'at');x,y=map(float,at[1:3]);rot=float(at[3])%360 if len(at)>3 else 0; ax,ay=x-origin[0],origin[1]-y
 pp=collections.defaultdict(list)
 for p in sub(f,'pad'):
  if p[1] and 'F.Cu' in get(p,'layers')[1:]:
   u,v=map(float,get(p,'at')[1:3]);dx,dy=spin(u,-v,rot); pp[p[1]].append((ax+dx,ay+dy,get(p,'net')[-1] if get(p,'net') else ''))
 code=refs[ref]; t=cat[code]; native=cpl[ref]; base=dict(ref=ref,code=code,pcb_sha256=sha,native_x_mm=ax,native_y_mm=ay,native_angle_deg=rot,cpl_x=native['Mid X'],cpl_y=native['Mid Y'],cpl_rotation=native['Rotation'],status='HOLD_NOT_FOR_UPLOAD')
 if 'pads' not in t: summary.append(dict(base,reason=t['error']));continue
 hx,hy=t['head']; qq={n:((u-hx)*.254,(hy-v)*.254) for n,u,v in t['pads']}
 # electrical mapping: grouped terminals on USB, duplicate physical electrodes on Q301, mechanical tabs on JST
 maps={n:n for n in qq if n in pp}
 if ref=='Q301':maps.update({'7':'1','8':'4'})
 if ref=='J1':maps.update({'A1B12':'A1','A4B9':'A4','B1A12':'B1','B4A9':'B4',**{n:'S1' for n in ['8','9','10','11']}})
 if ref=='J4':maps.update({'9':'MP','10':'MP'})
 if ref=='J5':maps.update({'4':'MP','5':'MP'})
 # fit unique signal pads first; assign duplicate pads with one-to-one matching after alignment
 unique=[n for n,k in maps.items() if len(pp[k])==1 and list(maps.values()).count(k)==1]; fits=[]
 for ang in [0,90,180,270]:
  ds=[(pp[maps[n]][0][0]-spin(*qq[n],ang)[0],pp[maps[n]][0][1]-spin(*qq[n],ang)[1]) for n in unique]; ox=sum(a for a,b in ds)/len(ds);oy=sum(b for a,b in ds)/len(ds);e=[math.hypot(a-ox,b-oy) for a,b in ds];fits.append((sum(v*v for v in e),ang,ox,oy))
 _,ang,ox,oy=min(fits); errors=[]
 for k in set(maps.values()):
  ns=sorted(n for n in maps if maps[n]==k); ps=pp[k]; choices=[]
  for perm in itertools.permutations(ps,len(ns)):
   vals=[]
   for n,p in zip(ns,perm):
    u,v=spin(*qq[n],ang); xx,yy=u+ox,v+oy; vals.append((math.hypot(xx-p[0],yy-p[1]),n,p,xx,yy))
   choices.append((sum(a[0]**2 for a in vals),vals))
  for e,n,p,xx,yy in min(choices,key=lambda a:a[0])[1]:
   errors.append(e); detail.append(dict(ref=ref,code=code,catalog_pad=n,cad_pad=k,net=p[2],catalog_fit_x_mm=round(xx,6),catalog_fit_y_mm=round(yy,6),cad_x_mm=round(p[0],6),cad_y_mm=round(p[1],6),residual_mm=round(e,6)))
 summary.append(dict(base,uuid=t['uuid'],matched_physical_pads=len(errors),fit_angle_deg=ang,catalog_origin_x_mm=round(ox,6),catalog_origin_y_mm=round(oy,6),origin_dx_mm=round(ox-ax,6),origin_dy_mm=round(oy-ay,6),max_pad_residual_mm=round(max(errors),6),reason='DB origin is not validated machine placement center; candidate rotation only; no adoption'))
for name,rs in [('candidate_CPL_delta_NOT_FOR_UPLOAD.csv',summary),('pin_mapping.csv',detail)]:
 with (here/name).open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rs for k in r)));w.writeheader();w.writerows(rs)
print(json.dumps(summary,ensure_ascii=False,indent=2))
