#!/usr/bin/python3
"""Cross-check the final native board, exports and independently built stencil."""
from pathlib import Path
from collections import Counter
import csv,hashlib,json,math,re
import pcbnew as k
from tmc_t1_export import read_board,compare,ROOT,OUT,physical_review,write_json,xy,sha

PREFIX='TMC6460_R2_01_RP1_S2_T1'
pcb=ROOT/'cad/TMC6460_R2_01.kicad_pcb'
board=k.LoadBoard(str(pcb));native=read_board(pcb)
before=json.loads((ROOT/'sources/baseline_rp1_s2_semantics.json').read_text())
preserved=compare(before,native);assert not preserved['errors'],preserved['errors']
physical=json.loads((OUT/'physical_review.json').read_text())
assert not physical['body_intersections'] and not physical['body_other_pad_intersections']
assert sha(ROOT/'cad/TMC6460_R2_01.kicad_pro')=='c3373186b097647379623da83637a6bf0eee67a2233b0b72d1b66b39cb116ec0'
parts=json.loads((ROOT/'review/components.json').read_text())
assert parts==json.loads((ROOT/'sources/baseline_rp1_s2_components.json').read_text())
fps={f.GetReference():f for f in board.GetFootprints()}
jlc={p['ref'] for p in parts if p['assembly']=='JLCPCB'}
assert len(jlc)==75
with (ROOT/'assembly'/(PREFIX+'_CPL.csv')).open(encoding='utf-8-sig',newline='') as f:cpl=list(csv.DictReader(f))
assert len(cpl)==75 and {r['Designator'] for r in cpl}==jlc
for row in cpl:
    f=fps[row['Designator']];x,y=xy(f.GetPosition())
    assert abs(float(row['Mid X'].removesuffix('mm'))-x)<0.000051
    assert abs(float(row['Mid Y'].removesuffix('mm'))-(32-y))<0.000051
    assert abs(float(row['Rotation'])-f.GetOrientationDegrees()%360)<0.000051
    assert row['Layer']=='Top'
with (ROOT/'assembly'/(PREFIX+'_BOM.csv')).open(encoding='utf-8-sig',newline='') as f:bom=list(csv.DictReader(f))
assert len(bom)==75 and {r['Designator'] for r in bom}==jlc

mask=native['footprints']['U2']['pads']
assert len(mask)==39 and all(abs(p['mask_expansion_mm']-.05)<1e-9 for p in mask)
assert all(not p['paste_front'] and not p['paste_back'] for p in mask)
physical_numbered=sum(bool(p.GetNumber()) for f in board.GetFootprints() for p in f.Pads())
assert physical_numbered==315

# KiCad outputs the soldermask as polygon regions. Verify all 39 final U2
# openings in the actual delivered Gerber, independently of native margins.
gbr=ROOT/'manufacturing'/(PREFIX+'_REVIEW_NOT_FOR_FAB')/(PREFIX+'_REVIEW_NOT_FOR_FAB-F_Mask.gts')
regions=[];current=None;cx=cy=0.0
for line in gbr.read_text().splitlines():
    if line.startswith('G36'):current=[]
    elif line.startswith('G37'):
        if current:regions.append([min(x for x,y in current),min(y for x,y in current),max(x for x,y in current),max(y for x,y in current)])
        current=None
    elif current is not None:
        m=re.search(r'(?:X(-?\d+))?(?:Y(-?\d+))?D0[12]\*',line)
        if m:
            if m.group(1) is not None:cx=int(m.group(1))/1e6
            if m.group(2) is not None:cy=int(m.group(2))/1e6
            current.append((cx,cy))
maskproof=[]
for p in fps['U2'].Pads():
    bb=p.GetBoundingBox();m=.05
    expected=[k.ToMM(bb.GetX())-m,32-k.ToMM(bb.GetBottom())-m,k.ToMM(bb.GetRight())+m,32-k.ToMM(bb.GetY())+m]
    matches=[r for r in regions if max(abs(x-y) for x,y in zip(r,expected))<0.000003]
    assert len(matches)==1,(p.GetNumber(),expected,matches)
    maskproof.append({'pad':p.GetNumber(),'gerber_bounds_mm':matches[0]})
write_json(OUT/'u2_final_gerber_mask_check.json',{'source_pcb_sha256':sha(pcb),'mask_gerber_sha256':sha(gbr),'verified_openings':len(maskproof),'openings':maskproof})

circuit=json.loads((ROOT/'review/tmc_t1_circuit/verification.json').read_text())
drc=json.loads((ROOT/'review/tmc_t1_circuit/native_parity_drc.json').read_text())
types=Counter(v['type'] for v in drc['violations'])
assert circuit['pass'] and circuit['reviewed_pcb_snapshot_sha256']==sha(pcb)
assert not (set(types)-{'courtyards_overlap','copper_sliver'}) and not drc['unconnected_items']
assert not drc.get('schematic_parity',[])
st=json.loads((ROOT/'stencil/validation.json').read_text())
geo=json.loads((ROOT/'stencil/TMC6460_R2_01_manual_stencil_geometry.json').read_text())
assert st['status']=='PASS' and st['source_sha256']==sha(pcb)==geo['source_pcb_sha256']
assert isinstance(st['pdf_visual_review'],dict) and st['pdf_visual_review']['status']=='PASS'
assert geo['pattern_count']==4 and geo['pattern_aperture_count']==47 and geo['paste_aperture_count']==188
assert abs(geo['ep_window_corner_radius_mm']-.05)<1e-9
assert geo['foil_size_mm']==[100,100] and geo['foil_thickness_mm']==.1
assert len(geo['local_contour_board_mm'])==14
assert geo['all_openings_inside_local_contour']
assert geo['minimum_fitted_body_clearance_mm']>=0 and geo['minimum_fitted_pad_clearance_mm']>=0
assert geo['minimum_assumed_fillet_clearance_mm']>0

paths=json.loads((ROOT/'review/tmc_t1/before_after_paths.json').read_text())
assert paths['before']['sha256']==before['source_sha256'] and paths['after']['sha256']==sha(pcb)
labels={('U2.31','C208.1'):'VCP / U2.31 → C208.1',('U2.32','C209.1'):'CPO / U2.32 → C209.1',
 ('U2.33','C209.2'):'CPI / U2.33 → C209.2',('U2.3','R201.1'):'IREF / U2.3 → R201.1',
 ('U2.5','C202.1'):'VDD1V8 / U2.5 → C202.1',('U2.4','C201.1'):'VCC_IO / U2.4 → C201.1'}
indexed={(x['start'],x['end']):x for x in paths['comparison']}
rows=[]
for key,label in labels.items():
    r=indexed[key];rows.append([label,f"{r['before_mm']:.2f} mm / via {r['before_vias']}",f"{r['after_mm']:.2f} mm / via {r['after_vias']}"])
for r in paths['ground_return_comparison']:
    rows.append([r['ref']+' GND（比較終点が異なる）',f"{r['before_ground_pad_to_first_EP_boundary_mm']:.2f} mm / EP境界まで",f"{r['after_ground_pad_to_local_plane_via_center_mm']:.2f} mm / 局所ビアまで"])
result={'revision':'R2-01 RP1 S2 T1','date_jst':'2026-11-30','passed_required_checks':True,
 'release_status':'engineering_review_not_manufacturing_approval','pcb_sha256':sha(pcb),
 'source_baseline_pcb_sha256':before['source_sha256'],'source_project_settings_byte_unchanged':True,
 'erc':circuit['erc_violation_count'],
 'parity':circuit['native_parity_violation_count'],'unconnected':len(drc['unconnected_items']),
 'courtyard':types['courtyards_overlap'],'sliver':types['copper_sliver'],'native_drc_types':dict(types),
 'component_count':84,'connected_nets':59,'physical_numbered_pads':physical_numbered,'unique_pin_nets_checked':308,
 'assembly_counts':dict(Counter(p['assembly'] for p in parts)),'bom_cpl_rows':75,'final_cpl_native_coordinates_verified':True,
 'u2_mask_openings_verified_in_native_and_gerber':39,'u2_mask_expansion_mm':.05,
 'preservation':preserved,'physical':physical,
 'stencil_independent_checks':len(st['checks']),'stencil_pattern_count':4,'stencil_paste_apertures':188,
 'stencil_ep_coverage_percent':geo['ep_coverage_percent'],'stencil_minimum_metal_border_mm':st['minimum_metal_border_mm'],
 'stencil_validation_source_hash_matches_final_pcb':True,'stencil_pdf_review':st['pdf_visual_review'],
 'routing_table_rows':rows,'routing_method':paths['method'],'ground_comparison_qualification':paths['ground_return_comparison'][0]['comparison_note'],
 'stencil_acceptance_text':'手用は100 × 100 × 0.10 mmの原板1枚に4組を配置し、3切欠き・14頂点の小片4枚へ完全に切り分けて納品する見積条件です。開口から切断輪郭までの最小金属縁は0.180 mmです。C202のパッドからの余裕は0.225 mm、パッド外へ0.10 mm広がると仮定したフィレットからは0.125 mmです。全体ではR205の仮定フィレット余裕0.050 mmが最小となります。これらは幾何値であり、配置・切断・位置合わせの公差を含みません。端面処理、平坦性、保持治具を含めて製造者の受入確認が必要です。',
 'firmware_implemented':False,'hardware_verified':False,'order_placed':False,
 'final_source_hashes':{str(p.relative_to(ROOT)):sha(p) for p in [pcb,ROOT/(PREFIX+'_schematic.pdf'),ROOT/(PREFIX+'_cost_and_parts.xlsx'),ROOT/'stencil/validation.json',ROOT/'review/tmc_t1/before_after_paths.json']}}
write_json(OUT/'integration_summary.json',result)
print(json.dumps({k:v for k,v in result.items() if k not in ['preservation','routing_table_rows','stencil_acceptance_text','physical','stencil_pdf_review','final_source_hashes']},ensure_ascii=False,indent=2))
