# Basic カタログ全件監査・形状変更候補

2026-12-29 10:54–10:58 JST。比較枝固定コミット 4a1d0c555012c03b1163b243683a9bae52a36352 の全ファイルSHAを確認して使用。現行設計と登録済み見積を変更しない。

## 全件照合

JLCPCB公開検索の componentLibraryType=base、100件/頁で4頁、全351種類・重複0・全base。182抵抗、88積層セラミックコンデンサ、6 LED、3 TVS等。結果は catalog.csv と catalog_receipt.json。再取得時は在庫・価格・件数が変動する。公式APIへの問い合わせには基板データ、アカウント情報を送らない。

## 新しい候補

| 対象 | Basic候補 | 判定 |
|---|---|---|
| D401 | C32677 ProTek PSM712-LF-T7 | 同じSOT-23、正規ランド3パッド完全同一、ピン1/2信号・3 GND一致、600W/8–20µs 対400W、同75pF typ、同+12/-7V stand-off、同リーク。価格$0.3315対$0.42、stock194566/発注可176575。ただしメーカー最新版は最大clamp +19/-11V@1Aで、現Semtech +20/-10V@5A、+26/-12V@17A。同一電流での負側クランプ保証が確認できず、600Wだけで優位とは判断しない。採用なし。 |
| C307 | C28233 100nF/100V X7R 0805 | 同定格だが現0603位置に正規0805ランドを適用すると短絡4、clearance1、mask bridge9。 |
| C309 | C13967 470nF/50V X7R 0805 | 同定格、現0603位置で短絡1、clearance1、mask bridge1。 |
| C201/C208/C311 | C28323 1µF/50V X7R 0805 | 同定格、C201短絡4等11件、C208 clearance/mask2件、C311短絡1等10件。全3個を置換しなければSKUは減らない。 |
| R120 | C25752 12k + C25768 22k×2 | 56k同値・分圧57倍、30V/公差・TCRの最大抵抗損失6.495mW、1個短絡時最大17.476mW（25℃公称62.5mW、125℃保守ディレーティング22.059mW）。元51k+5.1k案は公称56.1kで定数差及び1個短絡時180.054mW。3個案について固定R120周囲±3mm/50µm/0,90°の29,282通りを、14 courtyard・230表面銅箔AABB＋0.20mm余裕で検査、追加1個適格0。配置・ルート未成立。AABBの保守的スクリーニングであり、全基板または銅箔再配置による成立可能性を否定するものではない。 |

D401の正規EasyEDAランド C32677 vs C12067 は同じパッケージUUID、銅箔PAD形状・位置一致。既存CADはピン1 A、2 B、3 GND。メーカー組立精度・波形・クランプの実機保証は別。
0805比較は正規 pad 1.410005×1.350010mm、中心±0.999998mmに変更しただけの診断CAD。部品名・回路・配線は変更なし。KiCad DRCで元版0、候補すべて未配線0、上表は各候補に生じた銅/穴/マスク違反（フットプリント不一致各1は診断上当然で別数）。採用形状を生成したと誤解しない。候補ではcourtyard/シルク/部品端子/実効容量も未検証。

## 出典・再現

- [ProTek PSM712 公式 Rev13](https://protekdevices.com/wp-content/uploads/datasheets/psm712.pdf) SHA256 1a7a41ba08e3ba0c99cb5478104c36edbb5be0f150b2bbe7bb56c399f27f8621
- [Semtech SM712 公式製品](https://www.semtech.com/products/circuit-protection/esd-protection/sm712)。JLC登録のメーカーDatasheet 2004 SHA256 68cbb25462cc51536525d7da2ba3dbcbc1ae253daf5c26168bf6a1cf490f307b
- JLC C32677 https://jlcpcb.com/partdetail/C32677
- 正規ランドは JLCEDA/EasyEDA Official Library (https://lceda.cn/ , https://easyeda.com/) の /api/products/{SKU}/components?version=6.4.19 公開エンドポイント。C32677 SHA d6ef606d99a5ff2a1a9c3a8860ef1c422bd789adb1148f09b707792fca925674、C12067 SHA 37e5feaf8c3842761e6532659a97d245b4b38af39d7b8d1cc1f5de7557fb8267。C28233 SHA 1bfd46732b0c116f0e67391dac3df61f25e2b74fa2fe8d3d294a7eb1df1b8caa、C13967 SHA 28176e961efcdabdbdaf30336c3688bce9e5db90066dbe6a2eb1ccda3d6d48a6、C28323 SHA 5abb3f775bf45ff4b11ee87be21874e45796f7a0523979a3a4ba2bb70451acb4。生ライブラリ・データシートは再配布しない。
- 作業ディレクトリ内 repo/ に比較枝固定コミットの展開ディレクトリを1個置く。catalog_review.py は別作業フォルダに公開一覧を取得（--download）し、必要列だけCSV化する。check_fit.py を /usr/bin/python3 (pcbnew) で実行、出力は results/。出力ディレクトリへ元fp-lib-table、TMC6460.pretty、TMC6460.kicad_druを複製後 kicad-cli pcb drc --format json を実行。各検査は個別XDGディレクトリを使用。split_screen.py は同じ作業場所でnumpy/pcbnewを使う。review.json に今回の結果を保存。

## 結論
厳密同等の追加採用0、R121/C308の検証済み2種類のみ維持。単純置換候補を増やして既存の品質を壊さない。現行の部品種類統合はBASIC同士を統合しても通常Extended種類料は減らない。新しい代替は具体的な適合根拠が揃った場合にだけ検討。
