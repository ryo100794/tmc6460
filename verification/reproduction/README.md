# Reproducibility
The normalizer takes a copy of the original fixed checkout, retains only used footprints and symbols, and remaps names without geometry changes. Run with KiCad's Python:
```
/usr/bin/python3 normalize_layout.py <copy-of-checkout> <original-checkout>
```
The input is the pre-normalization immutable A255 commit a1ae938 (or the comparison commit 9ef6dee/7c716da). The output is the normalized project. The original A255 proof scripts and detailed logs remain in the immutable commit; do not use them as current outputs. Current DRC/ERC and regenerated CAM comparison are in ../.
