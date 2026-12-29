# Preferred Extended 部品の比較

確認日：2026-12-29 JST。比較版（Basic R121/C308の置換済み）を対象。現行CAD・製造資料・見積は変更しない。

結論：残Extended 25/25種類全て通常Extended（preferredComponentFlag=false）、JLC公開カタログで全25種注文可能数量あり。Preferred候補全1,235種類を13ページ照合。厳密に同等で採用可能な追加置換0種類。R120 C25796は値・公差・TCRが同じ唯一の有望な条件付き候補だが定格・実装公差の低下があるため保留。費用比較は Economic の種類費 $3/種類（JLC公式FAQ https://jlcpcb.com/help/article/pcb-assembly-faqs ）で通常25種 $75、R120候補採用可能なら24種 $72、部品単価 .0044→.001（2枚の理論差 $0.0068、供給ロス除外）。最新のブログ例$3.07も別記 https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype 。実際の見積価格ではなく理論比較、再登録・発注なし。

公式検索の再現方法：

POST https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList/v2 へ公開カタログ検索 JSON（設計情報なし）：{"currentPage":1,"pageSize":25,"keyword":"C25796","componentLibraryType":null,"preferredComponentFlag":null,"stockFlag":null,"stockSort":null,"firstSortName":null,"secondSortName":null,"componentBrand":null,"componentSpecification":null,"componentAttributes":[],"searchSource":"search"}。Exact componentCodeで検証。全Preferred一覧はkeyword=null,preferredComponentFlag=true,pageSize=100,currentPage=1..13。1,235全件exact unique、全true。検索応答のcomponentLibraryTypeとpreferredComponentFlagで判定する（商品ページSSRではフラグがundefinedの場合があり採用しない）。対照：C19077499 expand true、C25100 expand false、C11702 base false。PreferredはBasicではない。対象パッケージ・値・用途型番の文字列フィルタで候補抽出したため、誤記/未明示の全代替を数学的に否定するものではない。

R120詳細：現KOA RK73H1ETTP5602F C71703、候補UNI-ROYAL 0402WGF5602TCE C25796、stock 514382/available413262/USD .001、exact search digest b07636453440cbdf3686b9f39378b2f8947cc29985ffd398cb871373b1ad28d8。56kΩ±1%、100ppm/K、0402、候補50V/62.5mW −55～155℃。既存KOA最新版メーカー https://www.koaspeer.com/pdfs/RK73H.pdf （2026-01-27版）1E 0.1W/75V/AEC-Q200（JLC旧63mW表示を訂正）。候補WGFシリーズ https://datasheet.lcsc.com/lcsc/1810111814_UNI-ROYAL-Uniroyal-Elec-0402WGF1003TCE_C25741.pdf#page=4 と個別 https://item.szlcsc.com/26539.html 。既存ADC校正、RC、Q101は56kのままで変更不要。125℃/30V故障ストレスRmin=56000*.99*.99=54885.6Ω、P=16.39774mW、候補 ambient derating Pmax=.0625*(155−125)/(155−70)=22.0588mW、margin5.6611mW、連続故障電圧上限34.795V、KOA現資料 derating35.29mW。候補は30V保護契約内だがAEC未確認・電力/電圧余裕低下、同等不採用。

ランド：旧pad円角幅.54高さ.64、pitch1.02、radius.135mm。新JLC公式EasyEDA C25796 https://easyeda.com/api/products/C25796/components?version=6.4.19 SHA1c713c494ddf7ccab39601d432f5f2d9a65d1c6ab46d9ceee463c862d6c68bab。pad x±.432816, w.565658,h.540004,pitch.865632 rect。WGFメーカー L.9–1.1 W.45–.55 底B.15–.35、KOA L.95–1.1 W.45–.55 底d.15–.30mm。各L/W/Bの3点×x/y位置±.05mm/0×角度±2°/0×左右=1458離散点（独立幾何モデル、工場保証値ではない）。底端子長方形を回転並進しland polygon（円角32分割）とclip、交差面積、端子面積率を比較。

旧KOA×旧land nominal .124910,min area .067323,min fraction .572605。WGF×旧land nominal .124910,min area .066342,min fraction .422101。WGF×公式land nominal .125000,min area .064282,min fraction .630762。paste旧 .329933mm²、公式 .305458mm²、旧+8.0%。公式land変更なら現CAD/パターン/ステンシル検証が必要、新WGF旧landは底端子被覆低下。採用せず比較記録のみ。

他の候補：D102 C7502700 RB751S-40 はPreferredだが旧ONsemi https://www.onsemi.com/pdf/datasheet/rb751s40-d.pdf の150℃/225mWと新125℃/150mW・高温漏れ未保証、ADCクランプ用途の同等性が不足。D401 C7420375 SM712 300Wは旧Semtech 400W https://www.semtech.com/products/circuit-protection/esd-protection/sm712 から格下げ（surge電流は波形・規格区別）。D301 C41376091 200Wは現400Wより下。Q101 C28646265 BSS138W 50Vは現60Vかつ2.5V RDS保証を置換できない。D303 C22466375 40V1Aは旧flat-lead SC90/SOD323F互換、漏れ・温度・surge保証の実証なし。他候補も同一ランドまたは特性未確認。

ランドの寸法値の出典：JLCEDA/EasyEDA Official Library (https://lceda.cn/ , https://easyeda.com/)。公式ライブラリの生データは再配布しない。価格・在庫は確認時点であり、工場割当・実見積は未確認。

[25 SKUの監査結果](preferred_catalog.csv)
