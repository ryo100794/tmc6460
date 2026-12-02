from pathlib import Path
import pcbnew as k,json,hashlib,collections
ROOT=Path('/workspace/scratch/36ac7ea94f55/tmc6460_r2_rp1_s2_t1/working');OUT=ROOT/'review/tmc_t1';FILE=ROOT/'cad/TMC6460_R2_01.kicad_pcb';base=ROOT.parent/'baseline/TMC6460_R2_01_RP1_S2'
b=k.LoadBoard(str(FILE));baseline=k.LoadBoard(str(OUT/'baseline.kicad_pcb'));fp={f.GetReference():f for f in b.GetFootprints()};bef={f.GetReference():f for f in baseline.GetFootprints()}
sha=hashlib.sha256(FILE.read_bytes()).hexdigest();drc=json.loads((OUT/'final_drc.json').read_text());counts=dict(collections.Counter(v['type'] for v in drc['violations']))
def xy(p):return [round(k.ToMM(p.x),6),round(k.ToMM(p.y),6)]
protect={r:{'position_unchanged':xy(fp[r].GetPosition())==xy(bef[r].GetPosition()),'rotation_unchanged':fp[r].GetOrientationDegrees()==bef[r].GetOrientationDegrees(),'pad_positions_unchanged':[(p.GetNumber(),xy(p.GetPosition())) for p in fp[r].Pads()]==[(p.GetNumber(),xy(p.GetPosition())) for p in bef[r].Pads()]} for r in ['U1','U2','J1','TP1','TP2','TP3','TP4']}
zones=[]
for z in b.Zones():
 for l in z.GetLayerSet().CuStack():
  if z.GetNetname()=='GND' and l in [k.In1_Cu,k.In4_Cu]:
   poly=z.GetFilledPolysList(l);zones.append({'layer':b.GetLayerName(l),'filled':z.IsFilled(),'solid_connection':z.GetPadConnection()==k.ZONE_CONNECTION_FULL,'outline_count':poly.OutlineCount(),'filled_area_mm2':poly.Area()/1e12,'new_local_ground_vias_in_fill':{str(q):bool(poly.Contains(k.VECTOR2I(k.FromMM(q[0]),k.FromMM(q[1])))) for q in [(7.6,17.35),(10.725,18.4),(8.4,16.325)]}})
coords={r:{'position_mm':xy(fp[r].GetPosition()),'rotation_deg':fp[r].GetOrientationDegrees(),'uuid':fp[r].m_Uuid.AsString()} for r in ['C201','C202','C203','C204','C205','C206','C208','C209','R201']}
changes=json.loads((OUT/'native_changes.json').read_text());summary={'revision':'R2-01 RP1 S2 T1','baseline_pcb_sha256':hashlib.sha256((OUT/'baseline.kicad_pcb').read_bytes()).hexdigest(),'final_pcb_sha256':sha,'native_drc_counts':counts,'unconnected_count':len(drc['unconnected_items']),'electrical_or_mask_violations':[v for v in drc['violations'] if v['type'] not in ['courtyards_overlap','copper_sliver']],'board_copper_layers':b.GetCopperLayerCount(),'outline_box_mm':[k.ToMM(b.GetBoardEdgesBoundingBox().GetX()),k.ToMM(b.GetBoardEdgesBoundingBox().GetY()),k.ToMM(b.GetBoardEdgesBoundingBox().GetWidth()),k.ToMM(b.GetBoardEdgesBoundingBox().GetHeight())],'protected_footprints':protect,'final_moved_positions':coords,'pad_network_changes':changes['changed_pad_networks'],'component_count':len(fp),'project_file_byte_identical_to_baseline':(ROOT/'cad/TMC6460_R2_01.kicad_pro').read_bytes()==(base/'cad/TMC6460_R2_01.kicad_pro').read_bytes(),'project_sha256':hashlib.sha256((ROOT/'cad/TMC6460_R2_01.kicad_pro').read_bytes()).hexdigest(),'ground_planes':zones,'added_pad_vias_requiring_fill_planarization_copper_cap':[{'ref':'C201.2','xy_mm':[7.6,17.35]},{'ref':'C202.2','xy_mm':[10.725,18.4]},{'ref':'R201.2','xy_mm':[8.4,16.325],'note':'Drill overlaps pad corner; copper and short lead connect locally.'},{'ref':'C208.1','xy_mm':[7,7.9]}],'new_pad_via_diameter_drill_mm':[.4,.2],'routing_notes':['C201 supply centerline is0.081mm longer; ground return is localized from approximately4.939mm before EP entry to0.442mm before the local plane via.','C202 supply is shortened and has a local plane via.','C208 VCP uses two near-terminal vias and In3.Cu. Its voltage-supply return is now same-side with no vias in the measured path.','C209 CPO/CPI and R201 IREF are via-free F.Cu routes.','One0.4mm In3.Cu VM segment was replaced by a same-width dogleg to clear the VCP via. Motor-output copper widths/via geometry were not changed.','The prior long C201/C202 ground stubs were removed where they conflicted with C202. Existing C105 ground remains tied to EP; C111 ground reaches the nearby GND plane through C202 ground copper and its local via.','The pre-existing+3V3 via at(8.825,17.3) was reduced from0.50 to0.40mm copper diameter;0.20mm drill and all incident connectivity are retained, satisfying0.10mm annular width.','R202 pull-up supply was locally rerouted; no RP2354A pin function or component value was changed.'],'source_requirements':{'url':'https://www.analog.com/media/en/technical-documentation/data-sheets/tmc6460.pdf','revision':'Rev.0,03/26','pages':[22,24],'interpretation':'Implement specified bypass values with shorter complete local loops; match EVK mask clearance. No numeric ADI maximum routing length or via prohibition was assumed.'},'limitations':['116 native courtyard overlaps and one pre-existing B.Cu sliver remain. This is not a blanketDRC0 claim.','No hardware temperature/current/EMC qualification;3Arms continuous capability is not certified.','Via-in-pad manufacturing/process must be part of the supplier quote.','The project file was temporarily overwritten by pcbnew SaveBoard when an isolated snapshot lacked its companion project; the exact original project bytes were restored and verified, with no rule relaxation in the final board.']}
(OUT/'implementation_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
f=OUT/'mask_library_sync.json';m=json.loads(f.read_text());m['source_pcb_sha256']=sha;f.write_text(json.dumps(m,indent=2))
readme='''TMC6460 R2-01 RP1 S2 T1：PCB修正結果

最終主PCB：cad/TMC6460_R2_01.kicad_pcb
SHA-256：'''+sha+'''

確定結果はimplementation_summary.json、before_after_paths.json、native_changes.json、mask_library_sync.json、final_drc.jsonを参照してください。completed_routing.png/svgは実CADから作成した拡大図です。drc_pass*.json、via_candidates*.json等は試行段階の記録であり、最終設計の結果ではありません。

U2の39パッドへ片側0.05mmのF.Mask拡大量を明示し、使用中のRP1_AssemblyライブラリとR2ライブラリを同期しました。銅箔寸法、ピン番号、F.Paste除外は変えていません。C201/C202はGND帰路を近傍GND viaへ短縮し、C202供給は3.745mmから1.359mmへ短縮しました。C201の供給だけは2.243mmから2.324mmとなりますが、GND帰路はEP入口まで約4.939mmだったものを近傍viaまで0.442mmへ短縮しました。

VCP配線は10.196mmから3.094mmへ短縮しました。配置と既実装部品の制約を考慮し、via2本と短いIn3.Cu配線を使用します。CPOは2.977mmから2.729mm、CPIは3.930mmから3.859mmで、両方ともF.Cuのみです。IREFは9.970mmから1.318mmへ短縮し、viaをなくしました。C208のVM側経路は8.671mmから6.920mmとなり、測定経路内のviaをなくしました。

最終nativeDRCには未接続0、電気・マスク違反0がありますが、courtyard重なり116件と既存sliver1件が残ります。DRC0とは表現しません。rootの独立照合では部品本体同士および同面の他部品パッドへの重なりが0件です。ただし保守的な外形モデルは実装工程の公差保証ではありません。

C201、C202、R201、C208に追加したパッド内・パッド端viaは0.40mm径/0.20mmドリルです。手実装ICの既存EP viaとともに、充填、平坦化、銅蓋を見積条件へ含めてください。最終基板の熱、回生電圧、EMC、連続電流は実機未評価です。

再生成スクリプトapply_t1.pyは元snapshotから再構成する作業用スクリプトです。実行すると別途適用した手マスクguideの変更前へ戻るため、完成後の主PCBに無条件で再実行しないでください。再生成する場合は最後にstencil/regenerate/apply_stencil_outline.pyを適用し、nativeDRC、同面の本体/パッド、ステンシル輪郭を再照合してください。
'''
(OUT/'README.txt').write_text(readme)
print('final',sha,'counts',counts,'unconnected',len(drc['unconnected_items']),'project unchanged',summary['project_file_byte_identical_to_baseline']);print('planes',zones)
