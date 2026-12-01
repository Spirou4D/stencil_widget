"""Dessin du widget Stencil (menu circulaire) avec le module gpu.

Remplace l'ancien code OpenGL immediat (bgl.glBegin, glPushMatrix, ...), supprime de Blender 5.x.
"""
import os
import functools
from math import cos, sin, pi, radians

import bpy
import blf
import gpu
from gpu_extras.batch import batch_for_shader
from mathutils import Matrix

# ---- Parametres du widget (partages par stencil_widget et mask_stencil_widget)
tab_size = [15, 100, 135]   # rayons : cercle central, cercle interieur, cercle exterieur
tab_nb_seg = [16, 4]        # segments : cercle central, arcs des boutons
nb_part = 11                # nombre de boutons
ec = 3                      # ecart (degres) entre les boutons

LINE_WIDTH = 1.5
ICON_HALF = 15              # demi-cote d'une icone (pixels)

_cache = {}


def _rot(x, y, deg):
    """Rotation 2D antihoraire (equivalent de glRotatef autour de Z)."""
    a = radians(deg)
    c, s = cos(a), sin(a)
    return (x * c - y * s, x * s + y * c)


def _ring_lines():
    """Segments (paires de points, primitive LINES) du widget, dans son repere local."""
    segs = []

    # cercle central
    n = tab_nb_seg[0]
    circle = [(tab_size[0] * cos(i * pi / (n / 2)), tab_size[0] * sin(i * pi / (n / 2))) for i in range(n)]
    for i in range(n):
        segs.append(circle[i])
        segs.append(circle[(i + 1) % n])

    # arcs des boutons
    m = tab_nb_seg[1]
    angles = [i * (pi / (nb_part * m / 2) - radians(ec) / 2) + pi / 2 + radians(ec) for i in range(m + 1)]
    cs = [(cos(a), sin(a)) for a in angles]

    for p in range(nb_part):
        ang = p * 360 / nb_part
        for radius in (tab_size[1], tab_size[2]):
            pts = [_rot(radius * c, radius * s, ang) for c, s in cs]
            for j in range(m):
                segs.append(pts[j])
                segs.append(pts[j + 1])
        # separations radiales
        for off in (-ec, ec):
            segs.append(_rot(0, tab_size[1], ang + off))
            segs.append(_rot(0, tab_size[2], ang + off))

    return [(x, y, 0.0) for x, y in segs]


def _icon_quads():
    """Quatre sommets (repere local) de chaque icone, dans l'ordre des coordonnees de texture."""
    mid = (tab_size[1] + tab_size[2]) / 2
    h = ICON_HALF
    quads = []
    for i in range(nb_part):
        ang = -360 / (2 * nb_part) - i * 360 / nb_part
        quad = []
        for x, y in ((-h, -h), (-h, h), (h, h), (h, -h)):
            rx, ry = _rot(x, mid + y, ang)
            quad.append((rx, ry, 0.0))
        quads.append(quad)
    return quads


def _get(key, builder):
    if key not in _cache:
        _cache[key] = builder()
    return _cache[key]


def _disc(cx, cy, radius, color, segments=12):
    shader = gpu.shader.from_builtin('UNIFORM_COLOR')
    pts = [(cx, cy, 0.0)]
    for i in range(segments + 1):
        a = 2 * pi * i / segments
        pts.append((cx + radius * cos(a), cy + radius * sin(a), 0.0))
    batch = batch_for_shader(shader, 'TRI_FAN', {"pos": pts})
    shader.bind()
    shader.uniform_float("color", color)
    batch.draw(shader)


def _lines(points, color, width=LINE_WIDTH):
    """Dessine des segments (paires de points) avec une epaisseur reelle."""
    shader = gpu.shader.from_builtin('POLYLINE_UNIFORM_COLOR')
    viewport = gpu.state.viewport_get()
    batch = batch_for_shader(shader, 'LINES', {"pos": points})
    shader.bind()
    shader.uniform_float("viewportSize", (viewport[2], viewport[3]))
    shader.uniform_float("lineWidth", width)
    shader.uniform_float("color", color)
    batch.draw(shader)


def _draw_icons(textures):
    shader = gpu.shader.from_builtin('IMAGE')
    quads = _get('quads', _icon_quads)
    texcoords = ((0, 0), (0, 1), (1, 1), (1, 0))
    gpu.state.blend_set('ALPHA_PREMULT')
    for i, quad in enumerate(quads):
        tex = textures[i] if i < len(textures) else None
        if tex is None:
            continue
        batch = batch_for_shader(shader, 'TRI_FAN', {"pos": quad, "texCoord": texcoords})
        shader.bind()
        shader.uniform_sampler("image", tex)
        batch.draw(shader)
    gpu.state.blend_set('ALPHA')


def _draw_text(op):
    info = getattr(op, "bfl_print", None)
    if op.draw_angle == 0 or not info:
        return
    font_id = 0
    blf.size(font_id, 20)
    blf.color(font_id, 1.0, 1.0, 1.0, 1.0)
    cx, cy = op.center.x, op.center.y
    w0, h0 = blf.dimensions(font_id, info[0])
    w1, h1 = blf.dimensions(font_id, info[1])
    blf.position(font_id, cx - w0 / 2, cy + 5 + tab_size[0], 0)
    blf.draw(font_id, info[0])
    blf.position(font_id, cx - w1 / 2, cy - 5 - tab_size[0] - h1, 0)
    blf.draw(font_id, info[1])


def _draw_manipulator(op, textures):
    white = (1.0, 1.0, 1.0, 1.0)
    with gpu.matrix.push_pop():
        gpu.matrix.translate((op.center.x, op.center.y, 0.0))
        gpu.matrix.multiply_matrix(Matrix.Rotation(op.draw_angle, 4, 'Z'))
        _disc(0.0, 0.0, 1.5, white, 8)                      # point central
        _lines(_get('lines', _ring_lines), white)           # cercles, arcs, separations
        _draw_icons(textures)                               # icones des boutons
    _draw_text(op)


def _draw_segment(a, b, color):
    _lines([(a.x, a.y, 0.0), (b.x, b.y, 0.0)], color)
    _disc(a.x, a.y, 2.5, color)
    _disc(b.x, b.y, 2.5, color)


def _draw_intuitive(op):
    pts = op.tab_point
    if len(pts) >= 2:
        _draw_segment(pts[0], pts[1], (1.0, 0.0, 0.0, 1.0))
    if len(pts) == 4:
        _draw_segment(pts[2], pts[3], (0.0, 0.0, 1.0, 1.0))


def draw_widget(op, textures):
    """Dessine le widget. `op` doit fournir : intuitive_scale, center, draw_angle,
    tab_point et (optionnellement) bfl_print. Appele depuis un draw handler POST_PIXEL."""
    gpu.state.blend_set('ALPHA')
    try:
        if not op.intuitive_scale:
            _draw_manipulator(op, textures)
        else:
            _draw_intuitive(op)
    finally:
        gpu.state.blend_set('NONE')


# ---- Icones ---------------------------------------------------------------------------------
def load_icons():
    """Charge les icones du dossier 'icons' de l'add-on. Renvoie (images, textures)."""
    icon_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons")
    images, textures = [], []
    for i in range(1, nb_part + 1):
        path = os.path.join(icon_dir, "%d.png" % i)
        img = tex = None
        try:
            img = bpy.data.images.load(path)
            # Les icones sont des couleurs d'interface deja en sRGB : 'Non-Color' evite le
            # decodage sRGB->lineaire du GPU (sinon elles s'affichent trop sombres).
            img.colorspace_settings.name = 'Non-Color'
            tex = gpu.texture.from_image(img)
        except Exception as e:
            print("Stencil Widget: icone non chargee :", path, e)
        images.append(img)
        textures.append(tex)
    return images, textures


def free_icons(images):
    for img in images:
        if img is None:
            continue
        try:
            bpy.data.images.remove(img)
        except Exception:
            pass


# ---- Gestion robuste du handler de dessin ------------------------------------------------------
# Si l'operateur est detruit par Blender (erreur dans modal, annulation...) sans passer par la sortie
# normale, le handler de dessin resterait enregistre et produirait des erreurs
# "StructRNA ... has been removed" a chaque redessin. Ce registre permet de le retirer.
_handles = {}
_icon_images = {}
_pending = set()


def set_icons(owner, images):
    free_icons(_icon_images.get(owner, []))      # icones restantes d'un lancement precedent
    _icon_images[owner] = images


def _drop_handle(owner):
    h = _handles.pop(owner, None)
    if h is not None:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(h, 'WINDOW')
        except Exception:
            pass


def add_handle(owner, callback, args):
    _drop_handle(owner)                           # handler orphelin d'un lancement precedent
    _handles[owner] = bpy.types.SpaceView3D.draw_handler_add(callback, args, 'WINDOW', 'POST_PIXEL')
    return _handles[owner]


def remove_handle(owner):
    _drop_handle(owner)
    free_icons(_icon_images.pop(owner, []))


def _remove_stale(owner):
    _pending.discard(owner)
    remove_handle(owner)
    return None                                   # timer a usage unique


def draw_callback(op, owner):
    try:
        textures = op.icon_textures
    except ReferenceError:
        # l'operateur n'existe plus : retirer le handler (hors du dessin, via un timer)
        if owner not in _pending:
            _pending.add(owner)
            bpy.app.timers.register(functools.partial(_remove_stale, owner), first_interval=0.0)
        return
    draw_widget(op, textures)
