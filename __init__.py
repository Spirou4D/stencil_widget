bl_info = {
    "name": "Stencil Widget",
    "description": "Show a widget to control the stencil brush",
    "author": "kgeogeo, Spirou4D",
    "version": (2, 1; 1),
    "blender": (5, 0, 0),
    "location": "ctrl + shift +Q > Texture Stencil  OR shift + alt + Q > Mask Stencil",
    "warning": "",
    "wiki_url": "",
    "tracker_url": "",
    "category": "Paint"}

import bpy
from . stencil_widget import StencilWidget
from . mask_stencil_widget import MaskStencilWidget

classes = (StencilWidget, MaskStencilWidget)

KEYMAPS = ('Image Paint', 'Sculpt', 'Vertex Paint')
# (operateur, touche, ctrl, shift, alt)
SHORTCUTS = (
    ("brush.stencil_widget",      'Q', True,  True, False),   # Ctrl + Shift + Q : Texture Stencil
    ("brush.mask_stencil_widget", 'Q', False, True, True),    # Shift + Alt  + Q : Mask Stencil
)
addon_keymaps = []

def register():
    for cl in classes:
        bpy.utils.register_class(cl)

    # Raccourcis dans le keyconfig "addon" (et non plus en modifiant le keyconfig par defaut)
    kc = bpy.context.window_manager.keyconfigs.addon
    if kc:
        for name in KEYMAPS:
            km = kc.keymaps.new(name=name, space_type='EMPTY')
            for idname, key, ctrl, shift, alt in SHORTCUTS:
                kmi = km.keymap_items.new(idname, key, 'PRESS', ctrl=ctrl, shift=shift, alt=alt)
                addon_keymaps.append((km, kmi))

def unregister():
    for km, kmi in addon_keymaps:
        try:
            km.keymap_items.remove(kmi)
        except Exception:
            pass
    addon_keymaps.clear()

    for cl in reversed(classes):
        bpy.utils.unregister_class(cl)

if __name__ == "__main__":
    register()
