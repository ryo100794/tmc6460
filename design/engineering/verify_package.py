#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess,tempfile
p=argparse.ArgumentParser();p.add_argument('--cad',action='store_true');a=p.parse_args()
root=Path(__file__).resolve().parents[1];m=json.loads((root/'manifest.json').read_text())
errors=[]
for rec in m['files']:
 f=root/rec['path']
 if not f.exists() or hashlib.sha256(f.read_bytes()).hexdigest()!=rec['sha256']:errors.append(rec['path'])
print(json.dumps({'hash_checked_files':len(m['files']),'hash_errors':errors},ensure_ascii=False,indent=2));assert not errors
if a.cad:
 with tempfile.TemporaryDirectory(prefix='tmc6460_verify_') as temp:
  t=Path(temp);shutil.copytree(root/'cad',t/'cad');pcb=t/'cad/TMC6460_R2_01.kicad_pcb';sch=pcb.with_suffix('.kicad_sch')
  for cmd in [['kicad-cli','sch','erc','--format','json','--output',str(t/'erc.json'),str(sch)],['kicad-cli','pcb','drc','--schematic-parity','--format','json','--output',str(t/'drc.json'),str(pcb)]]:
   r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode==0,r.stdout+r.stderr
  e=json.loads((t/'erc.json').read_text());d=json.loads((t/'drc.json').read_text())
  es=[v for s in e['sheets'] for v in s['violations']];bad=[v for v in d['violations'] if v['type'] not in ['courtyards_overlap','copper_sliver']]
  print(json.dumps({'erc':len(es),'unexpected_drc':len(bad),'unconnected':len(d['unconnected_items']),'parity':len(d.get('schematic_parity',[])),'retained_drc_findings':len(d['violations'])},indent=2))
  assert not(es or bad or d['unconnected_items'] or d.get('schematic_parity',[]))
