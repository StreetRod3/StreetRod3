#!/usr/bin/env python3
"""Convert Matej Ondra's VW Beetle into a car body GLB, with its rust and dirt left off.

    python3 -I tools/beetle_to_glb.py reference/cars/beetle/model.zip \
        assets/cars/vw-beetle-1967.glb

Source: "VW Beetle 1969" by Matej Ondra (mianted), CC-BY-4.0,
https://sketchfab.com/3d-models/vw-beetle-1969-3d166ec739cb440984cbcd17608675e0

The download is a COLLADA file with four 2048 px Substance Painter texture sets
(1001-1004, laid side by side in U). In its frame Y is up, the nose points along +Z, the
driver sits on +X and the unit is an inch.

The textures are a rusty, dirty car: rust and scratches on the cream paint and the chrome,
stains on the seats and glass, dust on the rubber, and rust pits in the normal maps. Nothing
is retouched. Every UV island is one material (the door cards' insets and the slots aside),
so each island is sorted by its typical color and metalness (classify) and then filled with
that material's clean color, roughness and metalness (LOOKS). The normal maps are flat on
the paint and the chrome apart from the pits, so those go flat, and stay only where they
hold real shape: cloth, carpet, stitching, tread, the floor pan and the edges of the slots.

What else it changes:

  * the body sits 0.45 degrees askew over its wheels and seats; it is turned level;
  * real size in meters, each axis on its own: a 1967 Beetle's 160.6 in long, 60.6 in wide
    over the fenders and 59.1 in from the ground to the roof (each within 3% of the model's
    own); the steering wheel is scaled evenly so it stays round;
  * the paint, the painted dash and door tops with it, as on the real car, is white with
    alpha 1, which car_paint_mask.gdshader multiplies by the car's paint; the rest alpha 0;
  * an ORM texture per set (R = AO, G = roughness, B = metallic) and a normal map;
  * the glass, mirrors and headlight lenses as materials of their own;
  * the wheels, tires and hubcaps are left out: the game mounts its own;
  * the bumpers, with their brackets, as `bumper_front` and `bumper_rear` nodes;
  * the engine lid, with its lamp, handle and plate, as an `engine_lid` node, and what fills
    the engine's place under it as an `underpan` node, for the hood screen to open and hide;
  * the wheel tubs squeezed out 12 cm on their inside faces to clear the engine;
  * the Georgia plates replaced by the game's 12 x 6 in ones, on a `plate` material;
  * the fender-top lamps and the upper part of the tail lamps as `indicator_*` nodes;
  * a working speedometer and gas gauge in place of the painted ones, and the steering
    wheel as its own `driving_wheel` node, its +Z down the column.

The GLB is laid out like the Impala's (tools/impala_to_glb.py): Y up, nose along +Z,
driver's side +X, centered on X and Z, the body's lowest point at Y = 0. The numbers the
.car file needs are printed at the end.
"""
import io
import math
import os
import sys
import xml.etree.ElementTree as ET
import zipfile

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
IN = 0.0254
LENGTH_M = 160.6 * IN
WIDTH_M = 60.6 * IN
HEIGHT_M = 59.1 * IN
SETS = ('1001', '1002', '1003', '1004')
SOURCE_TEXTURE = 2048
TEXTURE = 1024
IMAGES = 'model/textures/vw_beetle_1969_mo_%s_%s'

## The node with the seats, floor and dash (Object050, Object060) and the wheels are
## straight; the shell and the doors are turned by ROLL_DEG about ROLL_AT (x, y).
SHELL_NODES = {'Object049', 'Object052', 'Object055'}
ROLL_DEG = 0.45
ROLL_AT = (0.17, 20.0)

## Loose parts by their boxes, in the source's inches: (lowest corner, highest corner).
## A part is in the group if it lies wholly inside one of the group's boxes. MIDDLE is the
## car's middle: boxes marked with a leading 'both' are mirrored about it.
MIDDLE = 0.17
BOXES = {
    # Tires and rims, hubcaps. The brake drums (x 20-25) stay with the axles.
    'wheel': [('both', (22.0, 0.0, -48.0), (30.0, 28.0, -20.0)), ('both', (22.0, 0.0, 47.0), (30.0, 28.0, 76.0))],
    'plates': [('one', (-7.0, 13.0, 90.9), (7.5, 21.0, 92.0)), ('one', (-7.0, 24.0, -61.0), (7.5, 31.0, -56.0))],
    # Blade, overriders, rails and brackets.
    'bumper_front': [('one', (-29.0, 13.0, 80.0), (29.5, 26.0, 93.0))],
    'bumper_rear': [('one', (-29.0, 14.5, -69.0), (29.5, 23.5, -57.0)), ('both', (11.0, 13.0, -70.0), (16.0, 26.0, -65.0))],
    'driving_wheel': [('one', (4.0, 30.5, 28.5), (18.5, 43.5, 33.9))],
    'steering_rim': [('one', (4.0, 30.5, 28.5), (18.5, 43.5, 33.9))],
    'speedo_face': [('one', (9.4, 37.0, 35.0), (12.8, 40.4, 35.3))],
    # The dials' glass, the speedometer's needle and its cap, and the gas gauge's glass.
    'dials': [('one', (9.4, 37.0, 34.75), (12.8, 40.4, 35.3)), ('one', (7.3, 37.9, 34.7), (8.4, 39.6, 34.9))],
    'gas_glass': [('one', (7.3, 37.9, 34.7), (8.4, 39.6, 34.9))],
    'front_lamp': [('both', (21.0, 33.0, 59.0), (25.0, 36.5, 64.5))],
    'tail_lens': [('both', (19.0, 20.8, -56.6), (24.0, 28.4, -52.6))],
    'tail_bulb': [('both', (21.0, 22.0, -55.3), (22.2, 26.6, -53.0))],
    'axles': [('one', (-25.5, 9.5, 57.0), (26.0, 18.6, 70.3)), ('one', (-25.5, 9.5, -38.0), (26.0, 18.6, -29.0))],
    'radio': [('one', (-1.0, 37.9, 34.3), (2.4, 39.5, 35.1))],
    # The lid over the engine with its plate lamp and handle.
    'engine_lid': [('one', (-20.0, 14.0, -64.0), (20.6, 42.3, -43.6))],
    # What is in the way of a real engine: the flat pan under the whole car with the ends of
    # the tailpipes, the black sheet behind the louvers and the plain bar for a back axle.
    'underpan': [('one', (-27.5, 11.0, -71.5), (27.7, 15.0, 83.4)), ('one', (-15.5, 32.8, -53.9), (16.1, 45.4, -40.6)),
                 ('one', (-22.5, 12.5, -36.0), (22.8, 17.5, -29.5))],
}
## The wheel tubs reach in to the first of these, meters off the middle, where a real
## engine's valve covers and side carburetors are. Out to the second they are squeezed to clear them.
TUB_IN, TUB_CLEAR, TUB_OUT = 0.295, 0.42, 0.54
## Fewer faces than this and it isn't a rim: tells the steering wheel's rim from its horn ring.
RIM_FACES = 1200
## The tail lens's upper, turn signal part starts here (the lens is split there already).
TAIL_SPLIT = 23.4

## Clean finishes: sRGB color, roughness, metalness. None keeps the island's own texels.
LOOKS = {
    'paint': ((255, 255, 255), 0.30, 0.0),
    'chrome': ((214, 217, 219), 0.12, 1.0),
    'steel': ((92, 93, 96), 0.45, 0.7),
    'pan': ((58, 58, 60), 0.60, 0.0),
    'black': ((8, 8, 8), 0.90, 0.0),
    'rubber': ((38, 38, 40), 0.70, 0.0),
    'mat': ((46, 45, 45), 0.85, 0.0),
    'plastic': ((34, 34, 36), 0.35, 0.0),
    'ivory': ((222, 217, 203), 0.35, 0.0),
    'card': ((62, 60, 60), 0.60, 0.0),
    'seat': ((166, 157, 138), 0.90, 0.0),
    'liner': ((190, 186, 172), 0.95, 0.0),
    'carpet': ((96, 88, 76), 0.95, 0.0),
    'red': ((120, 6, 6), 0.15, 0.0),
    'amber': ((168, 78, 8), 0.15, 0.0),
    'keep': (None, 0.40, 0.0),
}
## Finishes whose normal map holds real shape.
RELIEF = {'pan', 'mat', 'seat', 'liner', 'carpet', 'keep'}
CLOTH = {'seat', 'liner', 'carpet'}
## The slots of the louvers and the dash grilles are where the opacity map is dark inside a
## painted island; the normal map's edges round them stay, this many texels out.
SLOT_OPACITY = 128
SLOT_RIM = 6
SLOT_LEAST = 1000
## The gas gauge painted on the dash (1001, px at 2048).
GAS_FACE = (690, 262, 737, 328)
## A door card inside a painted island: darker than this, its ragged edge closed up.
CARD_DARK = 150
CARD_LEAST = 20000
CARD_EDGE = 5
## An island smaller than this (px) that looks like cloth is the horn button or dash trim.
CLOTH_LEAST = 2500

GLASS_COLOR = [0.9, 0.93, 0.95, 0.18]
PLATE_IMAGE = os.path.join(ROOT, 'assets', 'cars', 'plate-blank.png')
## The plates stand this far off the model's own faces, which go.
PLATE_LIFT = 0.002

## The speedometer: a VDO dial for a 1967 US Beetle, over SWEEP degrees for TOP mph.
SPEEDO_SWEEP = 240.0
SPEEDO_TOP = 90
DIAL_TEXTURE = 512
IVORY = (232, 228, 205)
FACE = (16, 16, 17)
FACE_LIFT = 0.0006
NEEDLE_LIFT = 0.0012
FACE_SHARE = 0.985


# --- Reading the download --------------------------------------------------------------

def read_dae(data):
    """Every mesh's triangle corners in the scene's space: a list of (node, texture set,
    positions, normals, uvs)."""
    ns = {'c': 'http://www.collada.org/2005/11/COLLADASchema'}
    root = ET.fromstring(data)
    meshes = {}
    for geometry in root.iterfind('.//c:geometry', ns):
        mesh = geometry.find('c:mesh', ns)
        sources = {}
        for s in mesh.findall('c:source', ns):
            stride = int(s.find('.//c:accessor', ns).get('stride', '1'))
            sources[s.get('id')] = np.array(s.find('c:float_array', ns).text.split(), float).reshape(-1, stride)
        at = mesh.find('c:vertices/c:input', ns).get('source')[1:]
        faces = mesh.find('c:polylist', ns)
        inputs = {i.get('semantic'): (int(i.get('offset')), i.get('source')[1:]) for i in faces.findall('c:input', ns)}
        if set(faces.find('c:vcount', ns).text.split()) != {'3'}:
            raise SystemExit('expected triangles only')
        index = np.array(faces.find('c:p', ns).text.split(), int).reshape(-1, max(o for o, _ in inputs.values()) + 1)
        meshes[geometry.get('id')] = (sources[at][index[:, inputs['VERTEX'][0]]],
                                      sources[inputs['NORMAL'][1]][index[:, inputs['NORMAL'][0]]],
                                      sources[inputs['TEXCOORD'][1]][index[:, inputs['TEXCOORD'][0]]][:, :2])
    out = []
    for node in root.iterfind('.//c:visual_scene/c:node', ns):
        m = np.array(node.find('c:matrix', ns).text.split(), float).reshape(4, 4)
        for use in node.findall('c:instance_geometry', ns):
            pos, nrm, uv = meshes[use.get('url')[1:]]
            texture_set = use.find('.//c:instance_material', ns).get('target')[-4:]
            out.append((node.get('id'), texture_set, pos @ m[:3, :3].T + m[:3, 3],
                        nrm @ np.linalg.inv(m[:3, :3]), uv - [SETS.index(texture_set), 0.0]))
    return out


def joined(keys):
    """Connected groups of triangles whose corners share a key: a label per triangle."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    _, corner = np.unique(keys, axis=0, return_inverse=True)
    t = corner.reshape(-1, 3)
    e = np.concatenate([t[:, :2], t[:, 1:]])
    n = t.max() + 1
    _, label = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)
    return np.unique(label[t[:, 0]], return_inverse=True)[1].ravel()


class Model:
    """The triangles (n, 3, ...) with, for each, its texture set, loose part and UV island."""

    def __init__(self, meshes):
        self.pos = np.concatenate([m[2] for m in meshes]).reshape(-1, 3, 3)
        self.nrm = np.concatenate([m[3] for m in meshes]).reshape(-1, 3, 3)
        self.uv = np.concatenate([m[4] for m in meshes]).reshape(-1, 3, 2)
        count = [len(m[2]) // 3 for m in meshes]
        self.set = np.repeat([SETS.index(m[1]) for m in meshes], count)
        self.shell = np.repeat([m[0] in SHELL_NODES for m in meshes], count)
        self.part = joined(np.round(self.pos.reshape(-1, 3), 2))
        self.island = joined(np.column_stack([np.repeat(self.part, 3), np.repeat(self.set, 3),
                                              np.round(self.uv.reshape(-1, 2) * 20000)]))
        self.lo, self.hi = self.bounds(self.part)
        self.island_lo, self.island_hi = self.bounds(self.island)

    def bounds(self, label):
        lo = np.full((label.max() + 1, 3), np.inf)
        hi = np.full((label.max() + 1, 3), -np.inf)
        np.minimum.at(lo, label, self.pos.min(1))
        np.maximum.at(hi, label, self.pos.max(1))
        return lo, hi

    def group(self, name):
        """True for the triangles of the parts inside one of the group's boxes."""
        found = np.zeros(len(self.lo), bool)
        for sides, lo, hi in BOXES[name]:
            spans = [(lo[0], hi[0])] if sides == 'one' else [(lo[0] + MIDDLE, hi[0] + MIDDLE),
                                                            (MIDDLE - hi[0], MIDDLE - lo[0])]
            for x0, x1 in spans:
                found |= ((self.lo >= (x0, lo[1], lo[2])) & (self.hi <= (x1, hi[1], hi[2]))).all(1)
        return found[self.part]


# --- Cleaning the textures -------------------------------------------------------------

def classify(rgb, metal, rough, opacity):
    """An island's material from its typical texel."""
    r, g, b = rgb
    light = (int(r) + g + b) / 3
    warm = int(r) - b
    if opacity < 30:
        return 'glass'
    if opacity < 128:
        return 'lens'
    if rough < 25:
        return 'mirror'
    if metal > 45 or (metal >= 15 and warm > 40):
        return 'chrome'
    if b > 205 and warm < 14:
        return 'ivory'
    if light > 172 or warm > 45 and light > 160:
        return 'paint'
    if 150 < light and warm < 8:
        return 'black'   # the plates behind the dash's slots
    if warm > 28:
        return 'mat'     # the running boards' rubber, under its rust
    if warm >= 10 and light > 90:
        return 'cloth'
    return 'rubber'


def cloth_kind(lo, hi):
    """Which cloth an island is, by where it lies in the car."""
    if hi[1] > 54:
        return 'liner'
    if lo[2] > 5 and lo[1] < 14 and hi[2] > 45:
        return 'carpet'
    if hi[2] < -11 and lo[2] < -40:
        return 'carpet'
    return 'seat'


def clean_set(model, index, archive, looks_of):
    """One texture set, cleaned: (RGBA, ORM, normal) arrays at SOURCE_TEXTURE px.
    `looks_of` is filled in with each island's finish."""
    from PIL import Image, ImageDraw
    from scipy import ndimage
    size = SOURCE_TEXTURE
    name = SETS[index]

    def read(kind, mode):
        return np.asarray(Image.open(io.BytesIO(archive.read(IMAGES % (name, kind)))).convert(mode))

    color, normal = read('albedo.jpg', 'RGB'), read('normal.png', 'RGB')
    metal, rough = read('metallic.jpg', 'L'), read('roughness.jpg', 'L')
    opacity, ao = read('opacity.jpg', 'L'), read('AO.jpg', 'L')

    faces = np.nonzero(model.set == index)[0]
    im = Image.new('I', (size, size), 0)
    draw = ImageDraw.Draw(im)
    for i, tri in zip(model.island[faces], model.uv[faces]):
        draw.polygon([(x * size, (1 - y) * size) for x, y in tri], fill=int(i) + 1)
    ids = np.asarray(im) - 1

    out = np.zeros((size, size, 4), np.uint8)
    orm = np.zeros((size, size, 3), np.uint8)
    flat = np.array([128, 128, 255], np.uint8)
    bumps = np.zeros((size, size, 3), np.uint8) + flat
    boxes = ndimage.find_objects(ids + 1)
    axles, radio, lamp, tail, bulb = (model.group(g) for g in ('axles', 'radio', 'front_lamp', 'tail_lens', 'tail_bulb'))
    for i in np.unique(model.island[faces]):
        first = np.nonzero(model.island == i)[0][0]
        part = model.part[first]
        lo, hi = model.lo[part], model.hi[part]
        box = boxes[i] if i < len(boxes) else None
        if box is None:
            looks_of[i] = 'rubber'
            continue
        here = ids[box] == i
        rgb = color[box][here]
        look = classify(np.median(rgb, 0).astype(int), np.median(metal[box][here]),
                        np.median(rough[box][here]), np.median(opacity[box][here]))
        if tail[first]:
            look = 'red'
        elif lamp[first] and look != 'chrome':
            look = 'amber'
        elif bulb[first]:
            look = 'chrome'
        elif radio[first] and look == 'rubber':
            look = 'keep'
        elif axles[first]:
            look = 'steel'
        elif look == 'chrome' and hi[2] - lo[2] > 140:
            look = 'pan'
        elif look == 'cloth' and here.sum() < CLOTH_LEAST:
            look = 'plastic' if model.group('driving_wheel')[first] else 'chrome'
        elif look == 'cloth':
            look = cloth_kind(model.island_lo[i], model.island_hi[i])
        elif look == 'rubber' and hi[2] < -40 and lo[2] < -53 and hi[1] > 40 and hi[0] - lo[0] > 25:
            look = 'black'       # the tin behind the engine lid's louvers
        elif look == 'rubber' and hi[1] < 17 and hi[2] - lo[2] > 60:
            look = 'mat'         # the floor mats
        elif look == 'rubber' and lo[2] > 28 and hi[2] < 35.7 and lo[1] > 30:
            look = 'plastic'     # the steering wheel and the dash's switches
        looks_of[i] = look
        if look in ('glass', 'lens', 'mirror'):
            if look == 'lens':
                bumps[box][here] = normal[box][here]
            out[box][here] = (255, 255, 255, 0)
            orm[box][here] = (255, 60, 0)
            continue

        def fill(where, finish):
            shade, roughness, metalness = LOOKS[finish]
            texels = out[box]
            texels[where] = (*(shade or (0, 0, 0)), 255 if finish == 'paint' else 0)
            if shade is None:
                texels[where, :3] = color[box][where]
            orm[box][where] = (0, round(roughness * 255), round(metalness * 255))
            if finish in RELIEF:
                bumps[box][where] = normal[box][where]

        fill(here, look)
        if look in ('paint', 'cloth', 'seat', 'liner', 'carpet') and name == '1001':
            # A door's painted inside with its card.
            dark = here & (color[box].mean(2) < CARD_DARK)
            share = dark.sum() / here.sum()
            if 0.3 < share < 0.7 and here.sum() > 100000 and (hi[0] < -15 or lo[0] > 15):
                fill(here, 'paint')
                bumps[box][here] = flat
                looks_of[i] = 'paint'
                dark = ndimage.binary_opening(dark, iterations=6)
                label, n = ndimage.label(dark)
                sizes = ndimage.sum(dark, label, range(1, n + 1))
                cards = np.isin(label, np.nonzero(sizes > CARD_LEAST / 4)[0] + 1)
                # Its painted edge wanders; the card is cut square to the texture.
                rows, cols = np.nonzero(cards.sum(1) > 100)[0], np.nonzero(cards.sum(0) > 100)[0]
                square = np.zeros_like(here)
                square[rows[0] - CARD_EDGE:rows[-1] + CARD_EDGE, cols[0] - CARD_EDGE:cols[-1] + CARD_EDGE] = True
                fill(square & here, 'card')
                bumps[box][square & here] = normal[box][square & here]
        if look == 'paint':
            slots = here & (opacity[box] < SLOT_OPACITY)
            label, n = ndimage.label(slots)
            if n:
                sizes = ndimage.sum(slots, label, range(1, n + 1))
                slots = np.isin(label, np.nonzero(sizes > 25)[0] + 1)
            if slots.sum() > SLOT_LEAST:
                fill(slots, 'black')
                rim = ndimage.binary_dilation(slots, iterations=SLOT_RIM) & here
                bumps[box][rim] = normal[box][rim]
        if look == 'mat' and hi[1] < 14 and hi[2] - lo[2] < 60:
            # The running boards: the ribs run straight up the texture, the pits don't.
            rows = np.where(here[..., None], normal[box].astype(float), np.nan)
            with np.errstate(all='ignore'):
                ribs = np.nanmedian(rows, 0)
            ribs = np.where(np.isnan(ribs), flat, ribs)
            bumps[box][here] = np.broadcast_to(ribs, rows.shape)[here].astype(np.uint8)

    if name == '1001':
        x0, y0, x1, y1 = GAS_FACE
        out[y0:y1, x0:x1] = (*LOOKS['black'][0], 0)
        orm[y0:y1, x0:x1, 1] = 230
    # Occlusion as baked. Then every texel off the islands takes its nearest island's, so
    # nothing bleeds in at the seams.
    orm[..., 0] = ao
    nearest = ndimage.distance_transform_edt(ids < 0, return_distances=False, return_indices=True)
    out, orm, bumps = (a[nearest[0], nearest[1]] for a in (out, orm, bumps))
    return out, orm, bumps


def shrink(a, size):
    """Down to size px by averaging, each channel on its own."""
    step = a.shape[0] // size
    return a.reshape(size, step, size, step, -1).astype(np.float32).mean((1, 3)).round().astype(np.uint8)


# --- The gauges --------------------------------------------------------------------------

def speedo_png():
    from PIL import Image, ImageDraw
    from studebaker_dash import CHROME, _font, _png, _polar, _text
    s = DIAL_TEXTURE
    im = Image.new('RGB', (s, s), FACE)
    d = ImageDraw.Draw(im)
    c, r = (s / 2, s / 2), s * 0.46
    d.ellipse([2, 2, s - 3, s - 3], outline=CHROME, width=5)
    for mph in range(0, SPEEDO_TOP + 1, 5):
        deg = SPEEDO_SWEEP * (mph / SPEEDO_TOP - 0.5)
        major = mph % 10 == 0
        d.line([_polar(c, r - s * (0.075 if major else 0.04), deg), _polar(c, r, deg)], fill=IVORY,
               width=8 if major else 4)
        if major and mph:
            _text(d, _polar(c, r - s * 0.135, deg), str(mph), _font(44), IVORY)
    _text(d, (c[0], c[1] - s * 0.15), 'MPH', _font(28, True), IVORY)
    x0, y0, x1, y1 = c[0] - 78, c[1] + s * 0.17, c[0] + 78, c[1] + s * 0.17 + 38
    d.rectangle([x0, y0, x1, y1], fill=(4, 4, 4), outline=(90, 90, 92), width=2)
    for k, digit in enumerate('00000'):
        _text(d, (x0 + 16 + 31 * k, (y0 + y1) / 2), digit, _font(30, True), IVORY)
    return _png(im)


def gas_png(width, height):
    """The gas gauge's upright window: 1/1 at the top, 1/2, and R (reserve) at the bottom."""
    from PIL import Image, ImageDraw
    from studebaker_dash import _font, _png, _text
    w, h = 160, round(160 * height / width)
    im = Image.new('RGB', (w, h), FACE)
    d = ImageDraw.Draw(im)
    for share, label in ((0.0, '1/1'), (0.5, '1/2'), (1.0, 'R')):
        y = h * (GAS_MARGIN + (1 - 2 * GAS_MARGIN) * share)
        d.line([(w * 0.62, y), (w * 0.92, y)], fill=(214, 40, 28) if label == 'R' else IVORY, width=6)
        _text(d, (w * 0.33, y), label, _font(38, True), IVORY)
    for share in (0.25, 0.75):
        y = h * (GAS_MARGIN + (1 - 2 * GAS_MARGIN) * share)
        d.line([(w * 0.72, y), (w * 0.92, y)], fill=IVORY, width=4)
    return _png(im)


GAS_MARGIN = 0.16


def dial_plane(tris):
    """A flat piece's middle and the way into the dash (+Z)."""
    cross = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    if np.linalg.norm(cross.sum(0)) < 0.5 * np.linalg.norm(cross, axis=1).sum():
        cross = cross * np.sign(cross[:, 2:3])
    axis = cross.sum(0) / np.linalg.norm(cross.sum(0))
    axis = axis if axis[2] > 0 else -axis
    points = tris.reshape(-1, 3)
    middle = (points.min(0) + points.max(0)) / 2
    return middle + ((points - middle) @ axis).min() * axis, axis


def flat_quad(half_w, half_h, y):
    """A rectangle in a pod's X-Z plane facing the driver (-Y): corners, normals, UVs."""
    q = np.array([(-half_w, y, -half_h), (half_w, y, -half_h), (half_w, y, half_h), (-half_w, y, half_h)])
    uv = np.array([(0, 1), (1, 1), (1, 0), (0, 0)], float)
    pick = [0, 1, 2, 0, 2, 3]
    return q[pick], np.tile([0.0, -1.0, 0.0], (6, 1)), uv[pick]


# --- Building ----------------------------------------------------------------------------

def plate_quad(tris, facing):
    """The game's 12 x 6 in plate over the model's own plate: corners, normals, UVs. It
    lies along the model's plate, level side to side."""
    cross = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    ahead = cross[cross[:, 2] * facing > 0].sum(0)
    ahead[0] = 0.0
    ahead /= np.linalg.norm(ahead)
    points = tris.reshape(-1, 3)
    middle = (points.min(0) + points.max(0)) / 2
    middle = middle + (((points - middle) @ ahead).max() + PLATE_LIFT) * ahead
    middle[0] = 0.0
    side = np.array([-1.0, 0.0, 0.0]) * -facing
    up = np.cross(ahead, side)
    hw, hh = 6.0 * IN, 3.0 * IN
    q = np.array([middle - side * hw - up * hh, middle + side * hw - up * hh,
                  middle + side * hw + up * hh, middle - side * hw + up * hh])
    uv = np.array([(0, 1), (1, 1), (1, 0), (0, 0)], float)
    pick = [0, 1, 2, 0, 2, 3]
    return q[pick], np.tile(ahead, (6, 1)), uv[pick], middle, ahead


def build(src, dst):
    from PIL import Image
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from impala_dash import face_mesh, pod_basis
    from studebaker_dash import _needle, quaternion
    from studebaker_to_glb import Gltf, png_bytes, ring_axis, share_corners

    archive = zipfile.ZipFile(src)
    model = Model(read_dae(archive.read('model/model.dae')))
    looks = {}
    textures = [clean_set(model, k, archive, looks) for k in range(len(SETS))]
    look = np.array([looks[i] for i in range(model.island.max() + 1)])[model.island]
    groups = {name: model.group(name) for name in BOXES}
    faces = np.bincount(model.part)[model.part]
    groups['steering_rim'] &= faces > RIM_FACES
    # The lid's handle is inside the bumper's box.
    groups['bumper_rear'] &= ~groups['engine_lid']

    # Level the shell on the wheels, then to real size.
    a = math.radians(ROLL_DEG)
    turn = np.array([[math.cos(a), -math.sin(a), 0.0], [math.sin(a), math.cos(a), 0.0], [0.0, 0.0, 1.0]])
    at = np.array([*ROLL_AT, 0.0])
    level = model.shell & ~groups['wheel']
    pos, nrm = model.pos.copy(), model.nrm.copy()
    pos[level] = (pos[level] - at) @ turn.T + at
    nrm[level] = nrm[level] @ turn.T

    kept = ~(groups['wheel'] | groups['plates'] | groups['dials'])
    # The fenders are the widest painted parts; the mirrors and handles stand out past them.
    fenders = kept & (look == 'paint')
    lo, hi = pos[kept].min((0, 1)), pos[kept].max((0, 1))
    x0, x1 = pos[fenders][..., 0].min(), pos[fenders][..., 0].max()
    ground = pos[groups['wheel']][..., 1].min()
    scale = np.array([WIDTH_M / (x1 - x0), HEIGHT_M / (hi[1] - ground), LENGTH_M / (hi[2] - lo[2])])
    origin = np.array([(x0 + x1) / 2, lo[1], (lo[2] + hi[2]) / 2])
    rim = pos[groups['steering_rim']]
    rim_mid = (rim.min((0, 1)) + rim.max((0, 1))) / 2
    steering = groups['driving_wheel']
    raw = pos.copy()
    pos = (pos - origin) * scale
    pos[steering] = (rim_mid - origin) * scale + (raw[steering] - rim_mid) * scale.mean()
    nrm = nrm / scale
    nrm /= np.maximum(np.linalg.norm(nrm, axis=-1, keepdims=True), 1e-12)

    # Wheel tubs: the inside faces of the back fenders' liners.
    tubs = (model.set == 3) & ~groups['underpan'] & (np.abs(pos[..., 0]).max(1) < 0.79) & (pos[..., 2].max(1) < -0.3) & \
        (np.bincount(model.part)[model.part] == np.bincount(model.part).max())
    off = np.abs(pos[tubs][..., 0])
    squeeze = (TUB_OUT - TUB_CLEAR) / (TUB_OUT - TUB_IN)
    inner = off < TUB_OUT
    pos[tubs, :, 0] = np.sign(pos[tubs][..., 0]) * np.where(inner, TUB_OUT - (TUB_OUT - off) * squeeze, off)
    lean = nrm[tubs]
    lean[..., 0] = np.where(inner, lean[..., 0] / squeeze, lean[..., 0])
    nrm[tubs] = lean / np.maximum(np.linalg.norm(lean, axis=-1, keepdims=True), 1e-12)

    out = Gltf()

    def image(png):
        out.images.append(png)
        out.textures.append(len(out.images) - 1)
        return {'index': len(out.textures) - 1}

    def material(**fields):
        out.materials.append(dict(fields, doubleSided=True))
        return len(out.materials) - 1

    set_material, normal_of = [], []
    for name, (color, orm, bumps) in zip(SETS, textures):
        base = image(png_bytes(Image.fromarray(shrink(color, TEXTURE), 'RGBA')))
        packed = image(png_bytes(Image.fromarray(shrink(orm, TEXTURE), 'RGB')))
        normal_of.append(image(png_bytes(Image.fromarray(shrink(bumps, TEXTURE), 'RGB'))))
        set_material.append(material(
            name=f'beetle_{name}', alphaMode='OPAQUE', occlusionTexture=packed, normalTexture=normal_of[-1],
            pbrMetallicRoughness={'baseColorTexture': base, 'metallicRoughnessTexture': packed,
                                  'metallicFactor': 1.0, 'roughnessFactor': 1.0}))
    special = {
        'glass': material(name='glass', alphaMode='BLEND', pbrMetallicRoughness={
            'baseColorFactor': GLASS_COLOR, 'metallicFactor': 0.0, 'roughnessFactor': 0.05}),
        'lens': material(name='lens', alphaMode='BLEND', normalTexture=normal_of[1], pbrMetallicRoughness={
            'baseColorFactor': [0.95, 0.97, 1.0, 0.3], 'metallicFactor': 0.0, 'roughnessFactor': 0.08}),
        'mirror': material(name='mirror', alphaMode='OPAQUE', pbrMetallicRoughness={
            'baseColorFactor': [0.85, 0.87, 0.88, 1.0], 'metallicFactor': 1.0, 'roughnessFactor': 0.03}),
    }
    with open(PLATE_IMAGE, 'rb') as f:
        plate = material(name='plate', alphaMode='OPAQUE', pbrMetallicRoughness={
            'baseColorTexture': image(f.read()), 'metallicFactor': 0.3, 'roughnessFactor': 0.45})

    def primitive(p, n, uv, mat):
        p, n, uv, index = share_corners(p.reshape(-1, 3).astype(np.float32), n.reshape(-1, 3).astype(np.float32),
                                        uv.reshape(-1, 2).astype(np.float32))
        return out.primitive(p, n, index, mat, uv)

    def primitives(where, frame=None):
        prims = []
        for mat, sel in [*((m, (model.set == k) & ~np.isin(look, list(special))) for k, m in enumerate(set_material)),
                         *((m, look == name) for name, m in special.items())]:
            sel = sel & where
            if not sel.any():
                continue
            p, n, uv = pos[sel], nrm[sel], model.uv[sel].copy()
            uv[..., 1] = 1.0 - uv[..., 1]
            if frame is not None:
                p, n = (p - frame[0]) @ frame[1], n @ frame[1]
            prims.append(primitive(p, n, uv, mat))
        return prims

    # The lamps that blink: the fender-top lenses and the upper part of the tail lenses.
    middle = pos.mean(1)
    split = (TAIL_SPLIT - origin[1]) * scale[1]
    whole = np.full(model.island.max() + 1, np.inf)
    np.minimum.at(whole, model.island, pos[..., 1].min(1))
    lamps = {}
    for side, x_side in (('left', middle[:, 0] > 0), ('right', middle[:, 0] < 0)):
        lamps[f'indicator_front_{side}'] = groups['front_lamp'] & (look == 'amber') & x_side
        lamps[f'indicator_rear_{side}'] = groups['tail_lens'] & (whole[model.island] > split) & x_side
    apart = steering.copy()
    for sel in (*lamps.values(), groups['bumper_front'], groups['bumper_rear'], groups['engine_lid'], groups['underpan']):
        apart |= sel

    plates = {}
    for end, facing in (('front', 1.0), ('rear', -1.0)):
        sel = groups['plates'] & (middle[:, 2] * facing > 0)
        plates[end] = plate_quad(pos[sel], facing)

    def plate_prim(end):
        p, n, uv, _, _ = plates[end]
        return primitive(p, n, uv, plate)

    name = os.path.splitext(os.path.basename(dst))[0]
    roots = [out.node(name, mesh=out.mesh(name, primitives(kept & ~apart)))]
    # The lid turns about its top edge (`hinge` in the car file). The rear plate is on it, and
    # the front one hangs on the bumper.
    lid = kept & groups['engine_lid']
    top = pos[lid].reshape(-1, 3)
    hinge = top[top[:, 1] > top[:, 1].max() - 0.01].mean(0) * (0.0, 1.0, 1.0)
    roots.append(out.node('engine_lid', mesh=out.mesh('engine_lid', primitives(lid) + [plate_prim('rear')])))
    roots.append(out.node('underpan', mesh=out.mesh('underpan', primitives(kept & groups['underpan']))))
    roots.append(out.node('bumper_front', mesh=out.mesh(
        'bumper_front', primitives(kept & groups['bumper_front']) + [plate_prim('front')])))
    roots.append(out.node('bumper_rear', mesh=out.mesh('bumper_rear', primitives(kept & groups['bumper_rear']))))
    for lamp, sel in lamps.items():
        roots.append(out.node(lamp, mesh=out.mesh(lamp, primitives(sel))))

    hub, axis = ring_axis(pos[groups['steering_rim']].reshape(-1, 3))
    across = np.array([1.0, 0.0, 0.0]) - axis[0] * axis
    across /= np.linalg.norm(across)
    wheel_basis = np.stack([across, np.cross(axis, across), axis], 1)
    wheel_mesh = out.mesh('driving_wheel_mesh', primitives(steering, (hub, wheel_basis)))
    roots.append(out.node('driving_wheel', translation=hub, rotation=quaternion(wheel_basis),
                          children=[out.node('driving_wheel_mesh', mesh=wheel_mesh)]))

    def face_material(name, png):
        face = image(png)
        return material(name=name, emissiveFactor=[0.55, 0.55, 0.5], emissiveTexture=face, pbrMetallicRoughness={
            'baseColorTexture': face, 'metallicFactor': 0.0, 'roughnessFactor': 0.45})

    needle_mat = material(name='dash_beetle_needle_mat', emissiveFactor=[0.5, 0.5, 0.45], pbrMetallicRoughness={
        'baseColorFactor': [0.95, 0.93, 0.85, 1.0], 'metallicFactor': 0.0, 'roughnessFactor': 0.4})

    def pod(name, center, basis, face, needle_name, needle, at=None):
        face_node = out.node(f'{name}_face', mesh=out.mesh(f'{name}_face', [primitive(*face)]))
        hand = out.node(needle_name, mesh=out.mesh(needle_name, [primitive(*needle, needle_mat)]), translation=at)
        roots.append(out.node(name, translation=center, rotation=quaternion(basis), children=[face_node, hand]))

    dial = pos[groups['speedo_face']]
    center, into = dial_plane(dial)
    basis = pod_basis(into)
    local = (dial.reshape(-1, 3) - center) @ basis
    radius = FACE_SHARE * (local[:, 0].max() - local[:, 0].min()) / 2
    ft, fn, fu = face_mesh(radius)
    tris, tn = _needle(0.8 * radius, 0.15 * radius, 0.035 * radius, -SPEEDO_SWEEP / 2, -FACE_LIFT - NEEDLE_LIFT)
    pod('dash_speedo_arch_%d_mph_%d_pod' % (SPEEDO_SWEEP, SPEEDO_TOP), center, basis,
        (ft, fn, fu, face_material('dash_beetle_speedo_mat', speedo_png())),
        'speedo_needle', (tris, tn, np.zeros((len(tris), 3, 2))))
    speedo_at = center

    # The gas gauge: the pod is turned so its -X, the way the game slides the needle toward
    # E, points down the window.
    window = pos[groups['gas_glass']]
    gas_at, into = dial_plane(window)
    upright = pod_basis(into)
    basis = np.stack([upright[:, 2], upright[:, 1], -upright[:, 0]], 1)
    local = (window.reshape(-1, 3) - gas_at) @ upright
    half_w = (local[:, 0].max() - local[:, 0].min()) / 2
    half_h = (local[:, 2].max() - local[:, 2].min()) / 2
    travel = 2 * half_h * (1 - 2 * GAS_MARGIN)
    q, qn, quv = flat_quad(half_w, half_h, -FACE_LIFT)
    to_pod = upright.T @ basis
    hand, hn, huv = flat_quad(half_w * 0.9, half_h * 0.035, 0.0)
    pod('dash_fuel_linear_%.4f_pod' % travel, gas_at, basis,
        (q @ to_pod, qn @ to_pod, quv, face_material('dash_beetle_gas_mat', gas_png(half_w, half_h))),
        'fuel_needle', (hand @ to_pod, hn @ to_pod, huv), at=[travel / 2, -FACE_LIFT - NEEDLE_LIFT, 0.0])
    out.write(dst, roots)

    # --- What the .car file needs ---
    size = (hi - lo) * scale
    print(f'{dst}: {kept.sum()} tris, {os.path.getsize(dst) / 1e6:.1f} MB, size {size.round(3)} m '
          f'({(size / IN).round(1)} in), scale to inches {(scale / IN).round(4)}')
    w = pos[groups['wheel']].reshape(-1, 3)
    centers = {}
    for end, sel in (('front', w[:, 2] > 0), ('rear', w[:, 2] < 0)):
        t = w[sel & (w[:, 0] > 0)]
        u = w[sel & (w[:, 0] < 0)]
        centers[end] = ((t.min(0) + t.max(0)) / 2, (u.min(0) + u.max(0)) / 2)
        print(f'{end} wheels: left {centers[end][0].round(3)}, right {centers[end][1].round(3)}, '
              f'tire {(t.max(0) - t.min(0)).round(3)}')
    print('wheelbase %.1f in, ground clearance %.3f m' % (
        (centers['front'][0][2] - centers['rear'][0][2]) / IN, -w[:, 1].min()))
    for end, (_, _, _, at, way) in plates.items():
        print(f'{end} plate {at.round(3)} facing {way.round(3)}')
    print('speedometer', speedo_at.round(3), 'radius %.4f' % radius, '| gas gauge', gas_at.round(3))
    print('steering wheel hub', hub.round(3), 'axis', axis.round(3))
    for lamp, sel in lamps.items():
        print(lamp, int(sel.sum()), 'tris', pos[sel].mean((0, 1)).round(3) if sel.any() else 'MISSING')
    for group in ('bumper_front', 'bumper_rear', 'engine_lid', 'underpan'):
        print(group, int((kept & groups[group]).sum()), 'tris in parts', np.unique(model.part[kept & groups[group]]).tolist())
    print('lid hinge', hinge.round(3), '| tubs', int(tubs.sum()), 'tris, in to %.3f m' % np.abs(pos[tubs][..., 0]).min())
    if '--looks' in sys.argv:
        for i, kind in sorted(looks.items(), key=lambda item: item[1]):
            print(kind, i, model.island_lo[i].round(1).tolist(), model.island_hi[i].round(1).tolist())


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
