"""Texturas repetíveis dos sítios em 3D (cor neutra + relevo), geradas em NumPy e gravadas pelo Blender.
Uso: blender -b -P scripts/blender/texturas.py -- public/texturas3d"""
import os, sys
import numpy as np
N = 512
rg = np.random.default_rng(1937)
V, U = np.meshgrid((np.arange(N) + .5) / N, (np.arange(N) + .5) / N, indexing='ij')


def ruido(f0, f1, ex=1., ey=1., q=1.):
    """Ruído periódico por faixa de frequência (ex/ey > 1 alonga no eixo)."""
    fy, fx = np.meshgrid(np.fft.fftfreq(N) * N * ey, np.fft.fftfreq(N) * N * ex, indexing='ij'); f = np.hypot(fx, fy)
    e = np.where((f >= f0) & (f <= f1), 1 / np.maximum(f, 1) ** q, 0); h = np.fft.ifft2(np.fft.fft2(rg.normal(size=(N, N))) * e).real
    return h / h.std()


def blocos(linhas, col, var=.35, junta=.06, desl=.5, irreg=0.):
    """Fiadas com blocos de largura variável: (altura 0–1 com chanfro, tom por bloco)."""
    H, T = np.zeros((N, N)), np.zeros((N, N)); v = V * linhas + irreg * ruido(1, 6) * .5; u = U + irreg * ruido(1, 6) / col * .4; l = np.floor(v).astype(int) % linhas; fv = v - np.floor(v)
    for k in range(linhas):
        w = 1 + rg.uniform(-var, var, col); b = np.r_[0, np.cumsum(w) / w.sum()]; uu = (u + (k % 2) * desl / col + rg.uniform(0, .2) / col) % 1; i = np.clip(np.searchsorted(b, uu, 'right') - 1, 0, col - 1); m = l == k
        du = np.minimum(uu - b[i], b[i + 1] - uu) * linhas; dv = np.minimum(fv, 1 - fv); d = np.minimum(du, dv); H[m] = np.clip(d / junta, 0, 1)[m]; T[m] = rg.normal(size=col)[i][m]
    return H * H * (3 - 2 * H), T


def salvar(pasta, nome, alt, cor, forca):
    import bpy
    gx = (np.roll(alt, -1, 1) - np.roll(alt, 1, 1)) * forca; gy = (np.roll(alt, -1, 0) - np.roll(alt, 1, 0)) * forca; n = np.stack([-gx, -gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    cor = np.clip(cor if cor.ndim == 3 else np.repeat(cor[..., None], 3, -1), 0, 1); cor = np.clip(cor * (.86 / cor.mean()), 0, 1)
    for suf, d in (('', cor), ('-n', n * .5 + .5)):
        im = bpy.data.images.new(nome + suf, N, N, alpha=False); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(np.concatenate([d, np.ones((N, N, 1))], -1).astype('f4').ravel())
        im.file_format = 'WEBP'; im.filepath_raw = os.path.join(pasta, nome + suf + '.webp'); im.save(quality=80)


def gerar(p):
    g, m = ruido(40, 200, q=.4), ruido(1, 7)
    H, T = blocos(10, 6, junta=.07); salvar(p, 'cantaria', H + .1 * T * H + .05 * g, .62 + .27 * H + .035 * T + .018 * g + .03 * m, 5)
    H, T = blocos(13, 8, var=.6, junta=.16, irreg=.2); salvar(p, 'rustica', H * (1 + .25 * T) + .12 * g, .5 + .36 * H + .065 * T + .03 * g + .03 * m, 5)
    L = 16; v = V * L; l = np.floor(v); fv = v - l; u = U * 20 + (l % 2) * .5; c = np.abs((u % 1) - .5) * 2; tb = rg.normal(size=(L, 21))[(l % L).astype(int), np.floor(u).astype(int) % 20]
    borda = fv - .32 * (1 - np.sqrt(np.clip(1 - c ** 2, 0, 1))); a = np.where(borda > 0, 1 - borda, .25) * (1 - .35 * c ** 6); salvar(p, 'telha', a + .03 * g, .5 + .42 * a + .06 * tb + .02 * g, 7)
    fio = ruido(20, 250, ey=.12, q=.3); fv = (V * 7 + .05 * ruido(3, 20)) % 1; salvar(p, 'palha', (1 - fv) * .9 + .16 * fio, .66 + .22 * (1 - fv) + .07 * fio + .03 * m, 4)
    v = V * 9; l = np.floor(v).astype(int) % 9; d = np.minimum(v % 1, 1 - v % 1); H = np.clip(d / .07, 0, 1); veio = ruido(4, 120, ex=.0 + 9, q=.5) * .0 + np.take_along_axis(ruido(6, 160, ey=.1, ex=1, q=.4).T, np.tile(np.arange(N), (N, 1)), 1)
    salvar(p, 'madeira', H + .09 * veio, .52 + .3 * H + .06 * veio + .05 * rg.normal(size=9)[l], 4)
    e = ruido(1, 9); est = np.sin(V * 2 * np.pi * 9 + e * 1.5 + np.sin(U * 2 * np.pi) * .8); cr = 1 - np.abs(ruido(3, 60, q=1.3)); r = .5 * est + .7 * cr + .35 * ruido(10, 160, q=1.) ; r = (r - r.min()) / np.ptp(r); salvar(p, 'rocha', r * 2.2, .42 + .6 * r + .05 * m, 5)
    gr = ruido(12, 240, q=.55); mm = ruido(2, 14); salvar(p, 'relva', gr * .35 + mm * .25, np.stack([.8 + .07 * gr + .045 * mm, .8 + .07 * gr + .035 * mm, .78 + .06 * gr + .02 * mm], -1), 3)
    H, T = blocos(11, 9, var=.45, junta=.13, irreg=.16, desl=.37); salvar(p, 'calcamento', H * .7 + .06 * T + .06 * g, .55 + .32 * H + .05 * T + .025 * g + .03 * m, 4)
    esc = ruido(1, 40, ey=.3, q=1.1); salvar(p, 'reboco', .12 * ruido(6, 120, q=.8), .85 + .035 * esc + .02 * m + .012 * g, 3)


if __name__ == '__main__':
    p = os.path.abspath(sys.argv[sys.argv.index('--') + 1]); os.makedirs(p, exist_ok=True); gerar(p); print('texturas em', p)
