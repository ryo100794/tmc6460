from pathlib import Path
import re,json,hashlib,shutil,sys,collections
import pcbnew as p
def expr_end(s,start):
 level=0;quoted=False;esc=False
 for i in range(start,len(s)):
  ch=s[i]
  if quoted:
   if esc:esc=False
   elif ch=='\\':esc=True
   elif ch=='"':quoted=False
  elif ch=='"':quoted=True
  elif ch=='(':level+=1
  elif ch==')':
   level-=1
   if level==0:return i+1
 raise ValueError('unbalanced')
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
root=Path(sys.argv[1]);cad=root/'design/kicad'
pcb=cad/'TMC6460_R2_01.kicad_pcb';b=p.LoadBoard(str(pcb));refs=collections.defaultdict(list)
for f in b.GetFootprints():
 id=f.GetFPID();refs[str(id.GetLibNickname())+':'+str(id.GetLibItemName())].append(f.GetReference())
schs=list(cad.glob('*.kicad_sch'));srefs={f for s in schs for f in re.findall(r'\(property "Footprint" "([^"]+)"',s.read_text()) if f}
assert srefs<=set(refs), srefs-set(refs)
mapping={old:('TMC6460:'+sorted(v)[0] if len(v)==1 else 'TMC6460:MountingHole_M2') for old,v in refs.items()}
assert len(set(mapping.values()))==len(mapping)
oldf=list(cad.glob('*.pretty/*.kicad_mod'));newlib=cad/'TMC6460.pretty';newlib.mkdir()
# Copy every live library footprint only, changing identifier/header. Retain model paths and all geometry.
for old,new in sorted(mapping.items()):
 lib,item=old.split(':',1);newitem=new.split(':',1)[1];a=cad/(lib+'.pretty')/(item+'.kicad_mod');s=a.read_text();assert s.startswith('(footprint "');q=re.sub(r'^\(footprint "[^"]+"',f'(footprint "{newitem}"',s,count=1);(newlib/(newitem+'.kicad_mod')).write_text(q)
for old in sorted(cad.glob('*.pretty')):
 if old!=newlib:shutil.rmtree(old)
(cad/'fp-lib-table').write_text('(fp_lib_table (version 7)\n  (lib (name "TMC6460") (type "KiCad") (uri "${KIPRJMOD}/TMC6460.pretty") (options "") (descr "Current assembly footprints only"))\n)\n')
symbol_ids=set(s for f in schs for s in re.findall(r'\(lib_id "R2_Schematic:([^"]+)"',f.read_text()))
# Local .kicad_sym has top-level symbol expressions, with no extends. Select only actively used symbols.
sym=cad/'R2_Schematic.kicad_sym';ss=sym.read_text()
assert '(extends ' not in ss
idx=ss.find('(symbol "');parts={}
while idx!=-1:
 end=expr_end(ss,idx);chunk=ss[idx:end];name=re.match(r'\(symbol "([^"]+)"',chunk)[1];parts[name]=chunk;idx=ss.find('(symbol "',end)
assert symbol_ids<=set(parts),symbol_ids-set(parts)
symout='(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor")\n'+'\n'.join(parts[x] for x in sorted(symbol_ids))+'\n)\n'
(cad/'TMC6460.kicad_sym').write_text(symout);sym.unlink()
(cad/'sym-lib-table').write_text('(sym_lib_table (version 7)\n (lib (name "TMC6460") (type "KiCad") (uri "${KIPRJMOD}/TMC6460.kicad_sym") (options "") (descr "Current schematic symbols only"))\n)\n')
# Stable KiCad project/sheet names, preserving UUIDs and page tree.
names={f.name:f.name.replace('TMC6460_R2_01','TMC6460') for f in [pcb,*schs,cad/'TMC6460_R2_01.kicad_pro',cad/'TMC6460_R2_01.kicad_dru']}
for f in [pcb,*schs,cad/'TMC6460_R2_01.kicad_pro',cad/'TMC6460_R2_01.kicad_dru']:
 s=f.read_text()
 for old,new in mapping.items():s=s.replace('"'+old+'"','"'+new+'"')
 s=s.replace('R2_Schematic:','TMC6460:').replace('TMC6460_R2_01','TMC6460')
 newpath=cad/names[f.name];newpath.write_text(s);f.unlink()
# Keep exact original JLC BOM/CPL and Gerber CONTENTS as registered input; stable names for CAD, original quote labels only in actual BOM.
# Gerber names can be stable but .gbrjob references must match; preserve actual archive byte evidence in freeze commit.
g=root/'manufacturing/pcb/gerbers'
ger_rename={}
for f in sorted(g.iterdir()):
 if f.is_file() and f.name.startswith('TMC6460_R2_01'):
  n=f.name.replace('TMC6460_R2_01','TMC6460');f.rename(g/n);ger_rename[f.name]=n
job=g/'TMC6460-job.gbrjob'
if job.exists():
 s=job.read_text()
 # keep project ID attribute as original evidence; only path names of Gerber files change
 for old,new in ger_rename.items():s=s.replace('"'+old+'"','"'+new+'"')
 job.write_text(s)
out={'pcb_original_sha256':hashlib.sha256((Path(sys.argv[2])/'design/kicad/TMC6460_R2_01.kicad_pcb').read_bytes()).hexdigest(),'original_library_files':len(oldf),'used_library_files':len(mapping),'unused_library_files_removed':len(oldf)-len(mapping),'used_symbols':len(symbol_ids),'total_original_symbols':len(parts),'unused_symbols_removed':len(parts)-len(symbol_ids),'footprint_mapping':mapping,'project_file_mapping':names,'gerber_filename_mapping':ger_rename,'original_quote_bom_preserved':True,'original_cpl_preserved':True}
(root/'verification/repository_normalization.json').write_text(json.dumps(out,indent=2))
print(json.dumps({k:v for k,v in out.items() if not isinstance(v,dict)}))
