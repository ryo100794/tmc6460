import fs from 'node:fs/promises';
import crypto from 'node:crypto';
import {FileBlob,SpreadsheetFile} from '@oai/artifact-tool';

const root='/workspace/scratch/36ac7ea94f55/tmc6460_r2_rp1_s2_t1';
const source=`${root}/source/drive_0410_updates/TMC6460_R2_01_RP1_S2_cost_and_parts.xlsx`;
const previous=`${root}/source/drive_0345_updates/TMC6460_R2_01_RP1_S2_cost_and_parts.xlsx`;
const output=`${root}/working/TMC6460_R2_01_RP1_S2_T1_cost_and_parts.xlsx`;
const review=`${root}/working/review/tmc_t1_quote`;
await fs.mkdir(review,{recursive:true});
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(source));
const old=await SpreadsheetFile.importXlsx(await FileBlob.load(previous));
const est=wb.worksheets.getItem('見積');
const bom=wb.worksheets.getItem('部品表');
const snapshot={source,source_sha256:crypto.createHash('sha256').update(await fs.readFile(source)).digest('hex'),previous,worksheets:(await wb.inspect({kind:'sheet',include:'id,name',maxChars:3000})).ndjson,sheets:{},latest_vs_previous:[]};
for(const [name,range]of [['見積','A1:H80'],['部品表','A1:K100']]){
 const sh=wb.worksheets.getItem(name),before=old.worksheets.getItem(name);
 const values=sh.getRange(range).values,formulas=sh.getRange(range).formulas;
 const oldValues=before.getRange(range).values,oldFormulas=before.getRange(range).formulas;
 snapshot.sheets[name]={range,values,formulas};
 for(let r=0;r<values.length;r++)for(let c=0;c<values[r].length;c++)if(JSON.stringify([values[r][c],formulas[r][c]])!==JSON.stringify([oldValues[r][c],oldFormulas[r][c]]))snapshot.latest_vs_previous.push({sheet:name,cell:`${String.fromCharCode(65+c)}${r+1}`,before:oldValues[r][c],after:values[r][c],formula_before:oldFormulas[r][c],formula_after:formulas[r][c]});
}
await fs.writeFile(`${review}/source_snapshot.json`,JSON.stringify(snapshot,null,2)+'\n');
if(process.argv.includes('--inspect')){
 for(const [range,name]of [['A1:H29','before_summary'],['A31:H60','before_conditions']]){
  const img=await wb.render({sheetName:'見積',range,scale:1.1,format:'png'});
  await fs.writeFile(`${review}/${name}.png`,new Uint8Array(await img.arrayBuffer()));
 }
 console.log(JSON.stringify({source_sha256:snapshot.source_sha256,sheets:snapshot.worksheets,latest_vs_previous:snapshot.latest_vs_previous},null,2));
 process.exit(0);
}

const updates={
 '見積':{
  B2:'TMC6460 R2-01 RP1 S2 T1 の費用見積',
  B3:'T1 条件で再見積待ち。既存の参考単価は USD です。',
  H5:'T1 の正式見積は未取得。切断・端面処理・保護梱包、送料・税・部品ロスも再確認。',
  H6:'6 層基板 5 枚と原板 1 枚。切欠き付き 4 片への完全分離・仕上げ・保護梱包を含め再見積。',
  B7:'T1 は BOM の値・MPN を変更せず、配置・CPL・U2 マスク・手用ステンシルを修正。正式見積は未取得。',
  H19:'T1 のビア・積層・USB 90 Ω ±10% 条件で再見積。旧公開計算の 48.70 USD は参考値。',
  H20:'100 × 100 × 0.10 mm、枠なしステンレス 1 枚。\n同一パターン 4 組。T1 の原板価格は再見積。',
  B28:'ステンシル 4 片の分離・仕上げ',
  H28:'3 切欠き・14 頂点の輪郭で 4 片を完全分離。切断・端面処理・保護梱包を含め再見積。',
  H29:'価格・在庫・基板と実装の工程受入・ステンシル加工費が未確認のため、T1 の総額は未算定。',
  H35:'実装済み基板に合わせた T1 切欠き輪郭を指定。公称余白は 67〜68 行。公差・位置合わせ・保持治具は未確認。',
  B39:'T1 の見積条件と旧参考値の出典',
  H40:'22×32 mm、6 層、1.6 mm、ENIG。JLC06161H-3313、USB 差動 90 Ω ±10%。',
  H41:'全 via-in-pad は樹脂充填＋銅蓋。旧公開計算の加算 $0、基本 $32 + ENIG $16.70 は参考値。T1 は再見積。',
  H44:'既存の単価・在庫は 2026-11-29 UTC の参考値。未確認値は空欄のまま。T1 の BOM 変更なし。',
  H45:'T1 の Gerber・BOM・CPL と手用ステンシルによる工程受入・価格・在庫を再確認。',
  H47:'銅外径/穴径：最小 0.40/0.20 mm、他 0.50/0.20・0.60/0.30 mm。追加費と工程受入は再見積。',
  H48:'Via copper OD/drill (mm): minimum 0.40/0.20; also 0.50/0.20 and 0.60/0.30. All via-in-pad must be epoxy filled and copper capped. Requote the actual Gerber geometry.',
  B49:'小径ビアの工程・料金確認先',
  B51:'T1 ステンシルの加工・納品条件',
  H54:'実装済み部品を避けた T1 輪郭で、原板 1 枚から 4 片を完全分離。端面処理・保護梱包をして全 4 片を納品。',
  H56:'T1 の 3 切欠き・14 頂点を別図面・別レイヤーで指定。188 開口を保持し、詳細寸法は最終カット図に従う。',
  H57:'切断公差、切りしろ補正、端面のバリ処理、平坦性、保護梱包を含め、対応条件と費用を確認。',
  H58:'最終確定する T1 の切欠き輪郭で加工可否を確認。寸法変更が必要な場合は変更案と追加費を確認。',
  H59:'原板代と分離・仕上げ・保護梱包費を分けて提示。28 行の未回答を 0 USD とせず、回答後に入力。',
  B61:'カット料金の旧参考値',
  H61:'前版で確認した公開区分：5 × 5 cm は 1 USD/片、10 × 10 cm は 2 USD/片、より大きい片は 3 USD/片。',
  H62:'T1 の切欠き輪郭に 1 USD/片が適用されるかは未確認。参考計算だけに使用。',
  H63:'4 片に最低区分が適用されると仮定した参考額。形状加算などは未確定。28 行と主合計へは加算しない。',
  H64:'前版の公開料金では 188 開口は穴数加算の対象外。T1 の切断・形状・工程の料金は再確認。',
  H66:'T1：U2 マスク +0.05 mm、EP 窓 0.95×1.55 mm・R0.05、開口率 64.7484%。BOM 変更なし。',
  H67:'開口から T1 切断輪郭までの最小金属縁は 0.180 mm。公差・加工・手合わせ余裕を含まない幾何値。',
  H68:'全対象部品と T1 輪郭の最小距離：本体包絡線 0.095 mm、パッド 0.150 mm、仮定フィレット 0.050 mm（R205）。\nC202 のパッドは 0.225 mm、仮定フィレットは 0.125 mm。',
  H69:'仮定フィレットはパッドを各辺 0.10 mm 拡大。距離は輪郭全体への最短距離で、公差・加工・手合わせ余裕を含まない。\n本体包絡線には保守的な代用外形を含む。保持治具と実装基板への適合は未確認。',
 },
 '部品表':{
  A2:'TMC6460 R2-01 RP1 S2 T1 の実装部品',
  A3:'75 点。T1 は RP1 S2 から値・MPN の変更なし。TMC6460 と端子台は手実装。',
  A5:'T1 の価格・在庫・工程受入は再見積待ち。配置・CPL・U2 マスク・手用ステンシルを修正。',
 }
};
for(const [sheet,cells]of Object.entries(updates))for(const [address,value]of Object.entries(cells))wb.worksheets.getItem(sheet).getRange(address).values=[[value]];
const formatChanges=[];
for(const row of [68,69]){
 est.getRange(`B${row}:H${row}`).format.rowHeight=54;
 formatChanges.push({sheet:'見積',range:`B${row}:H${row}`,change:'Row height 54 pt to fit the current T1 geometry and tolerance explanation.'});
}
wb.recalculate();
const get=a=>est.getRange(a).values[0][0];
const assert=(v,message)=>{if(!v)throw new Error(message);};
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const checks={status:'T1 CONDITIONS UPDATED; PRICES, UNKNOWNS AND FORMULAS PRESERVED',source,source_sha256:snapshot.source_sha256,output,format_changes:formatChanges,source_latest_vs_zip_cell_differences:snapshot.latest_vs_previous.length,quantity_assumptions:{fabricated:get('C10'),assembled:get('C11'),placements_per_board:get('C12'),part_types:get('C13'),extended_types:get('C14'),joints:get('C15')},price_status:'Reference prices and unconfirmed blanks preserved; no new stock lookup, quote, order or upload.',input_change_checks:[]};
assert(get('C10')===5&&get('C11')===2&&get('C12')===75,'Required quantity assumptions');
assert(get('F29')==='未算定'&&get('F6')==='未算定'&&get('E16')==='未算定','Unknown costs must block totals');
for(const qty of [3,2,1,0,null,6,2.5]){
 est.getRange('C11').values=[[qty]];wb.recalculate();
 const r={assembled:qty,component_quantity:get('C24'),xray_quantity:get('C27'),xray_subtotal:get('F27'),total:get('F29')};
 checks.input_change_checks.push(r);
 assert(r.total==='未算定','Unpriced T1 total must remain unavailable');
 if(qty===2||qty===3){assert(r.component_quantity===qty&&r.xray_quantity===qty,'Quantity dependencies');assert(Math.abs(r.xray_subtotal-qty*1.64)<1e-8,'X-ray quantity calculation');}
 else assert(r.component_quantity==='未算定','Invalid quantity must be rejected');
}
est.getRange('C11').values=[[2]];wb.recalculate();
checks.cell_differences=[];
for(const [name,oldSnapshot]of Object.entries(snapshot.sheets)){
 const sh=wb.worksheets.getItem(name),values=sh.getRange(oldSnapshot.range).values,formulas=sh.getRange(oldSnapshot.range).formulas;
 assert(same(formulas,oldSnapshot.formulas),`${name}: formulas changed`);
 for(let r=0;r<values.length;r++)for(let c=0;c<values[r].length;c++)if(!same(values[r][c],oldSnapshot.values[r][c])){
  const address=`${String.fromCharCode(65+c)}${r+1}`;
  assert(Object.hasOwn(updates[name],address),`Unexpected edit ${name}!${address}`);
  checks.cell_differences.push({sheet:name,cell:address,before:oldSnapshot.values[r][c],after:values[r][c]});
 }
}
checks.all_formulas_unchanged=true;
checks.all_numeric_inputs_and_price_blanks_unchanged=true;
checks.bom_data_rows_unchanged=same(bom.getRange('A7:K83').values,snapshot.sheets['部品表'].values.slice(6,83));
assert(checks.bom_data_rows_unchanged,'BOM values/MPN/price/stock changed');
checks.retained_stencil_cut_formulas={F6:est.getRange('F6').formulas[0][0],F28:est.getRange('F28').formulas[0][0],F29:est.getRange('F29').formulas[0][0],F63:est.getRange('F63').formulas[0][0]};
checks.formula_error_scan=(await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:100},maxChars:3000})).ndjson;
checks.removed_obsolete_text_scan=(await wb.inspect({kind:'match',searchTerm:'all via diameters >= 0.50|全ビア外径は 0.50|小径ビアの追加費なし|8\\.40 × 6\\.40|64\\.843|0\\.385',options:{useRegex:true,maxResults:100},maxChars:3000})).ndjson;
for(const [sheet,range,name]of [['見積','A1:H29','after_summary'],['見積','A31:H49','after_pcb_conditions'],['見積','A51:H69','after_stencil_conditions'],['部品表','A1:K8','after_parts_header']]){
 const img=await wb.render({sheetName:sheet,range,scale:1.1,format:'png'});
 await fs.writeFile(`${review}/${name}.png`,new Uint8Array(await img.arrayBuffer()));
}
const exported=await SpreadsheetFile.exportXlsx(wb);await exported.save(output);
checks.output_sha256=crypto.createHash('sha256').update(await fs.readFile(output)).digest('hex');
checks.source_unchanged=crypto.createHash('sha256').update(await fs.readFile(source)).digest('hex')===snapshot.source_sha256;
assert(checks.source_unchanged,'Source workbook changed');
await fs.writeFile(`${review}/cell_diff_and_qa.json`,JSON.stringify(checks,null,2)+'\n');
console.log(JSON.stringify({output,output_sha256:checks.output_sha256,source_sha256:checks.source_sha256,changed_cells:checks.cell_differences.length,quantity_assumptions:checks.quantity_assumptions,input_change_checks:checks.input_change_checks,all_formulas_unchanged:checks.all_formulas_unchanged,bom_data_rows_unchanged:checks.bom_data_rows_unchanged,formula_error_scan:checks.formula_error_scan,removed_obsolete_text_scan:checks.removed_obsolete_text_scan},null,2));
