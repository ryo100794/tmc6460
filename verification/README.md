# 現行チェックアウトの検証
- native_drc.json / native_erc.json / schematic.net.xml: この命名・ライブラリ整理後の実CAD検査。
- normalization_checks.json: 88ネットと16再生成CAM形状、BOM/CPL・手ステンシル同一性。
- repository_normalization.json: 旧名→現行名の対応、未使用ライブラリの削減記録。
- source_manifest.json: immutable A255元データのハッシュ（現在の命名整理後CAD SHAではない）。
- 旧版の詳細証跡は固定コミットa1ae938、旧比較コミット9ef6dee/7c716daに保持。現行チェックアウトには旧設計CADは置かない。
