"""生成两张可平铺的水面法线贴图（512x512）。

两张图用不同的随机种子与波向，着色器里交叉采样，避免同一图案在湖面上
出现明显的平铺重复。

输出：project/assets/textures/water_normal.png / water_normal2.png
"""
import os
import numpy as np
from PIL import Image

S = 512
OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'project', 'assets', 'textures')
os.makedirs(OUT, exist_ok=True)


def periodic_noise(rng, grid_n):
    small = rng.normal(size=(grid_n, grid_n))
    F = np.fft.fft2(small)
    big = np.zeros((S, S), dtype=complex)
    half = grid_n // 2
    big[:half, :half] = F[:half, :half]
    big[:half, -half:] = F[:half, -half:]
    big[-half:, :half] = F[-half:, :half]
    big[-half:, -half:] = F[-half:, -half:]
    return np.real(np.fft.ifft2(big)) * (S / grid_n) ** 2


def make(seed, name):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:S, 0:S]
    u = xx / S * 2.0 * np.pi
    v = yy / S * 2.0 * np.pi

    h = np.zeros((S, S), dtype=np.float64)
    waves = [
        (9, 0.94, 0.34, 0.50, 0.0),
        (12, -0.42, 0.91, 0.42, 1.3),
        (16, 0.71, -0.70, 0.36, 2.6),
        (21, 0.99, 0.12, 0.30, 4.1),
        (27, -0.20, 0.98, 0.25, 0.7),
        (34, 0.62, 0.78, 0.20, 3.3),
        (45, -0.85, 0.53, 0.15, 5.2),
        (58, 0.31, -0.95, 0.11, 1.9),
        (74, 0.90, 0.44, 0.08, 4.7),
        (96, -0.55, -0.84, 0.06, 2.2),
    ]
    for freq, dx, dy, amp, ph in waves:
        # 每张图旋转/抖动波向，图案互不相关
        a = rng.uniform(0.0, 6.283) * (0.25 if seed % 2 else 1.0)
        ca, sa = np.cos(a), np.sin(a)
        ddx, ddy = dx * ca - dy * sa, dx * sa + dy * ca
        h += amp * np.sin(freq * (ddx * u + ddy * v) + ph + rng.uniform(0, 6.283))

    h += periodic_noise(rng, 24) * 0.42
    h += periodic_noise(rng, 96) * 0.18

    dhdx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    dhdy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5
    strength = 4.0
    nx = -dhdx * strength
    ny = -dhdy * strength
    nz = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([nx / ln * 0.5 + 0.5, ny / ln * 0.5 + 0.5, nz / ln * 0.5 + 0.5], axis=-1)
    img = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8), 'RGB')
    p = os.path.join(OUT, name)
    img.save(p, optimize=True)
    print('WROTE', p, os.path.getsize(p))


make(20261104, 'water_normal.png')
make(77123, 'water_normal2.png')
