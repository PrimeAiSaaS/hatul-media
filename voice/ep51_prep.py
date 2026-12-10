#!/usr/bin/env python3
"""ep51 VOICED (Series 2 ep5): voice-bank 2026-12-07 lines 5100-5107 + stock 9000 "שנייה, מותק." (idx 90) and 9104 "רגע... מה?!" (idx 104). Decode, tighten pauses, save npy + meta.json."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ep28_prep import decode, tighten, envelope, SR
OUT = os.path.join(HERE, 'ep51', 'proc')
SRC = {i: f'ep51/line{i:02d}.mp3' for i in range(8)}
SRC[90] = 'stock/sharit_9000.mp3'; SRC[104] = 'stock/cat_9104.mp3'
MAXP = {i: 0.22 for i in SRC}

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
