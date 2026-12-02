bl_info = {
    "name": "Stencil Widget",
    "description": "Show a widget to control the stencil brush",
    "author": "kgeogeo, Spirou4D",
    "version": (2, 2),
    "blender": (5, 0, 0),
    "location": "ctrl + shift +Q > Texture Stencil  OR shift + alt + Q > Mask Stencil",
    "warning": "",
    "wiki_url": "",
    "tracker_url": "",
    "category": "Paint"}

import bpy
import rna_keymap_ui
from . stencil_widget import StencilWidget
from . mask_stencil_widget import MaskStencilWidget

KEYMAPS = ('Image Paint', 'Sculpt', 'Vertex Paint')
# (operateur, libelle, touche, ctrl, shift, alt)
SHORTCUTS = (
    ("brush.stencil_widget",      "Texture Stencil", 'Q', True,  True, False),   # Ctrl + Shift + Q
    ("brush.mask_stencil_widget", "Mask Stencil",    'Q', False, True, True),    # Shift + Alt  + Q
)
addon_keymaps = []


################################################
# Raccourcis clavier
def get_hotkey_entry_item(km, idname):
    """Retourne le premier raccourci de la keymap `km` qui appelle l'operateur `idname`."""
    for kmi in km.keymap_items:
        if kmi.idname == idname:
            return kmi
    return None


def add_hotkey():
    """Cree (si besoin) les raccourcis par defaut dans le keyconfig 'addon'."""
    kc = bpy.context.window_manager.keyconfigs.addon
    if not kc:
        return
    for name in KEYMAPS:
        km = kc.keymaps.new(name=name, space_type='EMPTY')
        for idname, _label, key, ctrl, shift, alt in SHORTCUTS:
            if get_hotkey_entry_item(km, idname):
                continue
            kmi = km.keymap_items.new(idname, key, 'PRESS', ctrl=ctrl, shift=shift, alt=alt)
            addon_keymaps.append((km, kmi))


def remove_hotkey():
    for km, kmi in addon_keymaps:
        try:
            km.keymap_items.remove(kmi)
        except Exception:
            pass
    addon_keymaps.clear()


################################################
# Preferences
class STENCILWIDGET_OT_AddHotkey(bpy.types.Operator):
    """Recree les raccourcis par defaut du Stencil Widget"""
    bl_idname = "stencil_widget.add_hotkey"
    bl_label = "Add Hotkey"
    bl_options = {'REGISTER', 'INTERNAL'}

    def execute(self, context):
        add_hotkey()
        return {'FINISHED'}


class STENCILWIDGET_AddonPreferences(bpy.types.AddonPreferences):
    bl_idname = __package__

    def draw(self, context):
        layout = self.layout
        kc = context.window_manager.keyconfigs.user

        box = layout.box()
        col = box.column()
        col.label(text="Setup Hotkey", icon='KEYINGSET')
        col.separator()

        missing = False
        for name in KEYMAPS:
            km = kc.keymaps.get(name) if kc else None
            if km is None:
                missing = True
                continue
            col.label(text=name)
            for idname, label, _key, _ctrl, _shift, _alt in SHORTCUTS:
                kmi = get_hotkey_entry_item(km, idname)
                if kmi:
                    col.label(text=label)
                    col.context_pointer_set("keymap", km)
                    rna_keymap_ui.draw_kmi([], kc, km, kmi, col, 0)
                else:
                    missing = True
                    col.label(text="No hotkey entry found for " + label)
            col.separator()

        if missing:
            col.operator(STENCILWIDGET_OT_AddHotkey.bl_idname,
                         text="Add hotkey entry", icon='ADD')


################################################
classes = (
    StencilWidget,
    MaskStencilWidget,
    STENCILWIDGET_OT_AddHotkey,
    STENCILWIDGET_AddonPreferences,
)


def register():
    for cl in classes:
        bpy.utils.register_class(cl)
    add_hotkey()


def unregister():
    remove_hotkey()
    for cl in reversed(classes):
        bpy.utils.unregister_class(cl)


if __name__ == "__main__":
    register()
