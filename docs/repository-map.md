# リポジトリ案内

## ブランチの役割

| ブランチ | 何が入るか | 更新ルール |
|---|---|---|
| [main](https://github.com/ryo100794/tmc6460/tree/main) | 固定した現行設計、対応する製造・実装データ、検証記録、保存済み見積の条件 | 採用を決めた版のみ。現在BASIC01。A255は固定コミット a1ae938 に保持 |
| [basic-cost-review](https://github.com/ryo100794/tmc6460/tree/basic-cost-review) | Basic置換比較の実CAD、評価資料、[進捗・未解決事項](https://github.com/ryo100794/tmc6460/blob/basic-cost-review/docs/progress.md) | BASIC01採用2件の根拠と未採用比較を保全。mainだけが現行設計 |

過去版はGitコミット履歴で保持する。前のGit設計版は b56bf19。12V専用版の保守は終了し、別の新規作業を作らない。Git以前の比較・復旧資料は既存の保存先に保全（公開リポジトリの履歴と混同しない）。

## フォルダの契約

```
README.md                    # 入口、固定版・作業中ブランチへの案内
SHA256SUMS                   # そのチェックアウトでのファイル整合性
design/kicad/                # 編集する正本（PCB、回路図、プロジェクト、ライブラリ）
assembly/                    # BOM/CPL、工場と手実装の区別
manufacturing/pcb/gerbers/   # 基板出力
manufacturing/stencil/       # 手実装用ステンシル、開口・輪郭
docs/                        # 設計方針、リポジトリ案内、作業中枝のprogress.md
verification/                # 現行CADの検証証跡
verification/accepted_substitutions.json # main採用2品と現行見積入力SHA
verification/basic_review/   # 比較枝：採用根拠・図・生成コード
review/alternatives/        # Basic作業枝のみ：未採用候補の結果（別CADを含めない）
verification/reproduction/   # 版の再現に使用したコード、再実行の前提を明記
quote/current.md             # 実際に保存した見積条件・価格・未確認事項
licenses/                    # ライセンス
```

## 保存ルール

- 正本と作業中の比較案をmainに混在させない。作業中枝の `docs/progress.md` に対象・判断理由・最新成果・次の工程・採否を更新する。
- 日付・リビジョンをファイル名や版別フォルダに追加しない。履歴はGitで管理。KiCadプロジェクトは TMC6460.kicad_pro、使用中のフットプリント・シンボルだけをTMC6460ライブラリに保持する。
- Gitへは未圧縮のCAD/BOM/CPL/Gerber・ステンシル・必要な検証データとコードを置く。大きな過去比較一式は既存Driveへ保全する。不要な重複コピー・個人情報・認証情報・カートIDを公開Gitへ置かない。
- 見積登録済みデータと未提出比較を区別する。製造個別承認・実機測定とローカル検査合格を混同しない。
- 配置や製造入力を変更したコミットは検証結果をセットにし、採用版のSHAと差分を確認する。命名変更に伴う参照修正はCAD形状・88ネット・CAM一致を検証する。
