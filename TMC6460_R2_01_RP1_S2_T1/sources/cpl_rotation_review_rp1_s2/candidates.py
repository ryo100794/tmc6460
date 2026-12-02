import csv,glob,hashlib,json,pathlib
base=pathlib.Path('TMC6460_R2_01_RP1_S2/assembly')
src=next(base.glob('*CPL.csv'))
original=src.read_bytes()
with src.open(encoding='utf-8-sig',newline='') as f:
 r=csv.DictReader(f); columns=r.fieldnames; rows=list(r)
fits={a['ref']:a for a in json.load(open('fit.json'))}
changes={'D101':270,'D401':270,'J4':90,'J5':180,'Q101':90,'U3':180,'U5':0,'U6':90,'U7':0}
for ref,val in changes.items():
 assert fits[ref]['fit_angle_deg']==val and fits[ref]['runner_up_rms_mm']-fits[ref]['fit_max_residual_mm']>0.11,ref
old=[a.copy() for a in rows]
for a in rows:
 if a['Designator'] in changes: a['Rotation']=f"{changes[a['Designator']]:.4f}"
delta=[(o['Designator'],o['Rotation'],n['Rotation']) for o,n in zip(old,rows) if o!=n]
assert len(delta)==9
assert all(all(o[k]==n[k] for k in columns if k!='Rotation') for o,n in zip(old,rows))
assert src.read_bytes()==original
outfile=pathlib.Path('TMC6460_R2_01_RP1_S2_CPL_ROTATION_REVIEW_NOT_FOR_UPLOAD.csv')
with outfile.open('w',encoding='utf-8-sig',newline='') as w:
 c=csv.DictWriter(w,fieldnames=columns);c.writeheader();c.writerows(rows)
print('changes:',delta)
print('input:',hashlib.sha256(original).hexdigest())
print('review:',hashlib.sha256(outfile.read_bytes()).hexdigest())
