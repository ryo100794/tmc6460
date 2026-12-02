import csv,json,math,glob,collections,os,re,pcbnew
P='TMC6460_R2_01_RP1_S2'
def rows(p): return list(csv.DictReader(open(glob.glob(f'{P}/assembly/{p}')[0],encoding='utf-8-sig',newline='')))
cat={c['code']:c for c in json.load(open('easyeda_parsed.json'))}
cpl={r['Designator']:r for r in rows('*CPL.csv')}; bom=rows('*BOM.csv')
b=pcbnew.LoadBoard(glob.glob(f'{P}/cad/*.kicad_pcb')[0]); f={x.GetReference():x for x in b.GetFootprints()}
o=b.GetDesignSettings().GetAuxOrigin()
def pos(p): return ((p.x-o.x)/1e6,(o.y-p.y)/1e6)
def spin(x,y,a): return (x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a))
def calc(r):
 ref,c,mpn=r['Designator'],r['LCSC Part #'],r['Comment']; t=cat.get(c,{})
 base=cpl[ref]; ex,ey=pos(f[ref].GetPosition()); native=float(base['Rotation'])
 a={'ref':ref,'mpn':mpn,'catalog_mpn':t.get('mpn',''),'code':c,'catalog_uuid':t.get('uuid',''),'catalog_package':t.get('name',''),'anchor_X_mm':ex,'anchor_Y_mm':ey,'KiCad_deg':native}
 if not t.get('pads'): return dict(a,status='catalog_missing')
 # Exact numbered copper pads. Paste-only and unnumbered mechanical NPTH are not directional fit inputs.
 pp=collections.defaultdict(list); qq=collections.defaultdict(list)
 for p in f[ref].Pads():
  n=p.GetNumber()
  if n and p.IsOnLayer(pcbnew.F_Cu): pp[n].append(pos(p.GetPosition()))
 hx,hy=map(float,t['head'])
 for p in t['pads']:
  n=p['n']
  if n and p['layer'] in ('1','11'): qq[n].append(((p['x']-hx)*.254,(hy-p['y'])*.254))
 good=sorted(k for k in (set(pp)&set(qq)) if len(pp[k])==len(qq[k])==1)
 unp=sorted(set(pp)-set(good)); unq=sorted(set(qq)-set(good))
 if len(good)<2: return dict(a,status='pin_mapping_required',pcb_pad_ids=' '.join(sorted(pp)),catalog_pad_ids=' '.join(sorted(qq)))
 fits=[]
 for angle in (0,90,180,270):
  p2=[spin(*qq[k][0],math.radians(angle)) for k in good]
  offsets=[(pp[k][0][0]-px,pp[k][0][1]-py) for k,(px,py) in zip(good,p2)]
  x=sum(s[0] for s in offsets)/len(good); y=sum(s[1] for s in offsets)/len(good)
  rr=[math.hypot(v-x,w-y) for v,w in offsets]
  fits.append((math.sqrt(sum(z*z for z in rr)/len(rr)),max(rr),angle,x,y))
 fits.sort(); rms,mx,ang,x,y=fits[0]
 if ref=='J1': status='pin_mapping_required'
 elif not unp and not unq and mx<=.06 and fits[1][0]-rms>=.11: status='numbered_fit'
 elif not unp and not unq and mx<=.16 and fits[1][0]-rms>=.11: status='fit_land_pattern_diff_review'
 else: status='review'
 if mpn.casefold()!=t.get('mpn','').casefold() and status=='numbered_fit': status='mpn_text_review'
 return dict(a,matched_pads=len(good),unpaired_pcb=' '.join(unp),unpaired_catalog=' '.join(unq),fit_angle_deg=ang,fit_max_residual_mm=round(mx,6),runner_up_rms_mm=round(fits[1][0],6),angle_delta_deg=(ang-native+180)%360-180,catalog_reference_X_mm=round(x,6),catalog_reference_Y_mm=round(y,6),catalog_reference_dX_mm=round(x-ex,6),catalog_reference_dY_mm=round(y-ey,6),status=status)
ans=[calc(r) for r in bom]
keys=list(dict.fromkeys(k for r in ans for k in r))
with open('RP1_S2_catalog_geometry_fit.csv','w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(ans)
json.dump(ans,open('fit.json','w'),ensure_ascii=False,indent=2)
print(collections.Counter(r['status'] for r in ans))
for r in ans:
 if r['status']!='numbered_fit' or r.get('angle_delta_deg')!=0 or abs(r.get('catalog_reference_dX_mm',0))>.05 or abs(r.get('catalog_reference_dY_mm',0))>.05: print(r['ref'],r['code'],r['mpn'],r['catalog_mpn'],r['KiCad_deg'],r.get('fit_angle_deg'),r.get('fit_max_residual_mm'),r['status'],r.get('unpaired_pcb'),r.get('unpaired_catalog'),r.get('catalog_reference_dX_mm'),r.get('catalog_reference_dY_mm'))
