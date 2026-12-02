#!/usr/bin/python3
"""Build the Japanese T1 design-change report from verified results."""
from pathlib import Path
import json, hashlib
from xml.sax.saxutils import escape
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer, PageBreak, Image, KeepTogether
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from PIL import Image as PILImage

ROOT=Path(__file__).resolve().parents[1]
PREFIX='TMC6460_R2_01_RP1_S2_T1'
D=json.loads((ROOT/'review/tmc_t1_root/integration_summary.json').read_text())
assert D['passed_required_checks']
pdfmetrics.registerFont(UnicodeCIDFont('HeiseiKakuGo-W5'))
FONT='HeiseiKakuGo-W5';NAVY=colors.HexColor('#16384e');MUTED=colors.HexColor('#536878')
styles={
 'title':ParagraphStyle('title',fontName=FONT,fontSize=19,leading=27,textColor=NAVY,spaceAfter=9,wordWrap='CJK'),
 'h':ParagraphStyle('h',fontName=FONT,fontSize=12,leading=18,textColor=NAVY,spaceBefore=9,spaceAfter=5,wordWrap='CJK'),
 'p':ParagraphStyle('p',fontName=FONT,fontSize=9.3,leading=15,spaceAfter=8,wordWrap='CJK'),
 'small':ParagraphStyle('small',fontName=FONT,fontSize=7.5,leading=11.5,textColor=MUTED,spaceAfter=5,wordWrap='CJK'),
 'cell':ParagraphStyle('cell',fontName=FONT,fontSize=8.5,leading=13,wordWrap='CJK'),
 'head':ParagraphStyle('head',fontName=FONT,fontSize=8.5,leading=12,textColor=colors.white,wordWrap='CJK'),
}
def p(s,style='p'):return Paragraph(escape(str(s)).replace('\n','<br/>'),styles[style])
def table(rows,widths):
 data=[[p(v,'head' if i==0 else 'cell') for v in row] for i,row in enumerate(rows)]
 t=Table(data,colWidths=widths,hAlign='LEFT',repeatRows=1)
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY),('VALIGN',(0,0),(-1,-1),'TOP'),
  ('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),
  ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#f0f5f8'),colors.white]),('LINEBELOW',(0,0),(-1,-1),.3,colors.HexColor('#d3dee5'))]))
 return t
def img(path,width):
 w,h=PILImage.open(path).size
 return Image(str(path),width=width,height=width*h/w)
def footer(c,doc):
 c.saveState();c.setFillColor(MUTED);c.setFont(FONT,7)
 c.drawString(38,24,'TMC6460 / R2-01 RP1 S2 T1 / 2026-11-30 / 設計レビュー版')
 c.drawRightString(A4[0]-38,24,str(doc.page));c.restoreState()

story=[]
story += [p('TMC6460の監査結果を\n基板・回路図・ステンシルへ反映','title'),
 p('R2-01 RP1 S2 T1  |  2026年11月30日','small'),
 p('R2を基準に、TMC6460周辺のレジスト開口、配置・配線、手実装用ステンシルを修正しました。RP2354AのRP1修正とS2の白鳥シルクを引き継ぎ、22 × 32 mm、側面USB-C、裏面SWDランド4個を維持しています。'),
 table([
 ['変更箇所','T1で反映した内容'],
 ['U2のレジスト開口','全39パッドを各辺 +0.05 mmへ変更。周辺端子は0.85 × 0.35 mm、露出パッドは3.75 × 5.70 mmの開口です。銅箔寸法と端子割り当ては維持しました。'],
 ['チャージポンプ','C208/C209を移設し、VCP・CPO・CPIの経路を短縮しました。変更前後の実配線長とビア数は3ページに示します。'],
 ['ロジック電源と基準抵抗','C201/C202の配置とGND帰路を修正し、局所GNDビアを追加しました。R201をIREF端子側へ移し、隣接するC203〜C206も本体・パッドの干渉を避けて調整しました。'],
 ['手実装用ステンシル','露出パッドの9分割窓を0.95 × 1.55 mm、角R0.05 mmに変更しました。厚さ0.10 mm、開口率64.7484%、47穴 × 4組で188穴です。'],
 ['回路図と初期化要求','部品同士の配線を示す8ページの回路図を維持し、TMC電源ページとHost/Feedbackページへ起動・設定条件を追記しました。'],
 ['実装・見積条件','移設後の75点の座標を再出力しました。別途更新された回転角レビューと、1枚の原板から4片を分離納品する見積条件も引き継ぎました。'],
 ],[105,414]),Spacer(1,8),
 p('設定要求を回路図へ固定','h'),
 p('外付け60.4 kΩ抵抗を使うため、USE_INTERNAL_R_REFを0に設定し、その後にADC自動設定を再実行します。FAULTNはopen-drainの状態出力とし、ゼロの初期マスクから、選択した異常ビットを有効にする要求を追加しました。[1]'),
 p('DRV_ENは電源・SYS_READY・モータ設定の確認が終わるまでLowとします。GNDへ接続したREF_Rの出力化を禁止し、内部クロックを使用します。回転中のSLEEPN操作を禁止し、センサは同じ3.3 V電源で動くpush-pull出力を基本条件としました。[1]'),
 p('実ファームウェアのソースは未提供です。今回は回路図と要求文書への反映であり、コードの実装・ビルド・実機確認は行っていません。','small'),PageBreak()]

story += [p('外形と操作部の位置を維持','title'),
 p('KiCadの実マスクとシルクから生成した表裏図です。裏面は基板を裏返した向きで示しています。','p'),
 img(ROOT/(PREFIX+'_preview.png'),519),Spacer(1,9),
 table([
 ['保持した条件','照合結果'],
 ['外形・積層','22 × 32 mm、6層、基板左下を製造原点とする設定を維持しました。'],
 ['USB・MCU・SWD','J1、U1、TP1〜TP4の位置・向き・パッドを維持しました。USB差動線、MCUの電源スイッチノード、水晶、SWDの保護対象配線も一致しています。'],
 ['シルク','白鳥のポリゴンを保持しました。局所移設に伴う参照番号の変更は差分に記録しています。'],
 ['実装区分','表面の75部品をJLCPCB実装、U2/J2/J3を手実装、R403を未実装とする区分を維持しました。工場用ペーストから手実装部品と基板接点を除外しています。'],
 ],[105,414]),PageBreak()]

story += [p('実配線の経路を短縮','title'),
 img(ROOT/(PREFIX+'_routing.png'),519),Spacer(1,7),
 table([['経路','RP1 S2','T1']] + D['routing_table_rows'],[225,147,147]),Spacer(1,5),
 p('線長は基板上の配線中心線に沿った値です。パッド内部の接続距離を含む測定では、その条件を検証JSONに記録しています。ビアの垂直長とGND面内の電流拡散は加算していません。短縮値はメーカーが定めた線長の合否値ではありません。','small'),
 p('C201/C202はGNDへ戻る経路も局所化しました。基板の全6層に対して追加ビアと既存配線の干渉を確認し、電気的な短絡・クリアランス違反を解消しています。'),PageBreak()]

story += [p('確認結果と製造前の条件','title'),
 table([
 ['確認項目','結果'],
 ['接続と回路図',f"84部品、59接続ネット、315箇所の実パッド。308個の一意な番号付きパッド接続とTMCの全39端子を照合しました。ERC {D['erc']}件、回路図とのparity {D['parity']}件、未接続 {D['unconnected']}件です。"],
 ['電気的な基板検査','短絡、銅箔クリアランス、配線交差、穴、レジストブリッジの新規違反は0件です。検査条件を緩和せず確認しました。'],
 ['残る基板検査',f"courtyardの重なり{D['courtyard']}件、B.Cuのcopper_sliver警告{D['sliver']}件が残ります。部品の保守的な本体外形モデルでは、本体同士・本体と他部品パッドの重なりは0件です。実装公差の受入は別途必要です。"],
 ['保持条件','基板のsetup/stackup、RP/USB/SWDの保護対象配線、部品の値・型番・実装区分が基準版と一致しました。'],
 ['ステンシル','角Rをnative CAD、Gerber、DXF、PDF、開口一覧へ反映。既実装部品を避ける切欠き輪郭を実配置から再計算しました。'],
 ],[105,414]),Spacer(1,8),
 p('手実装と実装工場への引き継ぎ','h'),
 p(D['stencil_acceptance_text']),
 p('最小ビアは外径0.40 mm／穴0.20 mmです。via-in-padには樹脂充填・銅蓋を指定し、積層JLC06161H-3313とUSB差動90 Ω ±10%の受入を確認します。CPLは最終配置に更新していますが、Q301の電極対応、各部品の機械中心、回転角と工場プレビューの確認は残っています。'),
 p('見積は基板5枚・一部実装2枚を基準とし、最新の別添費用表をT1条件に更新しました。旧公開価格は参考値として区別し、総額は再見積待ちです。発注・部品購入・工場への送信は行っていません。'),
 p('実機での確認','h'),
 p('連続電流と温度上昇、電源投入順序、USB通信、水晶起動、センサのタイミングは実測前です。今回の変更で高速回転や3 A連続動作の保証が追加されたものではありません。メーカーとの形状・接続の一致と、動作・製造の適合を区別して扱います。'),
 p('参照資料','h'),
 p('[1] ADI TMC6460 Datasheet Rev.0。pp.22〜24、30〜32、54、156。外付け部品、ピン制約、FAULTN、RREF・ADC設定。\nhttps://www.analog.com/media/en/technical-documentation/data-sheets/tmc6460.pdf','small'),
 p('[2] ADI TMC6460-EVKIT User Guide Rev.0 p.13 と公式設計ファイル。U301のパッド・開口、周辺回路を照合。\nhttps://www.analog.com/en/resources/evaluation-hardware-and-software/evaluation-boards-kits/tmc6460-evkit.html','small'),
 p('[3] ADI「SMT Assembly and PCB Design Guidelines for Maxim’s Standard Wire-Bonded Quad Flatpack No-Lead (QFN) Packages」。開口の分割・角丸・面積率の一般指針。採用した数値と局所切欠きは本設計の判断です。','small'),
 p('最終PCB SHA-256: '+D['pcb_sha256'],'small'),
 p('基準版: Drive RP1 S2設計ZIP SHA-256 178372056047a522bf2db6a4f9974030c475edd00f73427fd8f7c31828df6dc6。別添CPL・費用・切断条件の更新も統合。検証値と差分の原本は同梱review/を参照してください。','small')]

out=ROOT/(PREFIX+'_review.pdf')
doc=SimpleDocTemplate(str(out),pagesize=A4,rightMargin=38,leftMargin=38,topMargin=36,bottomMargin=39,
 title='TMC6460 R2-01 RP1 S2 T1 設計変更レビュー',author='TMC6460 design project')
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print(out)
