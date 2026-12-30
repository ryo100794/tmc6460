# O版の検証

KiCad 10.0.8でBASIC01とOの両方を検査しました。保存済みの銅箔を使用し、`pcb drc --severity-all --all-track-errors --schematic-parity` と `sch erc --severity-all` を実行しました。両版ともDRC、未結線、回路図整合差、ERCは各0件です。適用ルールと無視項目はネイティブJSONに記載しています。

`schematic.net.xml` はO版の回路図出力です。88ネット・333端子の所属と基板パッドのネット割当を旧版と比較しました。`source_manifest.json` は設計・製造入力の個別SHA-256、`normalization_checks.json` は比較値です。`repository_normalization.json` と `reproduction/normalize_layout.py` は固定名への初回整理の履歴です。
