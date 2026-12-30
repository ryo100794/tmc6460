# TMC6460 サーボドライバ基板

現行設計は12–24 V入力の最終O版です。基板外形は30.00 × 40.00 mm、4個の取付穴はφ2.50 mm、中心間は26.00 × 36.00 mmです。履歴はGitコミットで参照できます。

| 用途 | ファイル |
|---|---|
| KiCad 10 設計 | [プロジェクト](design/kicad/TMC6460.kicad_pro) · [PCB](design/kicad/TMC6460.kicad_pcb) · [回路図](design/kicad/TMC6460.kicad_sch) |
| 基板製造入力 | [Gerber・ドリル・ジョブ計16ファイル](manufacturing/pcb/gerbers/) |
| 実装入力 | [BOM 40品種](assembly/bom.csv) · [CPL 69参照](assembly/cpl.csv) |
| 手実装ステンシル | [U2用4片・188開口](manufacturing/stencil/) |
| 照合 | [検証台帳](verification/) · [設計差分](docs/design-notes.md) |

保存したファイルはルートで `sha256sum -c SHA256SUMS` を実行して照合できます。
