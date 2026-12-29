# TMC6460 モータードライバ基板

**現行基準：12–24 V入力 A255（2026-12-29 JST）。設計・比較見積用。製造承認・発注・通電済みではありません。**

12 V専用版は保守終了。過去の構成・資料・改修はGit履歴から参照できます。
A255は固定基準とし、以後のBasic部品置換は別の比較変更として検討します。

## まず開く場所

- **固定設計・見積資料**：[A255固定コミット](https://github.com/ryo100794/tmc6460/commit/a1ae93883840f17fee71c7c5574ee5aeda988f25)（mainの設計元）
- **作業中のBasic化**：[検討ブランチ](https://github.com/ryo100794/tmc6460/tree/basic-cost-review)／[最新の進捗・残件](https://github.com/ryo100794/tmc6460/blob/basic-cost-review/docs/progress.md)／[検証一式](https://github.com/ryo100794/tmc6460/tree/basic-cost-review/verification/basic_review)
- **過去の設計**：[コミット履歴](https://github.com/ryo100794/tmc6460/commits/main/)（12V専用版は保守終了、過去参照のみ）
- **フォルダと保存ルール**：[リポジトリ案内](docs/repository-map.md)

## 固定版のファイル配置

| フォルダ | 内容 |
|---|---|
| [design/kicad](design/kicad/) | 編集用KiCad PCB・回路図・プロジェクト・ローカルライブラリ |
| [assembly](assembly/) | 工場実装用BOM・CPL（41品種／69参照）、手実装区分は検証記録 |
| [manufacturing/pcb/gerbers](manufacturing/pcb/gerbers/) | 工場見積用Gerber（F.Pasteは手実装部品を除外） |
| [manufacturing/stencil](manufacturing/stencil/) | 手実装専用ステンシル（工場用と別） |
| [verification](verification/) | DRC/ERC、回路・配線・製造余裕、BOM/CPL監査、再現資料 |
| [quote](quote/current.md) | 見積条件と表示額、未確認事項 |
| [docs](docs/) · [licenses](licenses/) | 設計判断・ライセンス |

設計源・製造ファイルは圧縮せず保存しています。版別フォルダは作らず、Gitコミットで版管理します。KiCadの既存ファイル名・ライブラリIDは参照を保つため維持しています。

`sha256sum -c SHA256SUMS` でスナップショット内のファイルを照合できます。CADと見積用ファイルの元パッケージハッシュは [verification/source_manifest.json](verification/source_manifest.json) を参照してください。
