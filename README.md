# TMC6460 モータードライバ基板

**設計・見積もりレビュー用。製造・発注用ではありません。**

| フォルダ | 内容 |
|---|---|
| [design/kicad](design/kicad/) | 編集用KiCadプロジェクト・PCB・回路図・ローカルライブラリ |
| [design/engineering](design/engineering/) · [design/analysis](design/analysis/) | 設計条件と根拠 |
| [assembly](assembly/) | 部品表、実装座標、全構成部品表 |
| [manufacturing/pcb](manufacturing/pcb/) · [manufacturing/stencil](manufacturing/stencil/) | 基板出力・積層、手実装ステンシル |
| [verification](verification/) | ERC/DRC、配置・回路・製造前レビューの記録 |
| [quote](quote/) | [現在の比較見積もり](quote/current.md)・費用資料 |
| [docs](docs/) · [licenses](licenses/) | 閲覧用資料・ライセンス |

新版は版別フォルダを作らず、同じファイルをコミットで更新します。過去版はGit履歴から取得できます。過去の検証ログに記載された元パッケージの相対パスは記録として保持しています。基板名を含むKiCadファイル名とライブラリIDは、参照を保つため変更していません。

現在のファイルは `sha256sum -c SHA256SUMS` で検証できます。
