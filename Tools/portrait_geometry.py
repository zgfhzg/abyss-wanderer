"""Anatomical face geometry and portrait correspondence for the wanderers."""
import json
from pathlib import Path

import bpy
import numpy as np

OVAL = (10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,
        152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109)
REGIONS = ((340, 99, 468, 239), (1059, 110, 1203, 267))
SKIN = ((145, 108, 92), (166, 130, 121))
SIZE = 512


def reference(root):
    folder = root / 'Models' / 'FaceReference'
    vertices, polygons = [], []
    for line in (folder / 'canonical.obj').read_text().splitlines():
        fields = line.split()
        if fields[:1] == ['v']:
            vertices.append(tuple(map(float, fields[1:4])))
        elif fields[:1] == ['f']:
            polygons.append(tuple(int(field.split('/')[0]) - 1 for field in fields[1:]))
    return vertices, polygons, json.loads((folder / 'wanderers.json').read_text())


def geometry(vertices, female):
    points = []
    for x, y, z in vertices:
        # Preserve the eye sockets, cheeks, nose and lips from the anatomical
        # surface while matching the scale and proportions of each character.
        width = .0135 if female else .0146
        jaw = 1 if not female else .82 + .18 * min(1, max(0, (y + 9.4) / 8))
        head_y = 1.588 + (y + 9.403378) * (.01255 if female else .01283)
        depth = .047 + z * (.0141 if female else .0151)
        points.append((x * width * jaw, head_y, depth))
    return points


def uv(female, point):
    x0, y0, x1, y1 = REGIONS[female]
    x = min(1, max(0, (point[0] - x0) / (x1 - x0))) * (SIZE-1) + .5
    y = min(1, max(0, (y1 - point[1]) / (y1 - y0))) * (SIZE-1) + .5
    return ((female * SIZE + x) / (SIZE * 2), y / SIZE)


def soft_edge(xs, ys, contour):
    inside = np.zeros_like(xs, dtype=bool)
    distance = np.full_like(xs, 1e6, dtype=float)
    for a, b in zip(contour, np.roll(contour, -1, axis=0)):
        dx, dy = b - a
        if abs(dy) > 1e-6:
            inside ^= ((a[1] > ys) != (b[1] > ys)) & (xs < a[0] + (ys - a[1]) * dx / dy)
        t = np.clip(((xs - a[0]) * dx + (ys - a[1]) * dy) / (dx*dx + dy*dy), 0, 1)
        distance = np.minimum(distance, np.hypot(xs - a[0] - dx*t, ys - a[1] - dy*t))
    ramp = np.clip(distance / 12, 0, 1)
    return np.where(inside, ramp * ramp * (3 - 2 * ramp), 0)[..., None]


def atlas(source, destination, features):
    previous = bpy.data.images.get('WandererFaces')
    if previous is not None:
        bpy.data.images.remove(previous)
    original = bpy.data.images.load(str(source), check_existing=True)
    width, height = original.size
    data = np.empty(width * height * 4, dtype=np.float32)
    original.pixels.foreach_get(data)
    data = data.reshape(height, width, 4)[::-1, :, :3]
    output = np.ones((SIZE, SIZE*2, 4), dtype=np.float32)
    for female, (x0, y0, x1, y1) in enumerate(REGIONS):
        xs, ys = np.meshgrid(np.linspace(x0, x1, SIZE), np.linspace(y1, y0, SIZE))
        x, y = xs.astype(int), ys.astype(int)
        dx, dy = (xs - x)[..., None], (ys - y)[..., None]
        rgb = ((data[y, x] * (1-dx) + data[y, x+1] * dx) * (1-dy)
               + (data[y+1, x] * (1-dx) + data[y+1, x+1] * dx) * dy)
        weight = soft_edge(xs, ys, np.asarray(features[female])[list(OVAL)])
        skin = np.asarray(SKIN[female]) / 255
        # Keep eyes, lips and other fine details while lifting baked shadows.
        relief = np.zeros_like(xs)
        for a, b in ((33, 133), (362, 263)):
            xa, ya = features[female][a][:2]
            xb, yb = features[female][b][:2]
            cx, cy = (xa+xb)/2, (ya+yb)/2
            relief += .075 * np.exp(-((xs-cx)/(abs(xb-xa)*.74))**2 - ((ys-cy)/9)**2)
        pigment = np.clip(rgb * .91 + .065 + relief[...,None], 0, 1)
        output[:, female*SIZE:(female+1)*SIZE, :3] = skin + (pigment - skin)*weight
    image = bpy.data.images.new('WandererFaces', width=SIZE*2, height=SIZE, alpha=False)
    image.pixels.foreach_set(output.ravel())
    image.filepath_raw = str(destination)
    image.file_format = 'PNG'
    image.save()
    image.pack()
    return image
