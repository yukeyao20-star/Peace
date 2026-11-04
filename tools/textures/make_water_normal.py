"""生成可平铺的水面法线贴图（512x512）。

用整数频率正弦波 + 周期噪声叠加高度场，再按周期差分求梯度 → 切线空间法线。
输出：project/assets/textures/water_normal.png
"""
import os
import numpy as np
from PIL import Image

S = 512
rng = np.random.default_rng(20261104)

yy, xx = np.mgrid[0:S, 0:S]
u = xx / S * 2.0 * np.pi
v = yy / S * 2.0 * np.pi

h = np.zeros((S, S), dtype=np.float64)

# 方向性波列（整数频率 → 无缝平铺）
# 多方向、宽频带的正弦波列：方向尽量打散，避免出现"斜条纹"的布纹感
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
    h += amp * np.sin(freq * (dx * u + dy * v) + ph)

# 周期噪声：小网格 FFT 零填充上采样，天然环绕
def periodic_noise(grid_n, sigma_scale):
    small = rng.normal(size=(grid_n, grid_n))
    F = np.fft.fft2(small)
    big = np.zeros((S, S), dtype=complex)
    half = grid_n // 2
    big[:half, :half] = F[:half, :half]
    big[:half, -half:] = F[:half, -half:]
    big[-half:, :half] = F[-half:, :half]
    big[-half:, -half:] = F[-half:, -half:]
    n = np.real(np.fft.ifft2(big)) * (S / grid_n) ** 2
    return n

h += periodic_noise(24, 1.0) * 0.42
h += periodic_noise(96, 1.0) * 0.18

# 周期差分 → 梯度
dhdx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
dhdy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5

strength = 4.0
nx = -dhdx * strength
ny = -dhdy * strength
nz = np.ones_like(nx)
ln = np.sqrt(nx * nx + ny * ny + nz * nz)
nx /= ln
ny /= ln
nz /= ln

rgb = np.stack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, nz * 0.5 + 0.5], axis=-1)
img = Image.fromarray((np.clip(rgb, 0.0, 1.0) * 255).astype(np.uint8), 'RGB')
out = os.path.join(os.path.dirname(__file__), '..', '..', 'project', 'assets', 'textures', 'water_normal.png')
os.makedirs(os.path.dirname(out), exist_ok=True)
img.save(out, optimize=True)
print('WROTE', os.path.abspath(out), os.path.getsize(out))
