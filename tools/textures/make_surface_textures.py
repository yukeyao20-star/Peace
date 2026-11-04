"""生成木屋/石桥用的可平铺贴图（albedo + normal），512x512。

输出到 project/assets/textures/：
  wood_planks.png / wood_planks_normal.png
  stone_blocks.png / stone_blocks_normal.png
  roof_shingles.png / roof_shingles_normal.png
"""
import os
import numpy as np
from PIL import Image

S = 512
rng = np.random.default_rng(20261104)
OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'project', 'assets', 'textures')
os.makedirs(OUT, exist_ok=True)

yy, xx = np.mgrid[0:S, 0:S]
u = xx / S
v = yy / S



def periodic_noise(grid_n, amp=1.0):
    small = rng.normal(size=(grid_n, grid_n))
    F = np.fft.fft2(small)
    big = np.zeros((S, S), dtype=complex)
    half = grid_n // 2
    big[:half, :half] = F[:half, :half]
    big[:half, -half:] = F[:half, -half:]
    big[-half:, :half] = F[-half:, :half]
    big[-half:, -half:] = F[-half:, -half:]
    return np.real(np.fft.ifft2(big)) * (S / grid_n) ** 2 * amp

def normal_from_height(h, strength=2.2):
    dhdx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    dhdy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5
    nx = -dhdx * strength
    ny = -dhdy * strength
    nz = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([nx / ln, ny / ln, nz / ln], axis=-1)


def save(name, rgb, nrm=None):
    img = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8), 'RGB')
    p = os.path.join(OUT, name + '.png')
    img.save(p, optimize=True)
    print('WROTE', p, os.path.getsize(p))
    if nrm is not None:
        n = (nrm * 0.5 + 0.5)
        img2 = Image.fromarray((np.clip(n, 0, 1) * 255).astype(np.uint8), 'RGB')
        p2 = os.path.join(OUT, name + '_normal.png')
        img2.save(p2, optimize=True)
        print('WROTE', p2, os.path.getsize(p2))


# ---------------- 木板（竖向板条） ----------------
planks = 6
px = u * planks
plank_id = np.floor(px).astype(int) % planks
local = px - np.floor(px)
seam = (local < 0.012) | (local > 0.988)
tints = np.array([[0.52, 0.36, 0.21], [0.47, 0.32, 0.18], [0.58, 0.41, 0.24],
                  [0.50, 0.34, 0.19], [0.55, 0.39, 0.23], [0.45, 0.30, 0.17]])
base = tints[plank_id]
grain = (np.sin(u * 62.0 + np.sin(v * 2.2 + plank_id * 1.7) * 2.4) * 0.5 + 0.5)
fine = (np.sin(u * 240.0 + v * 7.0) * 0.5 + 0.5)
f = 0.86 + 0.10 * grain + 0.04 * fine
rgb = base * f[..., None]
# 节疤
for _ in range(8):
    kx, ky = rng.random(), rng.random()
    r = 0.010 + rng.random() * 0.010
    d = np.sqrt((u - kx) ** 2 + (v - ky) ** 2)
    soft = np.clip(1.0 - d / r, 0.0, 1.0) ** 2
    rgb *= (1.0 - 0.45 * soft)[..., None]
    ring = np.clip(1.0 - np.abs(d - r * 0.8) / (r * 0.18), 0.0, 1.0)
    rgb *= (1.0 - 0.25 * ring)[..., None]
# 板缝 + 倒角高光
rgb[seam] *= 0.35
h = np.ones((S, S)) * 0.55 + grain * 0.10 + fine * 0.03
h[seam] = 0.05
# 缝两侧略高（倒角）
edge = ((local < 0.03) & (local >= 0.012)) | ((local > 0.97) & (local <= 0.988))
h[edge] += 0.18
save('wood_planks', rgb, normal_from_height(h, 2.0))

# ---------------- 石砌墙（错缝石块） ----------------
rows = 5
cols = 4
ry = v * rows
row_id = np.floor(ry).astype(int) % rows
offset = (row_id % 2) * 0.5
cx = u * cols + offset
col_id = np.floor(cx).astype(int) % cols
lx = cx - np.floor(cx)
ly = ry - np.floor(ry)
mortar = (lx < 0.035) | (lx > 0.965) | (ly < 0.06) | (ly > 0.94)
stone_tints = np.array([[0.56, 0.55, 0.51], [0.49, 0.48, 0.44], [0.62, 0.60, 0.55],
                        [0.52, 0.52, 0.49], [0.58, 0.56, 0.50], [0.46, 0.46, 0.43]])
base = stone_tints[(row_id * cols + col_id) % len(stone_tints)]
noise = np.clip(0.5 + periodic_noise(24) * 0.18 + periodic_noise(72) * 0.08, 0.0, 1.0)
rgb = base * (0.86 + 0.16 * noise)[..., None]
rgb[mortar] = np.array([0.30, 0.29, 0.27])
# 石块边缘压暗
inner = np.clip(np.minimum(np.minimum(lx, 1 - lx), np.minimum(ly, 1 - ly)) / 0.12, 0, 1)
rgb *= (0.82 + 0.18 * inner)[..., None]
h = 0.65 + 0.15 * inner + 0.05 * noise
h[mortar] = 0.10
save('stone_blocks', rgb, normal_from_height(h, 2.6))

# ---------------- 屋顶瓦片（水平错缝） ----------------
rows = 7
ry = v * rows
row_id = np.floor(ry).astype(int) % rows
ly = ry - np.floor(ry)
shingles = 8
sx = u * shingles + (row_id % 2) * 0.5
lx = sx - np.floor(sx)
gap = (lx < 0.03) | (lx > 0.97) | (ly > 0.93)
tile = np.array([0.52, 0.25, 0.18])
var = (np.sin((row_id * 3 + np.floor(sx)) * 1.7) * 0.5 + 0.5)
base = tile[None, None, :] * (0.82 + 0.22 * var)[..., None]
rgb = base.copy()
# 瓦片弧形高光/阴影
curve = np.sin(np.clip(lx, 0, 1) * np.pi)
rgb *= (0.80 + 0.28 * curve)[..., None]
rgb[gap] *= 0.45
h = 0.45 + 0.45 * curve * (1.0 - ly)
h[gap] = 0.05
save('roof_shingles', rgb, normal_from_height(h, 2.4))


# ---------------- 树皮（竖向沟壑） ----------------
ridges = np.sin(u * 70.0 + np.sin(v * 3.0) * 3.0) * 0.5 + 0.5
fine = np.sin(u * 260.0 + v * 6.0) * 0.5 + 0.5
bark_base = np.array([0.30, 0.22, 0.15])
rgb = bark_base[None, None, :] * (0.72 + 0.35 * ridges + 0.10 * fine)[..., None]
dark_patch = np.clip(periodic_noise(18) * 0.35, -0.2, 0.2)
rgb *= (1.0 + dark_patch)[..., None]
h = 0.35 + 0.55 * ridges + 0.06 * fine
save('bark', rgb, normal_from_height(h, 2.4))

# ---------------- 树叶（斑驳绿） ----------------
leaf_n = np.clip(0.5 + periodic_noise(20) * 0.22 + periodic_noise(48) * 0.14, 0.0, 1.0)
leaf_dark = np.array([0.13, 0.28, 0.12])
leaf_light = np.array([0.32, 0.52, 0.22])
rgb = leaf_dark[None, None, :] * (1.0 - leaf_n[..., None]) + leaf_light[None, None, :] * leaf_n[..., None]
speck = (np.sin(u * 320.0 + v * 90.0) * 0.5 + 0.5)
rgb *= (0.9 + 0.16 * speck)[..., None]
save('leaves', rgb)


# ---------------- 天然岩石（斑驳灰岩 + 裂纹） ----------------
rock_n = np.clip(0.5 + periodic_noise(10) * 0.13 + periodic_noise(34) * 0.06, 0.0, 1.0)
rock_base = np.array([0.46, 0.45, 0.43])
rgb = rock_base[None, None, :] * (0.80 + 0.30 * rock_n[..., None])
# 极淡的苔藓灰绿，不做大片色块
moss = np.clip((periodic_noise(6) - 0.35) * 1.0, 0.0, 1.0) * 0.22
rgb = rgb * (1.0 - moss[..., None] * 0.4) + np.array([0.32, 0.40, 0.28])[None, None, :] * moss[..., None]
h = rock_n
save('rock_natural', rgb, normal_from_height(h, 2.0))
