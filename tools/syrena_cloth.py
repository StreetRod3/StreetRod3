"""The Syrena Sport's fabrics and coatings as textures, for tools/syrena_to_glb.py: carpet,
artificial suede, a perforated vinyl headliner and sprayed undercoat.

Each is drawn from numbers and a fixed seed, repeats without a seam, and averages the color
its material has in the MATERIALS there, so a color is changed in one place. The color
picture's alpha is 0: the game's paint shader (car_paint_mask.gdshader) paints what is not.
"""
import numpy as np

PX = 512
# material: (what it is drawn as, meters across one repeat)
CLOTHS = {
    'carpet': ('pile', 0.17),
    'suede_black': ('suede', 0.20),
    'suede_grey': ('suede', 0.20),
    'headliner': ('perforated', 0.192),
    'undercoat': ('sprayed', 0.24),
}


def noise(rng, low, high):
    """Soft noise that repeats, about -2 to 2, its blobs between low and high to a side."""
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(PX) * PX, np.fft.fftfreq(PX) * PX))
    band = np.exp(-(f / high) ** 4) * (1 - np.exp(-(f / low) ** 4))
    n = np.fft.ifft2(np.fft.fft2(rng.standard_normal((PX, PX))) * band).real
    return n / n.std()


def lumps(rng, across, jitter=0.45):
    """The nearest of `across` x `across` scattered points to each pixel: how far, in the
    points' spacing, and which."""
    at = (np.stack(np.meshgrid(np.arange(across), np.arange(across), indexing='ij'), -1) + 0.5
          + rng.uniform(-jitter, jitter, (across, across, 2)))
    y, x = np.meshgrid(*[(np.arange(PX) + 0.5) * across / PX] * 2, indexing='ij')
    cy, cx = np.floor(y).astype(int), np.floor(x).astype(int)
    far, which = np.full((PX, PX), 9.0), np.zeros((PX, PX), int)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            j, i = cy + dy, cx + dx
            p = at[j % across, i % across] + np.stack([j - j % across, i - i % across], -1)
            d = np.hypot(p[..., 0] - y, p[..., 1] - x)
            nearer = d < far
            far[nearer], which[nearer] = d[nearer], ((j % across) * across + i % across)[nearer]
    return far, which


def pile(rng):
    """Tufts of cut pile about 3 mm apart, some standing higher, darker down between them."""
    far, which = lumps(rng, 56)
    tall = rng.uniform(0.75, 1.1, 56 * 56)[which]
    height = tall * np.clip(1 - (far / 0.78) ** 2, 0, 1) + 0.10 * noise(rng, 60, 150)
    shade = 0.45 + 0.65 * np.clip(height, 0, 1.1) + 0.10 * rng.standard_normal(56 * 56)[which] + 0.05 * noise(rng, 2, 7)
    return height * 0.0011, shade


def suede(rng):
    """A short nap: fine grain, lying a little different ways in soft patches."""
    grain, patches = noise(rng, 40, 130), noise(rng, 2, 7)
    return 0.000045 * grain, 1 + 0.085 * grain + 0.025 * patches


def perforated(rng):
    """Vinyl with a leather grain and a 1.2 mm hole every 6 mm each way."""
    far, _ = lumps(rng, 72)
    n = 32
    y, x = np.meshgrid(*[((np.arange(PX) + 0.5) * n / PX) % 1 - 0.5] * 2, indexing='ij')
    hole = np.clip((np.hypot(x, y) - 0.085) / 0.05, 0, 1)
    return 0.00016 * hole - 0.00007 * far, (0.25 + 0.75 * hole) * (1.03 - 0.06 * far)


def sprayed(rng):
    """Rubbery droplets run together, 3 to 8 mm."""
    a, b = lumps(rng, 34)[0], lumps(rng, 62)[0]
    height = np.maximum(np.clip(1 - (a / 0.62) ** 2, 0, 1), 0.6 * np.clip(1 - (b / 0.6) ** 2, 0, 1)) + 0.08 * noise(rng, 20, 90)
    return 0.0011 * height, 0.78 + 0.35 * np.clip(height, 0, 1.2) + 0.06 * noise(rng, 2, 8)


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


def pictures(material, color):
    """The color picture and the normal map of a material in `color` (linear), as images."""
    from PIL import Image
    drawn, across = CLOTHS[material]
    height, shade = globals()[drawn](np.random.default_rng(sum(map(ord, drawn))))
    shade = np.maximum(shade, 0.05)
    rgb = srgb((shade / shade.mean())[..., None] * color)
    rgba = np.dstack([rgb, np.zeros((PX, PX))])
    # Up the picture is +V, as glTF's normal maps have it.
    step = across / PX * 2
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / step
    dy = (np.roll(height, 1, 0) - np.roll(height, -1, 0)) / step
    n = np.dstack([-dx, -dy, np.ones((PX, PX))])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return (Image.fromarray(np.uint8(np.round(rgba * 255)), 'RGBA'),
            Image.fromarray(np.uint8(np.round((n + 1) * 127.5)), 'RGB'))


def lay(material, tris):
    """Where each corner lies on the picture: seen straight on, along whichever of the car's
    axes its triangle faces most, so the cloth is the same size everywhere."""
    face = np.abs(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]))
    along = face.argmax(1)
    u, v = np.array([2, 0, 0])[along], np.array([1, 2, 1])[along]
    rows = np.arange(len(tris))[:, None]
    corners = np.arange(3)[None]
    return np.stack([tris[rows, corners, u[:, None]], -tris[rows, corners, v[:, None]]], -1).reshape(-1, 2) / CLOTHS[material][1]
