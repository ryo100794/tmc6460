import json,math,collections
from pathlib import Path
from shapely import Point,Polygon,LineString,union_all,make_valid,box
D=Path('../A255_evidence');a,b=[json.load(open(D/(n+'_native_extract.json'))) for n in ['base','new']]
raw=json.load(open('evidence/raw.json'))
def G(o):return union_all([make_valid(Polygon(p,h))for p,h in o['ps']])
def trace(t):return LineString([t['start'],t['end']]).buffer(t['width']/2,quad_segs=64)
def angles(x):
 d=collections.defaultdict(list)
 for k,t in x['tracks'].items():
  for a,b in [('start','end'),('end','start')]:d[t['layer'],t['net'],tuple(t[a])].append((k,t[b],t['width']))
 out=[];width=[]
 for (layer,net,p),v in d.items():
  if len(v)!=2:continue
  k,l=v
  a=[k[1][i]-p[i] for i in (0,1)];b=[l[1][i]-p[i] for i in (0,1)]
  th=180-math.degrees(math.acos(max(-1,min(1,sum(x*y for x,y in zip(a,b))/math.hypot(*a)/math.hypot(*b)))))
  if th>45.1:out.append(dict(layer=layer,net=net,pt=p,turn=th,ids=[k[0],l[0]]))
  if abs(k[2]-l[2])>1e-6:width.append(dict(layer=layer,net=net,pt=p,widths=[k[2],l[2]]))
 return dict(turns_gt45=out,width_changes=width)
aa,bb=angles(a),angles(b)
t0,t1=a['tracks'],b['tracks'];delta=[k for k in set(t0)|set(t1) if t0.get(k)!=t1.get(k)]
z0={(o['id'],o['layer']):o for o in a['zones']};z1={(o['id'],o['layer']):o for o in b['zones']}
zd=[]
for k in sorted(set(z0)|set(z1)):
 if k not in z0 or k not in z1:raise ValueError(k)
 g,h=G(z0[k]),G(z1[k]);dif=g.symmetric_difference(h)
 if dif.area>1e-10:zd.append(dict(zone=k,delta_mm2=dif.area,bounds=dif.bounds))
metrics=[]
for net in ['USB_VBUS','BUCK_VIN']:
 p=union_all([G(o) for o in raw['copper'] if o['layer']=='F.Cu' and o['net']==net and o['kind']!='trace'])
 o=union_all([trace(t)for t in t0.values() if t['net']==net and t['layer']=='F.Cu']+[p]);n=union_all([trace(t)for t in t1.values() if t['net']==net and t['layer']=='F.Cu']+[p])
 added=n.difference(o);removed=o.difference(n); g=union_all([G(o)for o in raw['copper']if o['layer']=='F.Cu'and o['net']!=net])
 metrics.append(dict(net=net,added_mm2=added.area,removed_mm2=removed.area,added_bounds=added.bounds if not added.is_empty else None,removed_bounds=removed.bounds if not removed.is_empty else None,added_foreign_clearance_mm=added.distance(g) if not added.is_empty else None))
result=dict(old_tracks=len(t0),new_tracks=len(t1),diff_tracks=len(delta),changed_track_ids=sorted(delta),before=aa,after=bb,all_vias_unchanged=a['vias']==b['vias'],all_footprints_and_pads_unchanged=a['footprints']==b['footprints'],zone_geometry_changes=zd,local_copper_diff=metrics)
print(json.dumps(result,ensure_ascii=False,indent=2));(D/'full_geometry_check.json').write_text(json.dumps(result,indent=2))
