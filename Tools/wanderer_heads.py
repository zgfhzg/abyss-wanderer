"""Rebuild the two wanderer heads in Order.blend from the selection artwork.

Run from the repository root with Tools/order.py -- heads.
The artwork provides frontal color and landmarks. Side and rear forms are sculpted.
"""

from math import cos, exp, pi, sin, tau
from random import Random

import bmesh
import bpy
from mathutils import Vector

from portrait_geometry import OVAL, SKIN, atlas, geometry, reference, uv

EYES = (
    (33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246),
    (362,382,381,380,374,373,390,249,263,466,388,387,386,385,384,398),
)
LIPS = ((80,88),(81,178),(82,87),(13,14),(312,317),(311,402),(310,318))


def contains(polygon, x, y):
    hit = False
    for (ax, ay, _), (bx, by, _) in zip(polygon, polygon[1:] + polygon[:1]):
        if (ay > y) != (by > y) and x < ax + (bx-ax)*(y-ay)/(by-ay):
            hit = not hit
    return hit



# Height, head half-width, front depth, rear depth, and source-image row.
ASH = (
    (1.581, .039, .100, .044, 226),
    (1.608, .085, .118, .078, 214),
    (1.638, .108, .124, .102, 198),
    (1.656, .109, .124, .111, 189),
    (1.681, .115, .122, .122, 171),
    (1.710, .119, .125, .129, 145),
    (1.736, .114, .130, .131, 126),
    (1.772, .113, .121, .125, 103),
    (1.810, .107, .093, .122, 90),
    (1.853, .067, .047, .082, 76),
    (1.870, .006, .004, .008, 71),
)
FROST = (
    (1.581, .029, .095, .043, 246),
    (1.607, .060, .113, .069, 236),
    (1.638, .080, .122, .094, 219),
    (1.659, .091, .125, .107, 205),
    (1.682, .104, .126, .120, 186),
    (1.710, .108, .127, .129, 162),
    (1.736, .109, .130, .130, 144),
    (1.772, .109, .122, .128, 121),
    (1.810, .102, .096, .120, 106),
    (1.853, .066, .048, .077, 93),
    (1.868, .006, .005, .008, 87),
)


def interpolate(value, knots):
    for (a, *start), (b, *end) in zip(knots, knots[1:]):
        if value <= b:
            fraction = min(1, max(0, (value - a) / (b - a)))
            return tuple(x + (y - x) * fraction for x, y in zip(start, end))
    return knots[-1][1:]


def gaussian(value, center, radius):
    return exp(-((value - center) / radius) ** 2)


class Head:
    def __init__(self, mesh, vertex_color, uv_layer, material_index):
        self.mesh = mesh
        self.vertex_color = vertex_color
        self.uv_layer = uv_layer
        self.material_index = material_index
        self.vertices = []
        self.faces = []

    def rings(self, rows, close=False):
        rings = []
        for row in rows:
            ring = []
            for (x, y, z), (*rgb, tag) in row:
                vertex = self.mesh.verts.new((-x, -z, y))
                vertex[self.vertex_color] = (*[c / 255 for c in rgb], tag / 255)
                ring.append(vertex)
                self.vertices.append(vertex)
            rings.append(ring)
        for lower, upper in zip(rings, rings[1:]):
            for index, vertex in enumerate(lower):
                nxt = (index + 1) % len(lower)
                self.face((vertex, lower[nxt], upper[nxt], upper[index]))
        if close:
            self.face(rings[0][::-1])
            self.face(rings[-1])

    def face(self, vertices):
        face = self.mesh.faces.new(vertices)
        face.smooth = True
        face.material_index = self.material_index
        for loop in face.loops:
            loop[self.uv_layer].uv = (0, 0)
        self.faces.append(face)

    def eye(self, contour, female):
        center = sum((Vector(p) for p in contour), Vector()) / len(contour)
        center.y -= .0008
        corner_a, corner_b = min(contour), max(contour)
        slope = (corner_b[2] - corner_a[2]) / (corner_b[0] - corner_a[0])
        iris = (98, 132, 144) if female else (130, 92, 54)
        rows = []
        spokes = 32
        row_count = 9
        for j in range(row_count):
            t = j/(row_count-1)
            ring = []
            for index in range(spokes):
                segment = index * len(contour) / spokes
                i = int(segment)
                edge = Vector(contour[i]).lerp(Vector(contour[(i+1)%16]),segment-i)
                p = center.lerp(edge, t)
                p.z = center.z + slope*(p.x-center.x) + .0033*(1-t*t)
                p.z = p.z*(1-t**5) + edge.z*t**5 - .0005
                d = ((p.x-center.x)**2 + (p.y-center.y)**2)**.5
                if d < .0026: color = (21, 22, 23)
                elif d < .0048: color = iris
                elif d < .00535: color = tuple(c//2 for c in iris)
                else:
                    shade = .93 - .23*t**3 - .16*max(0,(p.y-center.y)/.012)
                    color = tuple(round(shade*v) for v in (161, 151, 144))
                if d < .0045 and (p.x-center.x+.0013)**2+(p.y-center.y-.00155)**2 < .00062**2:
                    color = (218, 216, 210)
                ring.append((p, (*color, 0)))
            if j==0:
                # A tiny nonzero inner ring keeps the surface triangulation valid.
                ring = [(p+Vector((.00004*cos(tau*i/spokes),.00004*sin(tau*i/spokes),0)), c)
                        for i,(p,c) in enumerate(ring)]
            rows.append(ring)
        self.rings(rows)
        # Close the pupil at the center, leaving the outside under the eyelids.
        first = self.vertices[-row_count*spokes:-(row_count-1)*spokes]
        self.face(first[::-1])

    def skin(self, female, reference_vertices, polygons, landmarks):
        points = geometry(reference_vertices, female)
        for top, bottom in LIPS:
            a, b = points[top], points[bottom]
            y = (a[1] + b[1])/2
            points[top] = (a[0], y+.00045, a[2])
            points[bottom] = (b[0], y-.00045, b[2])
        for index in (160,159,158,385,386,387):
            x, y, z = points[index]
            points[index] = (x, y+.0022, z)
        contours = [[points[index] for index in eye] for eye in EYES]
        vertices = []
        lookup = {}
        for (x, y, z), landmark in zip(points, landmarks):
            vertex = self.mesh.verts.new((-x, -z, y))
            vertex[self.vertex_color] = (1, 1, 1, 12/255)
            vertices.append(vertex)
            lookup[vertex] = uv(female, landmark)
        self.vertices.extend(vertices)
        base_uv = uv(female, (0, 0))
        initial_face = len(self.faces)
        for polygon in polygons:
            x = sum(points[i][0] for i in polygon)/len(polygon)
            y = sum(points[i][1] for i in polygon)/len(polygon)
            if any(contains(contour,x,y) for contour in contours):
                continue
            self.face(tuple(vertices[i] for i in polygon))
        # Sew the facial perimeter to the sides and rear of the skull.
        previous = [vertices[index] for index in OVAL]
        for row in range(1, 14):
            t = row / 14
            spread = cos(t*pi/2)
            back = sin(t*pi/2)
            ring = []
            for index in OVAL:
                x, y, z = points[index]
                p = (x*spread*(1 + .09*sin(pi*t)),
                     1.723 + (y-1.723)*spread + .039*max(0, (y-1.723)/.09)*sin(pi*t),
                     z*(1-back) - .126*back)
                vertex = self.mesh.verts.new((-p[0], -p[2], p[1]))
                vertex[self.vertex_color] = (1, 1, 1, 12/255)
                ring.append(vertex)
                self.vertices.append(vertex)
            for j in range(len(ring)):
                nxt = (j+1) % len(ring)
                self.face((previous[j], previous[nxt], ring[nxt], ring[j]))
            previous = ring
        self.face(previous)
        for face in self.faces[initial_face:]:
            for loop in face.loops:
                loop[self.uv_layer].uv = lookup.get(loop.vert, base_uv)

        face_material = self.material_index
        self.material_index = 0
        for contour in contours:
            self.eye(contour,female)
        for side in (-1, 1):
            rows = []
            for j in range(9):
                v = j / 8
                width = .002 + .017 * sin(pi * v)
                rows.append([((side * (.102 + .014 * sin(pi * v)) + width * cos(tau * k / 12),
                               1.659 + .071 * v,
                               -.018 + .026 * sin(tau * k / 12) - .010 * v),
                              (*SKIN[female], 0)) for k in range(12)])
            self.rings(rows, close=True)
        self.material_index = face_material

    def strand(self, controls, radius, color, thick=True):
        a, b, c, d = map(Vector, controls)

        def path(t):
            u = 1 - t
            return u**3 * a + 3*u*u*t*b + 3*u*t*t*c + t**3*d

        self.lock(path, radius, color, thick)

    def lock(self, path, radius, color, thick=True):
        rows, sides = (10, 5) if thick else (8, 4)
        base = []
        for i in range(rows):
            t = i / (rows - 1)
            p = path(t)
            tangent = (path(min(t + .003, 1)) - path(max(t - .003, 0))).normalized()
            across = tangent.cross(Vector((0, 0, 1)))
            if across.length < .01:
                across = tangent.cross(Vector((1, 0, 0)))
            across.normalize()
            normal = across.cross(tangent).normalized()
            width = radius * (.14 + .86 * sin(pi * t)**.53) * (1 - .68 * t**3)
            ring = []
            for j in range(sides):
                angle = tau * j / sides
                point = p + width * (cos(angle) * across + .60 * sin(angle) * normal)
                shade = (.69 + .31 * sin(pi * min(.95, .15 + t))) * (.92 + .08 * cos(angle))
                ring.append((point, (*[round(channel * shade) for channel in color], 16)))
            base.append(ring)
        self.rings(base, close=True)

    def hair(self, female):
        rng = Random(391 if female else 815)
        profile = FROST if female else ASH
        palette = ([(105, 109, 129), (136, 141, 164), (171, 176, 197), (149, 153, 175)]
                   if female else [(43, 29, 24), (64, 43, 33), (82, 58, 44), (103, 76, 56)])

        def scalp(a, t, lift=0, cap=False):
            front = max(0, cos(a))
            temple = gaussian(abs(a), .91, .26)
            if female:
                hairline = 1.659 + .124 * front**1.33 + .015 * sin(a) + .012 * temple
            else:
                hairline = 1.661 + .127 * front**1.1 + .011 * sin(2*a) + .017 * temple
            if cap:
                hairline += .038 * front**.7 + .005 * temple
            else:
                hairline += .004 * sin(9*a + .5) * front
            height = hairline + (1.878 - hairline) * sin(t * pi / 2)
            width, forehead, rear, _ = interpolate(height, profile)
            depth = forehead if cos(a) > 0 else rear
            padding = .012 * cos(t * pi / 2) + lift
            return Vector(((width + padding) * sin(a),
                           height + lift * (.32 + .68 * t),
                           (depth + padding) * cos(a)))

        rows = []
        for j in range(14):
            t = j / 13
            ring = []
            for k in range(36):
                a = tau * k / 36
                tone = .79 + .16 * sin(19 * a - 9 * t + sin(6 * a))**2
                ring.append((scalp(a, t, cap=True), (*[round(channel * tone) for channel in palette[0]], 16)))
            rows.append(ring)
        self.rings(rows)

        # Overlapping locks follow the head surface from a crown or side part.
        # Their roots start inside the cap and taper into neighboring locks.
        for j in range(42):
            target = -pi + tau * (j + .5) / 42
            phase = rng.uniform(-.45, .45)
            sweep = (.66 if target > -.26 else -.50) if female else -.95
            end = rng.uniform(.04, .25)
            top = rng.uniform(.70, .94)
            amount = rng.uniform(.008, .021) * (1.25 if not female else .96)

            def flow(t):
                a = target + sweep * (1 - t) + .12 * sin(tau * t + phase) * sin(pi*t)
                level = top * (1 - t) + end * t
                lift = -.005 + amount * sin(pi * t)**.8
                return scalp(a, level, lift)

            self.lock(flow, rng.uniform(.010, .017), palette[j % 3], j % 3 != 0)

        if female:
            # The silver tail is gathered high at the back, then fans out in
            # two overlapping waves rather than independent radial strands.
            for j in range(26):
                fraction = j / 25
                spread = (fraction - .5)
                length = .27 + .26 * sin(pi * fraction)**.64 + rng.uniform(-.025, .025)
                self.strand(((-.035 + .04*spread, 1.850+.020*spread, -.111),
                             (-.19 + .11*spread, 1.964+.075*spread, -.25-.10*spread),
                             (-.26-.125*spread, 1.725+.18*spread+.026*sin(j*.83), -.33+.15*spread),
                             (-length, 1.60+.205*fraction+.043*sin(j*.62), -.28-.22*fraction+.037*cos(j*.8))),
                            .005 + .014*sin(pi*fraction)**.65, palette[j % 4], j % 3 != 0)

            for side in (-1, 1):
                for j in range(7):
                    k = j / 6
                    self.strand(((.023+side*.016*k, 1.826+.027*k, .101),
                                 (side*(.116+.045*k), 1.838+.036*k, .147),
                                 (side*(.090+.043*k), 1.712-.024*k, .139),
                                 (side*(.132+.072*k), 1.563+.133*k, .121-.06*k)),
                                .003+.008*(1-k), palette[(j+1) % 4], j < 4)
        else:
            # Uneven front waves curl down at the tips rather than forming
            # vertical ridges across the forehead.
            for j in range(18):
                k = j / 17
                lifting = .026*sin(pi*k) + .012*sin(k*15)**2
                self.strand(((.095-.101*k, 1.789+.057*k, .100-.077*k),
                             (.096-.128*k, 1.909+lifting, .141-.077*k),
                             (-.112+.022*sin(10*k), 1.921-.036*k+lifting, .146-.109*k),
                             (-.074-.047*k, 1.729+.103*k+.012*sin(k*18), .129-.127*k)),
                            .010+.008*sin(pi*k), palette[j % 4], j % 4 != 0)
            for j in range(10):
                k = j / 9
                self.strand(((-.087+.17*k, 1.773, -.094),
                             (-.135+.27*k, 1.758, -.153),
                             (-.128+.27*k, 1.700, -.139),
                             (-.106+.225*k, 1.651+.025*cos(j), -.095)),
                            rng.uniform(.005, .010), palette[j % 3], False)


def replace_heads(path):
    vertices, polygons, landmarks = reference(path.parents[3])
    face_atlas = atlas(path, path.parents[2] / 'Game/WandererFaces.png', landmarks)
    material = bpy.data.materials.get('Wanderer portrait') or bpy.data.materials.new('Wanderer portrait')
    material.use_nodes = True
    nodes = material.node_tree.nodes
    lookup = nodes.get('Face atlas') or nodes.new('ShaderNodeTexImage')
    lookup.name = 'Face atlas'
    lookup.image = face_atlas
    shader = nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = .55
    shader.inputs['Subsurface Weight'].default_value = .055
    material.node_tree.links.new(lookup.outputs['Color'],shader.inputs['Base Color'])
    for name, female in (('Ash', False), ('Frost', True)):
        obj = bpy.data.objects[name + ' Body']
        mesh = bmesh.new()
        mesh.from_mesh(obj.data)
        tint = mesh.verts.layers.float_color['Tint']
        uv_layer = mesh.loops.layers.uv['Atlas']
        remaining = set(mesh.verts)
        remove = []
        while remaining:
            first = remaining.pop()
            component = [first]
            for vertex in component:
                for edge in vertex.link_edges:
                    neighbor = edge.other_vert(vertex)
                    if neighbor in remaining:
                        remaining.remove(neighbor)
                        component.append(neighbor)
            heights = [v.co.z for v in component]
            tags = {round(v[tint][3] * 255) for v in component}
            upper_head = min(heights) > 1.50 and max(heights) > 1.58
            swept_hair = (female and min(heights) > .94 and max(heights) > 1.72
                          and tags <= {0, 16})
            if (upper_head or swept_hair) and tags <= {0, 12, 16, 128}:
                remove.extend(component)
        bmesh.ops.delete(mesh, geom=remove, context='VERTS')
        index = obj.data.materials.find('Leather and skin')
        head = Head(mesh, tint, uv_layer, max(0, index))
        if obj.data.materials.find(material.name) < 0:
            obj.data.materials.append(material)
        head.material_index = obj.data.materials.find(material.name)
        head.skin(female, vertices, polygons, landmarks[female])
        head.material_index = max(0, index)
        head.hair(female)
        bmesh.ops.recalc_face_normals(mesh, faces=head.faces)
        weights = mesh.verts.layers.deform.verify()
        for vertex in head.vertices:
            vertex[weights][obj.vertex_groups['Body'].index] = 1
        mesh.to_mesh(obj.data)
        mesh.free()
        obj.data.update()
        print(name, 'head replaced', len(remove), 'old vertices')
