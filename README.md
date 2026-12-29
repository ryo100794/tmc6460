# TMC6460 モータードライバ基板

**現行：12–24 V入力 BASIC01（R121・C308採用）（2026-12-29 JST）。設計・比較見積用。製造承認・発注・通電済みではありません。**

12 V専用版は保守終了。過去の構成・資料・改修はGit履歴から参照できます。
A255はGit履歴に保全。承認済みのBASIC01のみを現行とし、その他の比較案は別ブランチのままです。

## まず開く場所

- **固定設計・見積資料**：[A255固定コミット](https://github.com/ryo100794/tmc6460/commit/a1ae93883840f17fee71c7c5574ee5aeda988f25)（変更前の固定基準）
- **BASIC化の比較根拠**：[検討ブランチ](https://github.com/ryo100794/tmc6460/tree/basic-cost-review)／[最新の進捗・残件](https://github.com/ryo100794/tmc6460/blob/basic-cost-review/docs/progress.md)／[検証一式](https://github.com/ryo100794/tmc6460/tree/basic-cost-review/verification/basic_review)
- **過去の設計**：[コミット履歴](https://github.com/ryo100794/tmc6460/commits/main/)（12V専用版は保守終了、過去参照のみ）
- **フォルダと保存ルール**：[リポジトリ案内](docs/repository-map.md)

## 現行版のファイル配置

| フォルダ | 内容 |
|---|---|
| [design/kicad](design/kicad/) | [TMC6460.kicad_pro](design/kicad/TMC6460.kicad_pro)、PCB・回路図・現行ライブラリのみ |
| [assembly](assembly/) | 工場実装用BOM・CPL（40品種／69参照）、手実装区分は検証記録 |
| [manufacturing/pcb/gerbers](manufacturing/pcb/gerbers/) | 工場見積用Gerber（F.Pasteは手実装部品を除外） |
| [manufacturing/stencil](manufacturing/stencil/) | 手実装専用ステンシル（工場用と別） |
| [verification](verification/) | 現行DRC/ERC・回路差・CAM同一性・命名整理の検査 |
| [quote](quote/current.md) | 見積条件と表示額、未確認事項 |
| [docs](docs/) · [licenses](licenses/) | 設計判断・ライセンス |

設計源・製造ファイルは圧縮せず保存しています。版別フォルダは作らず、Gitコミットで版管理します。KiCadのファイル名はTMC6460に統一し、現行で使うフットプリント84個とシンボル29個だけを1つのライブラリへ整理しています。元の固定設計と見積入力の実体はGit履歴に保全。

`sha256sum -c SHA256SUMS` でスナップショット内のファイルを照合できます。CADと見積用ファイルの元パッケージハッシュは [verification/source_manifest.json](verification/source_manifest.json) を参照してください。
