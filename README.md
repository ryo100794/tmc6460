# TMC6460 モータードライバ基板

**作業ブランチ：A255からR121/C308をBasicに置換した比較版。固定基準はmain。製造承認・見積提出・発注・通電なし。**

12 V専用版は保守終了。過去の構成・資料・改修はGit履歴から参照できます。
A255はmainで固定。[作業進捗と残件](docs/progress.md) / [今回の検証](verification/basic_review/) を参照。

| フォルダ | 内容 |
|---|---|
| [design/kicad](design/kicad/) | 編集用KiCad PCB・回路図・プロジェクト・ローカルライブラリ |
| [assembly](assembly/) | 工場実装用BOM・CPL（40品種／69参照）、手実装区分は検証記録 |
| [manufacturing/pcb/gerbers](manufacturing/pcb/gerbers/) | 工場見積用Gerber（F.Pasteは手実装部品を除外） |
| [manufacturing/stencil](manufacturing/stencil/) | 手実装専用ステンシル（工場用と別） |
| [verification](verification/) | DRC/ERC、回路・配線・製造余裕、BOM/CPL監査、再現資料 |
| [quote](quote/current.md) | 見積条件と表示額、未確認事項 |
| [docs](docs/) · [licenses](licenses/) | 設計判断・ライセンス |

設計源・製造ファイルは圧縮せず保存しています。版別フォルダは作らず、Gitコミットで版管理します。KiCadの既存ファイル名・ライブラリIDは参照を保つため維持しています。

`sha256sum -c SHA256SUMS` でスナップショット内のファイルを照合できます。CADと見積用ファイルの元パッケージハッシュは [verification/source_manifest.json](verification/source_manifest.json) を参照してください。
