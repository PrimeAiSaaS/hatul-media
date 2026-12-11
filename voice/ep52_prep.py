#!/usr/bin/env python3
"""ep52 VOICED (Series 2 ep6): voice-bank 2026-12-07 lines 5200-5207. Decode, tighten pauses, save npy + meta.json."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ep28_prep import decode, tighten, envelope, SR
OUT = os.path.join(HERE, 'ep52', 'proc')
SRC = {i: f'ep52/line{i:02d}.mp3' for i in range(8)}
MAXP = {i: 0.22 for i in SRC}
MAXP[3] = 0.35  # "עוד עשרים שניות..." keeps air
def main():
    os.makedirs(OUT, exist_ok=True); meta = {}
    for i, f in SRC.items():
        x = decode(os.path.join(HERE, f))
        y = tighten(x, MAXP[i]); y = y / (np.max(np.abs(y)) + 1e-9) * 0.95
        np.save(os.path.join(OUT, f'line{i:03d}.npy'), y.astype(np.float32))
        meta[i] = dict(dur=round(len(y) / SR, 3), orig=round(len(x) / SR, 3), env=envelope(y), src=f)
        print(i, meta[i]['orig'], '->', meta[i]['dur'])
    json.dump(meta, open(os.path.join(OUT, 'meta.json'), 'w'))
if __name__ == '__main__':
    main()
