from pathlib import Path
import pcbnew as k,json,hashlib
ROOT=Path('/workspace/scratch/36ac7ea94f55/tmc6460_r2_rp1_s2_t1/working');OUT=ROOT/'review/tmc_t1'
files=[ROOT/'cad/RP1_Assembly.pretty/U2_TMC6460_EVK_U301.kicad_mod',ROOT/'cad/R2.pretty/TMC6460_EVK_U301.kicad_mod'];results=[]
for p in files:
 before=hashlib.sha256(p.read_bytes()).hexdigest();f=k.FootprintLoad(str(p.parent),p.stem)
 assert f
 for pad in f.Pads():pad.SetLocalSolderMaskMargin(k.FromMM(.05))
 k.FootprintSave(str(p.parent),f)
 f2=k.FootprintLoad(str(p.parent),p.stem)
 results.append({'file':str(p),'before':before,'after':hashlib.sha256(p.read_bytes()).hexdigest(),'pads':len(list(f2.Pads())),'all_mask_margin_0p05':all(pad.GetLocalSolderMaskMargin()==k.FromMM(.05) for pad in f2.Pads())})
b=k.LoadBoard(str(ROOT/'cad/TMC6460_R2_01.kicad_pcb'));u=next(f for f in b.GetFootprints() if f.GetReference()=='U2')
lib=k.FootprintLoad(str(files[0].parent),files[0].stem);bp={p.GetNumber():p for p in u.Pads()};lp={p.GetNumber():p for p in lib.Pads()}
parity=[]
for n,p in bp.items():
 q=lp[n]
 parity.append({'pad':n,'board_mask_mm':k.ToMM(p.GetLocalSolderMaskMargin()),'library_mask_mm':k.ToMM(q.GetLocalSolderMaskMargin()),'size_equal':p.GetSize()==q.GetSize(),'layers_equal':list(p.GetLayerSet().Seq())==list(q.GetLayerSet().Seq())})
res={'libraries':results,'board_library_parity':parity,'source_pcb_sha256':hashlib.sha256((ROOT/'cad/TMC6460_R2_01.kicad_pcb').read_bytes()).hexdigest(),'changes':'All39 U2 pad solder-mask margins explicitly+0.05mm/side. Copper and paste unchanged.','mask_opening_perimeter_mm':[.85,.35],'mask_opening_ep_mm':[3.75,5.7],'nominal_mask_web_between_adjacent_0p5_pitch_terminals_mm':.15}
(OUT/'mask_library_sync.json').write_text(json.dumps(res,indent=2));print('updated',[(x['pads'],x['all_mask_margin_0p05']) for x in results]);print('parity',all(x['size_equal'] and x['layers_equal'] and x['board_mask_mm']==x['library_mask_mm']==.05 for x in parity))
