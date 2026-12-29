"""Small finishing steps for flat art: python finish.py
Fades the cut edges of the portraits (run on fresh patrons.py output), and lifts each knight's glow map out of
its model as a grey mask so the weapon versions can burn in their own colours."""
import io, sys, zipfile, os
import numpy as np
from PIL import Image
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'HellKnight')
for src in sys.argv[1:]:
    im = np.asarray(Image.open(src).convert('RGBA')).astype(float)
    h, w = im.shape[:2]
    x, y = np.linspace(0, 1, w), np.linspace(0, 1, h)
    ease = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    im[..., 3] *= ease(x / .16) * ease((1 - x) / .16) * ease((1 - y) / .20)[:, None]
    Image.fromarray(im.astype('uint8')).save(f'{root}/Sprites/face_{os.path.basename(src)}', optimize=True)
for n in ('knight', 'knight_pike', 'knight_fists'):
    z = zipfile.ZipFile(f'{root}/Models3D/{n}.usdz')
    g = np.asarray(Image.open(io.BytesIO(z.read([f for f in z.namelist() if f.endswith('_glow.jpg')][0]))).convert('RGB')).astype(float).max(2)
    print(n, g.max(), g.shape)
    Image.fromarray(np.clip(g * 255 / max(1, g.max()), 0, 255).astype('uint8')).save(f'{root}/Sprites/glow_{n}.png', optimize=True)
