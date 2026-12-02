TMC6460 R2-01 RP1 S2 実装座標監査（検討用・JLCPCBへ投入禁止）
対象はLibrary版の設計ZIP SHA-256 178372056047a522bf2db6a4f9974030c475edd00f73427fd8f7c31828df6dc6。
設計修正が作業中の別版は含まない。次版のGerber/BOM/CPLと混在させないこと。
PCB SHA-256 0e23f17045c149e17de456d6ce9314fd2f7409a04c16d66e4181f65647b13643。

座標：304ファイルのマニフェストとBOM/CPL/実装指定の75件の一致を確認。すべて表面。
Gerber外形は22×32 mm、原点左下、KiCad内部原点 (0,32 mm)。既存CPLからPCBフットプリント基準点との差は最大0.001 µm（出力の比較値、製造公差ではない）。
表面実装75部品に属する271箇所のペーストパッド中心が実Gerberと一致。基板原点の一括移動やY反転は不要。
ただしCAD基準点と機械の部品中心は別。今回の候補では機械中心を裏づけられない補正を一律に入れていない。

J1：EasyEDA部品原点はPCBの機械的本体中心と異なり、Xを+1.427503 mm移してはならない。USB-C本体中心を別に数値照合し、現CPLの (3.6000,7.2800) mm、270°、口は左向き。付属J1証明を参照。
U2：TMC6460ATU+Tは手実装。JLC用BOM/CPLに含めない。中心 (11.000,19.000) mm、KiCad 90°。上面を左下原点で見ると本体左下のピン1 (8.250,16.560) mm がCSN。ADIデータシート p.22: https://www.analog.com/media/en/technical-documentation/data-sheets/tmc6460.pdf#page=22

回転：75行44品番中43品番についてEasyEDAの正規Cコードを取得。番号付きパッドの向きだけを0/90/180/270度で評価した。両者のランド寸法・リードピッチ差、番号付き機械タブと記号タブ、部品本体中心は別扱い。残差や候補が小さいことは製造許容や部品の着座合格を意味しない。
候補CSVは9行の回転欄のみ変更: D101 90→270、D401 90→270、J4 270→90、J5 0→180、Q101 270→90、U3 0→180、U5 90→0、U6 180→90、U7 90→0。全XY、面、設計番号は原本を維持。
J4/J5は信号1番と配列で向きを決めた。機械タブの番号体系と中心は別途照合する。
Q301は暫定270°の候補を得たが、露出ランドのパッド名・電極対応を確定するまでCSVには未反映。型番はDiodes DMT6012LFDF-7。EasyEDAのパッケージ名に異なる型番文字列が入り、端子7/8とKiCadの重複1/4をメーカー図で個別に対応づけること。https://www.diodes.com/datasheet/download/DMT6012LFDF.pdf
R201は正規Cコード C2080681 のEasyEDA部品APIでComponent not found。JLCPCBの部品ページとTEの型番では確認済みの無極性0402。置換や回転変更を行わず、初期値を据え置いた。https://jlcpcb.com/partdetail/TEConnectivity-CPF0402B60K4E1/C2080681
残り：極性・部品本体中心・ランド差の該当行、Q301、工場プレビューを確認し、進行中の設計修正版に合わせて75行と補正を再計算する。元CAD/元CPL未変更、JLCPCB登録・注文なし。

情報源：JLCEDA/EasyEDA公式ライブラリ https://lceda.cn/ https://easyeda.com/ （Cコード別CADパッケージ）
JLCPCB CPL形式: https://jlcpcb.com/help/article/pick-place-file-for-pcb-assembly
EasyEDAのMid・Ref区別: https://docs.easyeda.com/en/PCB/Export-Coordinate/index.html
