#!/usr/bin/env python3
"""A255 Basic component cost comparison. No route changes or manufacturing release."""
from pathlib import Path
import argparse,hashlib,zipfile,io,csv,json,re,sys,collections
SHA="072e4619427b78d6f2079c35ae13d4fb5cb55efd5d93d105602b51da82e5f585"
PCB="CAD/TMC6460_R2_01.kicad_pcb";PWR="CAD/TMC6460_R2_01_Power.kicad_sch";CLK="CAD/TMC6460_R2_01_Clock_Debug.kicad_sch"
BOM="quote/A255_BOM_QUOTE.csv";CPL="quote/A255_CPL_QUOTE.csv";GER="quote/A255_FACTORY_GERBER_QUOTE.zip";STENCIL="quote/A255_MANUAL_STENCIL_QUOTE.zip"
CHECK={PCB:"b414a6a27dd32285c1d5d6cc1b356c3641ee46dbb5b5593d02cfd5840f707fe1",PWR:"3c38c5b79fccf11d3af7e38d88b393eebbefedc87c8d837d8120d07843d52cdc",CLK:"b9ece761a48819158e5d853caf2f081c5eb8ff814c8ca5e14d2b95651bfe19b3",BOM:"81a4c5c4ab29be6d74a19380a2bdba817233753811739992c14d987f5d586c1b",CPL:"2b5cdf38a5a0cface8efa6f7bd83035497e11ce074d1c88db788bae4d54bd25f",GER:"35b89d8e3b49ecaf5448b468ca1f20428c532fb8208f3f3bee340fe8cfe77e9a",STENCIL:"49f4b70f816d77a3e92db9797476c469f2f461a370a84328a4b6038d3605748a"}
CHANGE={
 "R121":{"sheet":CLK,"old":{"MPN":"RK73H1ETTP1001F","JLCPCB":"C131360"},"new":{"MPN":"0402WGF1001TCE","JLCPCB":"C11702"}},
 "C308":{"sheet":PWR,"old":{"MPN":"CL05B104KB5NNNC","JLCPCB":"C960916"},"new":{"MPN":"CL05B104KB54PNC","JLCPCB":"C307331"}},
 "C303":{"sheet":PWR,"old":{"MPN":"CL21A226MOQNNNE","JLCPCB":"C98190","Value":"22uF/16V/X5R","Notes":"22uF/16V buckoutputon3V3. BothC302/C303 fitted."},"new":{"MPN":"CL21A226MAQNNNE","JLCPCB":"C45783","Value":"22uF/25V/X5R","Notes":"22uF/25V buckoutputon3V3. BothC302/C303 fitted. BASIC comparison only: NRND and final ESR/land review pending."}}}
def sha(x):return hashlib.sha256(x).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def expr_end(s,start):
 level=0;quoted=False;esc=False
 for i in range(start,len(s)):
  c=s[i]
  if quoted:
   if esc:esc=False
   elif c=='\\':esc=True
   elif c=='"':quoted=False
  elif c=='"':quoted=True
  elif c=='(':level+=1
  elif c==')':
   level-=1
   if level==0:return i+1
 raise ValueError("unbalanced expression")
def patch(s,ref,kind,old,new):
 marker='(property "Reference" "'+ref+'"'
 require(s.count(marker)==1,'missing/duplicate reference '+ref)
 p=s.index(marker)
 # Only the top-level footprint/symbol block with the exact Reference field.
 start=s.rfind('('+kind+' ',0,p);require(start>=0,'missing block '+ref)
 end=expr_end(s,start);require(start<p<end,'reference not in block '+ref)
 block=s[start:end]
 for k,v in old.items():
  a='(property "'+k+'" "'+v+'"';b='(property "'+k+'" "'+new[k]+'"'
  require(block.count(a)==1,'unexpected property '+ref+'/'+k)
  block=block.replace(a,b,1)
 return s[:start]+block+s[end:]
def csv_read(b):
 f=io.StringIO(b.decode('utf-8-sig'),newline='');r=csv.DictReader(f);return r.fieldnames,list(r)
def refs(rows):
 d={}
 for r in rows:
  for ref in r['Designator'].split(','):
   require(ref not in d,'duplicate BOM ref '+ref)
   d[ref]=(r['LCSC Part #'],r['Manufacturer Part #'],r['Comment'])
 return d
def patch_bom(b,changed):
 fields,rows=csv_read(b);old=refs(rows)
 require(len(rows)==41 and len(old)==69,'wrong BOM source')
 rd={x['LCSC Part #']:x for x in rows}
 require(rd['C131360']['Designator']=='R121','R121 source mismatch')
 require(rd['C11702']['Manufacturer Part #']=='0402WGF1001TCE' and rd['C11702']['Comment']=='1k/1%','existing SKU mismatch')
 rd['C11702']['Designator']='R103,R105,R121,R122';rows.remove(rd['C131360'])
 for ref in changed:
  if ref=='R121':continue
  ch=CHANGE[ref];r=rd[ch['old']['JLCPCB']]
  require(r['Designator']==ref and r['Manufacturer Part #']==ch['old']['MPN'],'BOM mismatch '+ref)
  r['LCSC Part #']=ch['new']['JLCPCB'];r['Manufacturer Part #']=ch['new']['MPN']
  if 'Value' in ch['new']:r['Comment']=ch['new']['Value']
 new=refs(rows);require(set(old)==set(new) and len(rows)==40,'changed BOM count or refs')
 require({r for r in old if old[r]!=new[r]}==set(changed),'unexpected BOM change')
 require(not set(old)&{'U2','J1','J2','J3','J4','J5','J6','L101'},'handfit inclusion')
 o=io.StringIO(newline='');w=csv.DictWriter(o,fieldnames=fields,lineterminator='\r\n');w.writeheader();w.writerows(rows)
 return o.getvalue().encode('utf-8'),old,new
def build(data,with_c303=False):
 require(sha(data)==SHA,'wrong A255 bundle')
 z=zipfile.ZipFile(io.BytesIO(data))
 for n,h in CHECK.items():
  require(sha(z.read(n))==h,'source mismatch '+n)
 changed=['R121','C308']+(['C303'] if with_c303 else [])
 source={n:z.read(n) for n in (PCB,PWR,CLK,BOM,CPL,GER,STENCIL)};out=dict(source)
 for ref in changed:
  ch=CHANGE[ref]
  for n,kind in [(PCB,'footprint'),(ch['sheet'],'symbol')]:
   old=out[n].decode('utf-8')
   new=patch(old,ref,kind,ch['old'],ch['new'])
   require(patch(new,ref,kind,ch['new'],ch['old'])==old,'nonreversible patch '+ref+'/'+n)
   out[n]=new.encode('utf-8')
 out[BOM],bom0,bom1=patch_bom(source[BOM],changed)
 # Byte-identical geometry including all pads, vias, trace/zone copper, dimensions and visible silk.
 for n,kind in [(PCB,'footprint'),(PWR,'symbol'),(CLK,'symbol')]:
  back=out[n].decode()
  for ref in reversed(changed):
   ch=CHANGE[ref]
   if n==PCB or n==ch['sheet']:back=patch(back,ref,kind,ch['new'],ch['old'])
  require(back.encode()==source[n],'extra change outside exact metadata '+n)
 for n in [CPL,GER,STENCIL]:require(source[n]==out[n],'unchanged production geometry artifact '+n)
 old_rows={r[0] for r in bom0.values()};new_rows={r[0] for r in bom1.values()}
 info={'comparison_only':True,'manufacturing_authorized':False,'a255_bundle_sha256':SHA,'ref_changes':{r:[bom0[r],bom1[r]] for r in changed},'bom_skus':[len(old_rows),len(new_rows)],'placements':len(bom1),'extended_before':27,'extended_after':27-len(changed),'basic_before':14,'basic_after':14+len(changed)-1,'nominal_savings_max_usd':3*len(changed),'geometry_proof':'exact reverse metadata patch yields pristine source PCB and both sheets; all PCB copper/mask/paste/silk/holes/footprint positions unchanged; independent native checks pending','unchanged_files':[CPL,GER,STENCIL],'native_drc':'not_run_by_this_script','native_erc':'not_run_by_this_script','individual_factory_dfm':'not_run','C303_status':'conditional NRND/ESR/land comparison only' if with_c303 else 'unchanged','files':{n:{'before':sha(source[n]),'after':sha(out[n])} for n in out}}
 return z,out,info
def safe_dest(root,n):
 p=Path(n);require(not p.is_absolute() and '..' not in p.parts,'unsafe zip path')
 return root/p
def main():
 ap=argparse.ArgumentParser();ap.add_argument('bundle');ap.add_argument('outdir');ap.add_argument('--with-c303',action='store_true');args=ap.parse_args()
 root=Path(args.outdir);require(not root.exists(),'output must be NEW directory; never overwrite original')
 z,out,info=build(Path(args.bundle).read_bytes(),args.with_c303);root.mkdir(parents=True)
 for n in z.namelist():
  if not n.startswith('CAD/') or n.endswith('/'):continue
  p=safe_dest(root,n);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(out.get(n,z.read(n)))
 # Explicitly not an upload bundle. Quote file names differentiated from fixed A255.
 q=root/'comparison_quote_files_NOT_FOR_UPLOAD';q.mkdir()
 for n in (BOM,CPL,GER,STENCIL):
  p=q/Path(n).name.replace('A255_',('BASIC02_CONDITIONAL_' if args.with_c303 else 'BASIC01_COMPARISON_'))
  p.write_bytes(out[n])
 (q/'comparison_manifest.sha256').write_text(''.join(f'{sha(p.read_bytes())}  {p.name}\n' for p in sorted(q.iterdir())))
 (root/'comparison_result.json').write_text(json.dumps(info,indent=2,ensure_ascii=False))
 print(json.dumps(info,indent=2,ensure_ascii=False))
if __name__=='__main__':
 try:main()
 except (ValueError,KeyError,OSError,zipfile.BadZipFile) as e:print('HOLD:',e,file=sys.stderr);sys.exit(2)
