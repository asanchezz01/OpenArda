"""Junta as vistas das árvores em public/texturas3d/arvores.webp (3 colunas × 7 linhas de espécies).
Uso: uv run --with pillow --with numpy python scripts/blender/atlas-arvores.py <pasta>"""
import os, re, sys
import numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__)); fonte = open(os.path.join(AQUI, 'arvores.py')).read(); ESPECIES = re.findall(r"'(\w+)'", re.search(r'ESPECIES = \[(.*?)\]', fonte).group(1))
ims = [np.asarray(Image.open(os.path.join(sys.argv[1], n + '.png')).convert('RGBA')).astype(float) for n in ESPECIES]; h, w = ims[0].shape[:2]; A = np.zeros((h * 7, w * 3, 4))
for i, im in enumerate(ims):
    c, a = im[..., :3] * (im[..., 3:] / 255), im[..., 3:] / 255   # espalha a cor das bordas pelos pixels vazios, para os mipmaps não escurecerem
    cor, peso = c.copy(), a.copy()
    for _ in range(14):
        v = np.pad(cor, ((1, 1), (1, 1), (0, 0))); q = np.pad(peso, ((1, 1), (1, 1), (0, 0))); sv = sum(np.roll(v, d, (0, 1)) for d in ((0, 1), (1, 0), (0, -1), (-1, 0)))[1:-1, 1:-1]; sq = sum(np.roll(q, d, (0, 1)) for d in ((0, 1), (1, 0), (0, -1), (-1, 0)))[1:-1, 1:-1]
        falta = peso[..., 0] < .02; ok = falta & (sq[..., 0] > 1e-3); cor[ok] = sv[ok] / sq[ok] * .5; peso[ok] = .5
    m = peso.max() and (cor[peso[..., 0] > .02] / peso[peso[..., 0] > .02]).mean(0); rgb = np.where(peso > .02, cor / np.maximum(peso, 1e-6), m); A[i // 3 * h:(i // 3 + 1) * h, i % 3 * w:(i % 3 + 1) * w] = np.concatenate([rgb, a * 255], -1)
s = os.path.join(AQUI, '../../public/texturas3d/arvores.webp'); Image.fromarray(np.clip(A, 0, 255).astype('u1')).save(s, quality=88, alpha_quality=92, method=6, exact=True); print(A.shape, os.path.getsize(s))
