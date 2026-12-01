import bpy, blf, sys, os, gpu
from . import widget_draw
from mathutils import Vector

def keep_z(v, z):
    """Vecteur 2D -> 3D en conservant la composante Z donnee (to_3d() la mettait a 0)."""
    return Vector((v.x, v.y, z))
from math import *
from mathutils import *
from bpy.types import Operator

###########################################  Parametres   ####################################################
# Dessin de la rosace
from .widget_draw import tab_size, tab_nb_seg, nb_part, ec
# touches chiffres [ 0 1 2 3 4 5 6 7 8 9 . ]
key_list = ['NUMPAD_0', 'NUMPAD_1', 'NUMPAD_2', 'NUMPAD_3', 'NUMPAD_4', 'NUMPAD_5', 'NUMPAD_6', 'NUMPAD_7', 'NUMPAD_8', 'NUMPAD_9', 'NUMPAD_PERIOD', 'PERIOD']
# touches signe [ - ]
key_sign = ['NUMPAD_MINUS', 'MINUS']
mask_tab_first_time = []

######################################## display information in mask_Widget ########################################
def draw_callback_px(self, context):
    widget_draw.draw_callback(self, "mask")

##############################################   Action mask_widget #######################################################
def mask_widget_action(self, context, event, brush):
    vec_act = Vector((event.mouse_region_x,event.mouse_region_y)) - self.first_mouse
    reinit_fm = True

    #middle circle
    if self.center_dist <= tab_size[0]:
        self.center += vec_act
        self.origine -= div_v2v2(rotate_point(vec_act,-degrees(brush.mask_texture_slot.angle)),self.scale)

    #between  the two circles
    if tab_size[0] <  self.center_dist <= tab_size[1]:
        self.center += vec_act
        brush.mask_stencil_pos += vec_act
        #self.center = brush.mask_stencil_pos

    #last cercle
    if tab_size[1] < self.center_dist <= tab_size[2]:
        vec_init = self.first_mouse - self.center
        vec_rot =  Vector((event.mouse_region_x,event.mouse_region_y)) - self.center
        man_angle = vec_rot.angle_signed(vec_init)

        center_dist = (Vector((event.mouse_region_x,event.mouse_region_y))-self.center).length
        if center_dist > tab_size[2] and abs(degrees(man_angle)) < 5:
            man_angle = 0
            reinit_fm = False
        elif center_dist > tab_size[2] and abs(degrees(man_angle)) > 5:
            sign = -1 if man_angle < 0 else 1
            #man_angle = sign * radians(5)             # Don't understand ????

        self.draw_angle += man_angle

        if self.part == 0: #Rotation
            final_angle = (brush.mask_texture_slot.angle + man_angle)
            final_angle %=2*pi
            brush.mask_texture_slot.angle = final_angle

        # Scale stencil change
        if self.part == 1:
            self.scale *= 1+man_angle
        if self.part == 2:
            self.scale.x *= 1+man_angle
        if self.part == 3:
            self.scale.y *= 1+man_angle

        self.scale = clamp_v(0.01, self.scale, 50) # clamping scale factor
        brush.mask_stencil_dimension = mul_v2v2(self.img_size, self.scale) # Re-draw stencil window

        # UV texture change
        if self.part == 4 :
            brush.mask_texture_slot.scale =  Vector((brush.mask_texture_slot.scale.x*(1+man_angle), brush.mask_texture_slot.scale.y*(1+man_angle), 1.0))
        if self.part == 5:
            brush.mask_texture_slot.scale =  Vector((brush.mask_texture_slot.scale.x*(1+man_angle), brush.mask_texture_slot.scale.y, 1.0))
        if self.part == 6:
            brush.mask_texture_slot.scale =  Vector((brush.mask_texture_slot.scale.x, brush.mask_texture_slot.scale.y*(1+man_angle), 1.0))

        brush.mask_texture_slot.scale = keep_z(clamp_v(0.1,brush.mask_texture_slot.scale,100), brush.mask_texture_slot.scale.z)

        # Offset UV texture
        if self.part == 7:
            brush.mask_texture_slot.offset -=  Vector((man_angle, 0, 0.0))
        if self.part == 8:
            brush.mask_texture_slot.offset -=  Vector((0, man_angle, 0.0))

        brush.mask_texture_slot.offset = clamp_v(-10,brush.mask_texture_slot.offset,10).to_3d()

        # Opacity change between 0 and 99%
        if self.part == 9:
            self.alpha_acc = max(0.0, min(99.0, getattr(self, 'alpha_acc', float(brush.mask_overlay_alpha)) - degrees(man_angle)))
            brush.mask_overlay_alpha = int(round(self.alpha_acc))   # propriete entiere depuis Blender 5.x
            brush.mask_overlay_alpha = int(round(clamp(0, brush.mask_overlay_alpha, 99)))

        # Display info in the widget center
        mask_print_action_value(self, context, brush)

    if reinit_fm !=0:
            self.first_mouse = Vector((event.mouse_region_x,event.mouse_region_y))

################################################ Action mask_Numpad ################################################
def mask_widget_action_numpad(self, context, event, brush):
    func_key_val(self, context, event)
    if float(self.key_val) != 0:
        if self.first_key_val:
            self.first_mouse = Vector((event.mouse_region_x,event.mouse_region_y))
            self.center_dist = (self.first_mouse-self.center).length
            self.part = find_part(self)
            self.first_key_val = False

            self.init_angle = brush.mask_texture_slot.angle
            self.init_scale = self.scale.copy()
            self.init_uvscale = brush.mask_texture_slot.scale.copy()
            self.uvoffset = brush.mask_texture_slot.offset.copy()
            self.alpha = brush.mask_overlay_alpha
            self.alpha_acc = float(brush.mask_overlay_alpha)

        self.draw_angle = 0.00001

        if self.part == 0: #Rotation
            final_angle = self.init_angle + radians(float(self.key_val))
            final_angle %=2*pi
            brush.mask_texture_slot.angle =  final_angle

        if self.part == 1 :
            self.scale = self.init_scale * float(self.key_val)
        if self.part == 2:
            self.scale.x = self.init_scale.x * float(self.key_val)
        if self.part == 3:
            self.scale.y = self.init_scale.y * float(self.key_val)

        self.scale = clamp_v(0.01, self.scale, 50)
        brush.mask_stencil_dimension = mul_v2v2(self.img_size, self.scale)

        if self.part == 4 :
            brush.mask_texture_slot.scale =  Vector((self.init_uvscale.x*float(self.key_val), self.init_uvscale.y*float(self.key_val), 1.0))
        if self.part == 5:
            brush.mask_texture_slot.scale =  Vector((self.init_uvscale.x*float(self.key_val), self.init_uvscale.y, 1.0))
        if self.part == 6:
            brush.mask_texture_slot.scale =  Vector((self.init_uvscale.x, self.init_uvscale.y*float(self.key_val), 1.0))

        brush.mask_texture_slot.scale = keep_z(clamp_v(0.1,brush.mask_texture_slot.scale,100), brush.mask_texture_slot.scale.z)

        if self.part == 7:
            brush.mask_texture_slot.offset = self.uvoffset + Vector((float(self.key_val), 0, 0.0))
        if self.part == 8:
            brush.mask_texture_slot.offset = self.uvoffset + Vector((0, float(self.key_val), 0.0))

        brush.mask_texture_slot.offset = clamp_v(-10,brush.mask_texture_slot.offset,10).to_3d()

        if self.part == 9: #Opacity
            brush.mask_overlay_alpha = int(round(self.alpha + float(self.key_val)))
            brush.mask_overlay_alpha = int(round(clamp(0, brush.mask_overlay_alpha, 50)))

        mask_print_action_value(self, context, brush)

################################################ mask_Clear the value   ############################################
def mask_clear_value(self, context, event, brush):
    self.first_mouse = Vector((event.mouse_region_x,event.mouse_region_y))
    self.center_dist = (self.first_mouse-self.center).length

    if self.center_dist <= tab_size[0]:
        self.center = Vector((brush.mask_stencil_pos.x, brush.mask_stencil_pos.y))
        self.origine = Vector((0,0))

    if tab_size[0] <  self.center_dist <= tab_size[1]:
        self.center = Vector((context.area.width/2,context.area.height/2))

    if tab_size[1] < self.center_dist <= tab_size[2]:
        self.part = find_part(self)

        if self.part == 0:
            brush.mask_texture_slot.angle = 0

        if self.part == 1:
            self.scale = Vector((1,1))
        if self.part == 2:
            self.scale.x = 1
        if self.part == 3:
            self.scale.y = 1

        brush.mask_stencil_dimension = mul_v2v2(self.img_size, self.scale)

        if self.part == 4:
            brush.mask_texture_slot.scale =  Vector((1, 1, 1))
        if self.part == 5:
            brush.mask_texture_slot.scale =  Vector((1, brush.mask_texture_slot.scale.y, 1))
        if self.part == 6:
            brush.mask_texture_slot.scale =  Vector((brush.mask_texture_slot.scale.x, 1, 1))

        if self.part in [7] :
            brush.mask_texture_slot.offset =  Vector((0, brush.mask_texture_slot.offset.y, 0))
        if self.part in [8] :
            brush.mask_texture_slot.offset =  Vector((brush.mask_texture_slot.offset.x, 0, 0))

        if self.part == 9:
            brush.mask_overlay_alpha = 50

######################################## mask_Print value ##########################################################
def mask_print_action_value(self, context, brush):
    if self.part == 0:
        tp = ["Rotation", '%.1f' % degrees(brush.mask_texture_slot.angle) + '°']
    if self.part == 1:
        tp = ["Scale", ('%.2f' % (self.scale.x)) + ' , ' + ('%.2f' % (self.scale.y))]
    if self.part == 2:
        tp = ["Scale X", '%.2f' % self.scale.x]
    if self.part == 3:
        tp = ["Scale y", '%.2f' % self.scale.y]
    if self.part == 4 :
        tp = ["Scale UV", ('%.2f' % brush.mask_texture_slot.scale.x) + ' , ' + ('%.2f' % brush.mask_texture_slot.scale.y)]
    if self.part == 5:
        tp = ["Scale UV X", '%.2f' % brush.mask_texture_slot.scale.x]
    if self.part == 6:
        tp = ["Scale UV Y", '%.2f' % brush.mask_texture_slot.scale.y]
    if self.part == 7:
        tp = ["Offset UV X", '%.2f' % brush.mask_texture_slot.offset.x]
    if self.part == 8:
        tp = ["Offset UV Y", '%.2f' % brush.mask_texture_slot.offset.y]
    if self.part == 9:
        tp = ["Opacity", ('%.0f' % brush.mask_overlay_alpha) + "%"]

    self.bfl_print = tp


######################################  Usefull Function   #####################################################
def rotate_point(p, angle): # tourner d'un angle
    s = sin(radians(angle));
    c = cos(radians(angle));
    v = Vector((p.x * c - p.y * s, p.x * s + p.y * c))
    return v

def find_part(self): # trouver le bouton
    up_vec = Vector((0,1))
    init_vec = self.first_mouse - self.center
    part = degrees(up_vec.angle_signed(init_vec))/(360/nb_part)
    sign = 0
    if abs(part)!=0:
        sign = part/abs(part)
    if sign < 0:
        part = nb_part-abs(part)
    return trunc(part)


def load_icon():
    """Charge les icones des boutons. Renvoie (images, textures)."""
    return widget_draw.load_icons()

def remove_icon(icons):
    widget_draw.free_icons(icons)


def func_key_val(self, context, event): # usage du clavier numerique avec le stencil_widget
    if event.type in  key_list:
        if event.type in ['NUMPAD_PERIOD', 'PERIOD']:
            c = '.' if self.key_val.count('.') == 0 else ''
        else:
            c = event.type[7]
        self.key_val += c

    if event.type in key_sign:
        self.key_val = self.key_val.replace('+','-') if self.key_val[0] == '+' else self.key_val.replace('-','+')

def find_brush(context): # retourne la brosse de masque (object)
    tool_settings = context.tool_settings
    if context.mode == 'SCULPT':
        return tool_settings.sculpt.brush
    elif context.mode == 'PAINT_TEXTURE':
        return tool_settings.image_paint.brush
    elif context.mode == 'PAINT_VERTEX':
        return tool_settings.vertex_paint.brush
    else:
        return None

def clamp(minimum, x, maximum): # clamper un nombre
    return max(minimum, min(x, maximum))

def clamp_v(minimum, v, maximum): # clamper un vecteur
    return Vector((clamp(minimum, v.x, maximum), clamp(minimum, v.y, maximum)))

def mul_v2v2(v1,v2):                  # multiplication de vecteurs
    return Vector((v1.x * v2.x, v1.y * v2.y))

def div_v2v2(v1,v2):                  # division de vecteurs
    return Vector((v1.x / v2.x, v1.y / v2.y))


#####################################################   Main Class #########################################################################################"
class MaskStencilWidget(Operator):
    bl_idname = "brush.mask_stencil_widget"
    bl_label = "Mask Stencil Widget"

    _handle_draw = None # reset de la fonction draw modal
    lmb = False # reset du clic gauche

    center_dist = 0 # distance au centre
    draw_angle = 0 # angle de dessin
    value = [] # ?
    img_size = Vector((256,256)) # taille des images Stencil => 256 x 256 px
    scale = Vector((1,1)) # echelle de la rosace

    center = Vector((-1,-1)) # # centre du masque en stencil
    origine = Vector((0,0)) # origine du widget

    icons = [] # liste des icones
    icon_textures = [] # textures GPU des icones
    bfl_print = ['', ''] # texte affiche au centre pendant l'action
    tab_point = [] # liste des points des boutons

    key_val = '+0'
    first_key_val = True
    intuitive_scale = False

    @classmethod
    def poll(cls, context):
        brush = find_brush(context)
        return (brush is not None and context.region is not None
                and context.region.type == 'WINDOW' and brush.mask_texture_slot.texture is not None)


    def modal(self, context, event):
        try:
            return MaskStencilWidget._modal(self, context, event)
        except Exception:
            # Une erreur ne doit jamais laisser un dessin orphelin : on nettoie et on annule.
            import traceback
            traceback.print_exc()
            widget_draw.remove_handle("mask")
            try:
                self.icon_textures = []
                remove_icon(self.icons)
            except Exception:
                pass
            if context.area:
                context.area.tag_redraw()
            return {'CANCELLED'}

    def _modal(self, context, event):
        # pour dessiner le widget dans la fenêtre 3D
        if context.area:
            context.area.tag_redraw()
        brush = find_brush(context)
        exit = False

        # Utilisation du mode "Mouse-Move"
        if not self.intuitive_scale:
            if event.type == 'LEFTMOUSE' and event.value == 'PRESS':
                self.first_mouse = Vector((event.mouse_region_x,event.mouse_region_y))
                self.center_dist = (self.first_mouse - self.center).length

                if self.center_dist > tab_size[2] + 10:  # hors des limites du widget = fin du widget
                    exit = True

                self.part = find_part(self)

                if self.part == 10:
                    self.intuitive_scale = True

                self.key_val = '+0'
                first_key_val = True
                self.lmb = True

            if event.type == 'MOUSEMOVE' and self.lmb:
                mask_widget_action(self, context, event, brush)

            if event.type == 'LEFTMOUSE' and event.value == 'RELEASE': # lacher le clic du bouton gauche de la souris
                self.draw_angle = 0   # re-initialisation de l'angle de rotation du widget
                self.lmb = False # variable de clic gauche remise à zéro

            # valeur d'entrée
            if event.type in (key_list + key_sign) and event.value == 'PRESS':
                mask_widget_action_numpad(self, context, event, brush)

            if event.type in ['RET', 'NUMPAD_ENTER'] and event.value == 'PRESS':
                self.key_val = '+0'
                self.draw_angle = 0
                self.first_key_val = True

            #re-initialisation de la valeur
            if event.type == 'C' and event.value == 'PRESS':
                mask_clear_value(self, context, event, brush)

        else: # Utilisation des boutons du widget
            if event.type == 'LEFTMOUSE' and event.value == 'PRESS':
                self.lmb = True
                self.tab_point.append(Vector((event.mouse_region_x,event.mouse_region_y)))
                self.tab_point.append(Vector((event.mouse_region_x,event.mouse_region_y)))

            if event.type == 'MOUSEMOVE' and self.lmb:
                if len(self.tab_point) == 2:
                    self.tab_point[1] = Vector((event.mouse_region_x,event.mouse_region_y))
                if len(self.tab_point) == 4:
                    self.tab_point[3] = Vector((event.mouse_region_x,event.mouse_region_y))

            if event.type == 'LEFTMOUSE' and event.value == 'RELEASE':
                self.lmb = False
                if len(self.tab_point) >= 4:
                    v1 = self.tab_point[1] - self.tab_point[0]
                    v2 = self.tab_point[3] - self.tab_point[2]

                    if v2.x != 0: # Attention: division par zéro!
                        propx = 0 if v2.x == 0 else  v1.x/v2.x
                        self.scale *= abs(propx)
                        brush.mask_stencil_dimension *= abs(propx)
                        self.tab_point = []
                        self.intuitive_scale = False
                    else:
                        print('You must draw two lines with your cursor, please')

        brush.mask_stencil_pos = self.center + rotate_point(mul_v2v2(self.origine, self.scale), degrees(brush.mask_texture_slot.angle))

        ret = 'RUNNING_MODAL'

        if event.type in ['RIGHTMOUSE','Q'] and event.value == 'PRESS' or exit:
            global mask_tab_first_time
            for i in range(len(mask_tab_first_time)):
                if mask_tab_first_time[i][0] == brush:
                    mask_tab_first_time[i][1] = Vector((brush.mask_stencil_pos.x,brush.mask_stencil_pos.y)) - self.center
                    mask_tab_first_time[i][2] = degrees(brush.mask_texture_slot.angle)
                    mask_tab_first_time[i][3] = self.scale
            self.icon_textures = []
            remove_icon(self.icons)
            self.tab_point = []
            widget_draw.remove_handle("mask")
            ret = 'FINISHED'

        return {ret}


    def invoke(self, context, event):  # execute l'action pendant le modal
        brush = find_brush(context)
        brush.mask_overlay_alpha = int(round(clamp(0, brush.mask_overlay_alpha, 50)))

        try:
            ratio = brush.mask_texture_slot.texture.image.size[1]/brush.mask_texture_slot.texture.image.size[0]
            self.img_size = Vector((256,256*ratio)) # transformation de l'echelle de l'image
        except:
            self.img_size = Vector((256, 256))

        self.scale = Vector((brush.mask_stencil_dimension.x/self.img_size.x, brush.mask_stencil_dimension.y/self.img_size.y))

        global mask_tab_first_time
        first_time = True
        for b, c, a, s in mask_tab_first_time:
            if b == brush:
                self.center = Vector((brush.mask_stencil_pos.x,brush.mask_stencil_pos.y)) - mul_v2v2(rotate_point(c, degrees(brush.mask_texture_slot.angle) - a), div_v2v2(self.scale,s))
                first_time = False

        if first_time:
            self.center = Vector((brush.mask_stencil_pos.x,brush.mask_stencil_pos.y))   # centre du masque en stencil
            self.origine =  Vector((0,0))  # origine du widget de masque
            mask_tab_first_time.append([brush, Vector((brush.mask_stencil_pos.x,brush.mask_stencil_pos.y)), degrees(brush.mask_texture_slot.angle), self.scale])
        else:
            self.origine = div_v2v2(rotate_point(Vector((brush.mask_stencil_pos.x, brush.mask_stencil_pos.y)) - self.center, -degrees(brush.mask_texture_slot.angle)), self.scale)

        self.icons, self.icon_textures = load_icon()
        widget_draw.set_icons("mask", self.icons) # charger les icones des boutons
        self.tab_point = [] # charger les points des boutons

        args = (self, context)
        self._handle_draw = widget_draw.add_handle("mask", draw_callback_px, args) # ajout de la fonction modal à la vue 3D
        context.window_manager.modal_handler_add(self)

        return {'RUNNING_MODAL'}
