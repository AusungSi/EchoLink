"""Generate six independent cases and seven synthetic PNGs for the workflow test."""
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image

root = Path(os.environ['ECHOLINK_TEST_ROOT'])
prefix = os.environ['ECHOLINK_TEST_CASE_PREFIX']
y, x = np.mgrid[:128, :128]
rows = []
for group in range(2):
    for index in range(3):
        case = f'{prefix}_{group}{index}'
        files = []
        for rep in range(2 if group == index == 0 else 1):
            ellipse = ((x - 62 - rep * 3) / (24 + group * 4 + index)) ** 2 + ((y - 64) / (21 + index)) ** 2 < 1
            noise = np.random.default_rng(41 + group * 10 + index + rep).normal(0, 3, (128, 128))
            image = np.clip(35 + .21 * y + noise + (122 + group * 16) * ellipse, 0, 255).astype(np.uint8)
            name = f'{case}_{rep}.png'
            Image.fromarray(image).save(root / name)
            files.append(name)
        rows.append(dict(group=group, case=case, names=files))
(root / 'fixture.json').write_text(json.dumps(rows), encoding='utf-8')
