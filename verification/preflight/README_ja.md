# TMC6460 T1 提出前の限定監査（2026-12-01）
基準: https://drive.google.com/file/d/1zEQ-keD_Vega0nN4HllheB_TKd_E8H0z/view
PCB SHA-256 e121c63e72ccad46862cfa1d41bcd7a0433a62090d60d0cbd14f3b550c9ba827。取得済みの同版原本を展開して読み取り、CADのS式・同梱BOM/CPLと新規取得した対象Cコードの座標を直接照合。以前の75点全体監査、43品種全体監査、ステンシル探索は再実行しない。候補は採用しない。

## 基板5枚の公開製造条件
- JLC06161H-3313、板厚クラス1.6mm、外層35µm、内層15.2µm、誘電体0.0994/0.55/0.1088/0.55/0.0994mmは公式積層表と同版指定が一致。銅・誘電体合計1.5384mm。実仕上がり厚、銅厚、材料は個別CAM未承認。
- 6層±10%インピーダンス制御、ENIG、POFVはいずれも公開条件に存在。最小0.40/0.20mmは一般POFV限界（穴0.20～0.50mm、外径は穴径+0.10mm以上、アスペクト比上限10:1）内。公称アスペクト比8:1、環状幅0.10mm。小径ビアは追加料金条件。現PCBに0.40/0.20mm 41本、0.50/0.20mm 108本、0.60/0.30mm 34本、0.50/0.30mm 10本。これは全ビア数であり充填本数と同義ではない。前版README指定の充填箇所を維持し、PTHと区別して個別CAMで承認する必要あり。
- 90Ω±10%=81～99Ω。同版保存の均一線路計算89.068/91.786Ω（B.Cu W/G=0.14/0.14mm、F.Cu短いネック0.13/0.14mm）は範囲内。公式計算ガイドの1oz外層1.6mil、内層0.6mil、レジスト1.2/0.6milは保存条件に整合。ただし本日ソルバーの再実行や全チャネル解析・TDRは行わない。公式一般仕様はこの設計での複合条件承認ではない。
- 公式資料: https://jlcpcb.com/impedance ; https://jlcpcb.com/help/article/user-guide-to-the-jlcpcb-impedance-calculator ; https://jlcpcb.com/jp/capabilities ; https://jlcpcb.com/blog/via-in-pad-design-deep-dive ; https://jlcpcb.com/help/article/via-in-pad-pofv-guide ; https://jlcpcb.com/help/article/pcb-via-covering ; https://jlcpcb.com/capabilities/Capab

## 5対象の限定CPL監査
JLCEDA/EasyEDA Official Library (https://lceda.cn/ および https://easyeda.com/) から、2026-12-01に https://easyeda.com/api/products/{Cコード}/components?version=6.4.19.5 の読み取りを行った。旧43品種データを入力にしていない。新規取得の4コードのUUID・原点・パッド中心だけを抽出し、fresh_catalog_geometry.jsonに記録。C2080681はComponent not found（404）を返し、再試行はtimeout。API応答を実装機のピックアップ中心や0度定義の証明とはしない。
- Q301: メーカーDS41142 Rev.4-2 p1底面図/p7推奨ランド図を確認。1/2/5/6=D、3=G、4=S、大EP=D、小EP=S。DBの7=D、8=Sを現CADの重複1・4へ対応。8物理ランドの照合で270度候補、最大中心差0.063634mm（大EP）。D/G/Sの幾何・ネット整合は確認したが、ランド寸法差の受入、機械原点、実装方式は未確定。JLC公開ページのAssembly Type=Wave Soldering表記と実品UDFN SMTも確認事項。https://www.diodes.com/datasheet/download/DMT6012LFDF.pdf ; https://jlcpcb.com/partdetail/DiodesIncorporated-DMT6012LFDF7/C6225451
- R201: C2080681とTE CPF0402B60K4E1の60.4kΩ/0.1%/0402/2端子は一致。抵抗は極性なし。DBの形状は未取得のため座標・角度は変更候補なし。https://www.te.com/en/product-1879216-9.html ; https://jlcpcb.com/partdetail/TEConnectivity-CPF0402B60K4E1/C2080681
- J1: GCT USB4110 Rev.B4 p1の部品面推奨ランドにあるA1/B12、A4/B9、B1/A12、B4/A9の共通電極とGNDシェルを新規DB・CADで突合。共通電極を物理1ランドとして照合し、固定脚4個を含む16物理ランドで270度。登録原点(5.027503,7.280000)mmはCAD中心(3.600000,7.280000)mmと異なる。機械中心がこの原点である根拠がないため、1.427503mmのX補正は採用しない。https://gct.co/files/drawings/usb4110.pdf
- J4/J5: JST SURシリーズ p2のNo.1回路、0.8mmピッチと固定端子のある構造を確認。DB番号付きパッド（J4 1～8、J5 1～3）とCADの信号番号で方向を定義し、固定タブはJ4 9/10、J5 4/5をCAD MPに幾何対応。90度/180度の候補。登録原点と実装機中心が同じとは確定できない。https://www.jst-mfg.com/product/pdf/eng/eSUR.pdf

candidate_CPL_delta_NOT_FOR_UPLOAD.csvは5部品の既存CPLと幾何候補差分。pin_mapping.csvは4品種39物理ランドの新規照合。CPL座標は左下原点(0,32)のX右Y上。表中のcatalog_originはDB原点を番号付き信号ランドの中心に最小二乗で合わせた値で、変更済み座標ではない。重複パッドと機械タブの対応は方向を定めた後の最小距離の一対一割当。残差は設計モデル間の値で工程精度・接合保証ではない。

## 判定
基板5枚・指定表面実装2枚の提出前準備はHOLD。公開仕様の同時受入・CPLの工場機械原点などが未確定。ステンシルは独立HOLD。unresolved_checklist.csv参照。原本・配置・部品・採用版・CPLの変更はゼロ。JLCへのアップロード、問い合わせ、発注、見積提出、実機なし。今回の確認ではDRC/ERCの再実行なし。部品全体の前回指摘は未解決のまま維持。
再現: python targeted_fit.py <T1正本ZIPを展開したルート>。原本に書き込まずこのレビュー用CSVのみ生成する。
