# TMC6460 モータードライバ基板

**作業ブランチ：A255からR121/C308をBasicに置換した比較版。固定基準はmain。製造承認・見積提出・発注・通電なし。**

12 V専用版は保守終了。過去の構成・資料・改修はGit履歴から参照できます。
A255はmainで固定。[作業進捗と残件](docs/progress.md) / [今回の検証](verification/basic_review/) を参照。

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

未採用の候補・途中経過は [review/alternatives](review/alternatives/) と [docs/progress.md](docs/progress.md)。別版のCADはこの枝内に置きません。
