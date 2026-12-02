# 改訂CPLの座標再照合とPCの3D確認

2026-12-02 JST。現行T1 PCB（SHA-256 e121c63e72ccad46862cfa1d41bcd7a0433a62090d60d0cbd14f3b550c9ba827）と改訂CPL（SHA-256 45de58faeaf79e449bd88a1b60ce96a77f257b53f3bd40e5fde28e003be1ffb5）を照合。設計や提出済みファイルは変更していない。

- 75点の改訂X/Yは[回転中心確認表](cpl_rotation_axis_readback.csv)の確定したレビュー値と一致。現行PCBの銅箔パッドと既存EasyEDAカタログの番号付きパッドを再計算し73点の最良角がCPLと一致した。Q301はC51025839の別計算で270°に一致し、R201はEasyEDAの対応モデルなし、無極性0402の両パッド中点を維持。
- [番号付きパッドの再計算表](current_cpl_catalog_fit.csv)の catalog_reference はライブラリ原点のフィット結果で、部品中心やマウンタ中心ではない。J1/J4/J5の本体軸とQ301分割パッドの対応は[個別確認表](rotation_axis_review_ja.md)を優先。パッドサイズ・間隔、未対応の番号体系、機械原点についてのレビュー判定はそのまま保持。
- 事前照合後、接続PCのChromeでJLCPCBの Component Placements → 3D → Top を表示。プレースホルダーではなくコネクタ、ICなどの実形状を確認。J1の開口は基板左側、J4は上側の端子1方向、J5は左側の端子1方向、Q301は基板上面図の左上に向きマーク。プレビューのマークは向きの補助情報で、基板上のピンや吸着位置を測定した結果ではない。
- この表示は見積のプレビュー。75点すべての3D目視、工場DFMや製造データの確認、実機、発注は行っていない。

カタログ座標出典：嘉立创EDA/EasyEDA官方库（JLCEDA/EasyEDA Official Library）[JLCEDA](https://lceda.cn/) ／ [EasyEDA](https://easyeda.com/)。
