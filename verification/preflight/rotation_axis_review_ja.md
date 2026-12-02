# 実装の回転中心と向き：見積用の再確認

対象：手実装3品 U2/J2/J3 を除く表面75行。現PCB SHA-256 e121c63e72ccad46862cfa1d41bcd7a0433a62090d60d0cbd14f3b550c9ba827。座標は基板左下原点＋X右、＋Y上、上面から反時計回りが正。旧見積CSVの全75点を現CAD基準点から再計算して照合した。新CSVは見積・プレビュー確認用で、工場の実装承認や実装済み現物の証明ではない。

| 対象 | 旧CPL → 今回の見積レビュー用 | 根拠 |
|---|---|---|
| J1 USB-C | (3.6000, 7.2800) mm・270°を維持 | GCTの本体中心＋番号付き端子の方向。左向き。CADのA1/B12ランド＝(7.2800, 10.4800) mm。EasyEDAライブラリ座標基準点のX=5.0275 mmを部品中心と取り違えない。 |
| J4 8ピン | (20.0000, 12.0000) → (20.1000, 12.0000) mm、270°→90° | JSTの8.6×2.0 mm樹脂本体とライブラリ本体領域。番号付き端子で位置合わせした本体図の中心は(20.097928, 11.999936) mm。1番は (19.1500, 14.8000) mm側。 |
| J5 3ピン | (18.9000, 1.8500) → (18.9000, 1.9500) mm、0°→180° | JSTの4.6×2.0 mm樹脂本体とライブラリ本体領域。番号付き端子で合わせた本体図の中心は(18.899280, 1.948563) mm。1番は (18.1000, 1.0000) mm側。 |
| Q301 C51025839 | (1.5000, 16.2000) mm・270°を維持 | 代替HSCB20N06の本体図中心＝(1.500000, 16.196495) mm。保持差0.003505 mm。データシートの分割裏面電極に対応させたCコード登録ランドは8（大D）→基板D、7（小S）→基板S。元部品C6225451の番号対応とは逆。今回の4信号端子による位置合わせで8ランド最大中心差0.0456 mm。 |
| R201 | (8.6000, 15.3000) mm・180°を維持 | 0402無極性。現CADの2端子の中点。個別Cコードのマウンタ基準点は未確認。 |
| D101/D401/Q101/U3/U5/U6/U7 | X/Yを維持し、回転のみ7行変更 | 同一T1に取り込まれていた別レビューCSVと、番号付きランドによる独立の既存方向比較が一致。中心やランド形状差の工場確認は残る。 |

J4/J5は基準点を0.10 mm刻みの公称本体中心へ補正した。CADのランド・基板原点は変更せず、ピン1と回転中心を別に記録した。フットプリントの配置原点（EasyEDA Ref）とパッケージ本体の幾何中心（Mid）は別であり、いずれもJLCPCBマウンタの吸着位置を保証しない。残りの行は座標基準・層を照合したのみで全機種の独立した極性・実装間隔確認ではない。工場の3D表示がない状態で製造には回さない。

- [新しい実装用レビューCSV](../../quote/inputs/cpl_rotation_checked_NOT_FOR_FAB.csv) ／ [全75行の根拠と基準点比較](cpl_rotation_axis_readback.csv)
- [JLCPCBのCPL仕様](https://jlcpcb.com/help/article/pick-place-file-for-pcb-assembly)、[EasyEDAのMidとRef](https://docs.easyeda.com/en/PCB/Export-Coordinate/index.html)
- 一次資料：[GCT USB4110](https://gct.co/files/drawings/usb4110.pdf)・[JST SUR](https://www.jst.com/wp-content/uploads/2025/06/eSUR.pdf) p.2・[HUASHUO HSCB20N06](https://atta.szlcsc.com/upload/public/pdf/source/20260204/BD9964B39AAE8701A5AED70EC777FEF2.pdf) p.1/5。
- フットプリント情報源：嘉立创EDA/EasyEDA官方库（JLCEDA/EasyEDA Official Library） [JLCEDA](https://lceda.cn/) ／ [EasyEDA](https://easyeda.com/)。
- 再現：リポジトリルートから `python verification/preflight/check_rotation_axes.py <外部に保存したCコードJSONディレクトリ>`。入力名は C5143489.json / C594379.json / C51025839.json。EasyEDA公式 `https://easyeda.com/api/products/{Cコード}/components?version=6.4.19.5` の応答。コードは比較用CSVの2ファイルのみを書き出す。旧見積入力、元CAD、元BOMは保持。
