import bpy, blf, sys, os, gpu
from . import widget_draw
from mathutils import Vector

def keep_z(v, z):
    """Vecteur 2D -> 3D en conservant la composante Z donnee (to_3d() la mettait a 0)."""
    return Vector((v.x, v.y, z))
from math import *
from mathutils import *
from bpy.types import Operator, SpaceView3D
########################## Parameters  ########################################
SEP = os.sep
from .widget_draw import tab_size, tab_nb_seg, nb_part, ec

key_list = ['NUMPAD_0', 'NUMPAD_1', 'NUMPAD_2', 'NUMPAD_3', 'NUMPAD_4', \
            'NUMPAD_5', 'NUMPAD_6', 'NUMPAD_7', 'NUMPAD_8', 'NUMPAD_9', \
            'NUMPAD_PERIOD', 'PERIOD']
key_sign = ['NUMPAD_MINUS', 'MINUS']
tab_first_time = []

######################## Dessin du widget #####################################
def draw_callback_px(self, context):
    widget_draw.draw_callback(self, "stencil")

################################# Action ######################################
def widget_action(self, context, event, brush):
    vec_act = Vector((event.mouse_region_x,event.mouse_region_y)) - self.first_mouse
    reinit_fm = True

    # cercle du milieu
    if self.center_dist <= tab_size[0]:                                         # modifie le centre du widget par celui du clic-souris
        self.center += vec_act                                                  # et change l'origine de la texture pour les rotations futurs!
        self.origine -= div_v2v2(rotate_point(vec_act,-degrees(brush.texture_slot.angle)),self.scale)

    # entre les deux cercles
    if tab_size[0] <  self.center_dist <= tab_size[1]:
        self.center += vec_act                                                  # chgt du centre du widget
        brush.stencil_pos += vec_act                                            # donc deplacement du stencil

    # cercle des boutons
    if tab_size[1] < self.center_dist <= tab_size[2]:
        vec_init = self.first_mouse - self.center                               # deplace le vecteur initial  au centre du widget
        vec_rot =  Vector((event.mouse_region_x,event.mouse_region_y)) - self.center # creer un vecteur qui tourne sur le widget
        man_angle = vec_rot.angle_signed(vec_init)                              # angle entre vecteur initial et le vecteur qui tourne

        center_dist = (Vector((event.mouse_region_x,event.mouse_region_y))-self.center).length # longueur du vecteur tournant
        if center_dist > tab_size[2] and abs(degrees(man_angle)) < 5:
            man_angle = 0
            reinit_fm = False
        elif center_dist > tab_size[2] and abs(degrees(man_angle)) > 5:
            sign = -1 if man_angle < 0 else 1
            man_angle = sign * radians(5)

        self.draw_angle += man_angle

        if self.part == 0:                                                      # Rotation
            final_angle = (brush.texture_slot.angle + man_angle)                # raisonnement bizarre!!!
            final_angle %=2*pi                                                  # clampage selon les radians
            brush.texture_slot.angle = final_angle                              # applique la rotation

        if self.part == 1:                                                      # Echelle stencil XY
            self.scale *= 1+man_angle

        if self.part == 2:                                                      # Echelle stencil selon X
            self.scale.x *= 1+man_angle

        if self.part == 3:                                                      # Echelle stencil selon Y
            self.scale.y *= 1+man_angle

        self.scale = clamp_v(0.01, self.scale, 50)                              # clampage de la mise à l'echelle max
        brush.stencil_dimension = mul_v2v2(self.img_size, self.scale)           # changement de la dimension du stencil aussi!

        if self.part == 4 :                                                     # Echelle Texture selon XY
            brush.texture_slot.scale =  Vector((brush.texture_slot.scale.x*(1+man_angle), brush.texture_slot.scale.y*(1+man_angle), 1.0))

        if self.part == 5:                                                      # Echelle Texture selon X
            brush.texture_slot.scale =  Vector((brush.texture_slot.scale.x*(1+man_angle), brush.texture_slot.scale.y, 1.0))

        if self.part == 6:                                                      # Echelle Texture selon Y
            brush.texture_slot.scale =  Vector((brush.texture_slot.scale.x, brush.texture_slot.scale.y*(1+man_angle), 1.0))

        brush.texture_slot.scale = keep_z(clamp_v(0.1,brush.texture_slot.scale,100), brush.texture_slot.scale.z) #chgt de l'echelle de la texture

        if self.part == 7:                                                      # Decalage texture selon X
            brush.texture_slot.offset -=  Vector((man_angle, 0, 0.0))

        if self.part == 8:                                                      # Decalage texture selon Y
            brush.texture_slot.offset -=  Vector((0, man_angle, 0.0))

        # chgt du décalage de la texture
        brush.texture_slot.offset = clamp_v(-10,brush.texture_slot.offset,10).to_3d()

        if self.part == 9:                                                      # Opacité
            self.alpha_acc = max(0.0, min(99.0, getattr(self, 'alpha_acc', float(brush.texture_overlay_alpha)) - degrees(man_angle)))
            brush.texture_overlay_alpha = int(round(self.alpha_acc))   # propriete entiere depuis Blender 5.x
            # Chgt de l'opacité clampée
            brush.texture_overlay_alpha = int(round(clamp(0, brush.texture_overlay_alpha, 99)))

        print_action_value(self, context, brush)                                # écriture des valeurs dans le widget

    if reinit_fm:                                                               # Re-initiation si fin du mouvement souris
        self.first_mouse = Vector((event.mouse_region_x,event.mouse_region_y))  # Chgt du clic-départ de la souris


############################### Action Numpad #################################
def widget_action_numpad(self, context, event, brush):
    func_key_val(self, context, event)
    if float(self.key_val) != 0:
        if self.first_key_val:
            self.first_mouse = Vector((event.mouse_region_x,event.mouse_region_y))
            self.center_dist = (self.first_mouse-self.center).length
            self.part = find_part(self)
            self.first_key_val = False

            self.init_angle = brush.texture_slot.angle
            self.init_scale = self.scale.copy()
            self.init_uvscale = brush.texture_slot.scale.copy()
            self.uvoffset = brush.texture_slot.offset.copy()
            self.alpha = brush.texture_overlay_alpha
            self.alpha_acc = float(brush.texture_overlay_alpha)

        self.draw_angle = 0.00001

        if self.part == 0: #Rotation
            final_angle = self.init_angle + radians(float(self.key_val))
            final_angle %=2*pi
            brush.texture_slot.angle =  final_angle

        if self.part == 1 :
            self.scale = self.init_scale * float(self.key_val)
        if self.part == 2:
            self.scale.x = self.init_scale.x * float(self.key_val)
        if self.part == 3:
            self.scale.y = self.init_scale.y * float(self.key_val)

        self.scale = clamp_v(0.01, self.scale, 50)
        brush.stencil_dimension = mul_v2v2(self.img_size, self.scale)

        if self.part == 4 :
            brush.texture_slot.scale =  Vector((self.init_uvscale.x*float(self.key_val), self.init_uvscale.y*float(self.key_val), 1.0))
        if self.part == 5:
            brush.texture_slot.scale =  Vector((self.init_uvscale.x*float(self.key_val), self.init_uvscale.y, 1.0))
        if self.part == 6:
            brush.texture_slot.scale =  Vector((self.init_uvscale.x, self.init_uvscale.y*float(self.key_val), 1.0))

        brush.texture_slot.scale = keep_z(clamp_v(0.1,brush.texture_slot.scale,100), brush.texture_slot.scale.z)

        if self.part == 7:
            brush.texture_slot.offset = self.uvoffset + Vector((float(self.key_val), 0, 0.0))
        if self.part == 8:
            brush.texture_slot.offset = self.uvoffset + Vector((0, float(self.key_val), 0.0))

        brush.texture_slot.offset = clamp_v(-10,brush.texture_slot.offset,10).to_3d()

        if self.part == 9: #Opacity
            brush.texture_overlay_alpha = int(round(self.alpha + float(self.key_val)))
            brush.texture_overlay_alpha = int(round(clamp(0, brush.texture_overlay_alpha, 50)))

        print_action_value(self, context, brush)

############################## Effacer les valeurs ############################
def clear_value(self, context, event, brush):
    self.first_mouse = Vector((event.mouse_region_x,event.mouse_region_y))
    self.center_dist = (self.first_mouse-self.center).length

    if self.center_dist <= tab_size[0]:
        self.center = Vector((brush.stencil_pos.x, brush.stencil_pos.y))
        self.origine = Vector((0,0))

    if tab_size[0] <  self.center_dist <= tab_size[1]:
        self.center = Vector((context.area.width/2,context.area.height/2))

    if tab_size[1] < self.center_dist <= tab_size[2]:
        self.part = find_part(self)

        if self.part == 0:
            brush.texture_slot.angle = 0

        if self.part == 1:
            self.scale = Vector((1,1))
        if self.part == 2:
            self.scale.x = 1
        if self.part == 3:
            self.scale.y = 1
        brush.stencil_dimension = mul_v2v2(self.img_size, self.scale)

        if self.part == 4:
            brush.texture_slot.scale =  Vector((1, 1, 1))
        if self.part == 5:
            brush.texture_slot.scale =  Vector((1, brush.texture_slot.scale.y, 1))
        if self.part == 6:
            brush.texture_slot.scale =  Vector((brush.texture_slot.scale.x, 1, 1))

        if self.part in [7] :
            brush.texture_slot.offset =  Vector((0, brush.texture_slot.offset.y, 0))
        if self.part in [8] :
            brush.texture_slot.offset =  Vector((brush.texture_slot.offset.x, 0, 0))

        if self.part == 9:
            brush.texture_overlay_alpha = 50

############################ Valeurs écrites ##################################
def print_action_value(self, context, brush):
    if self.part == 0:
        self.bfl_print = ["Rotation", '%.1f' % degrees(brush.texture_slot.angle) + '°']
    if self.part == 1:
        self.bfl_print = ["Scale", ('%.2f' % (self.scale.x)) + ' , ' + ('%.2f' % (self.scale.y))]
    if self.part == 2:
        self.bfl_print = ["Scale X", '%.2f' % self.scale.x]
    if self.part == 3:
        self.bfl_print = ["Scale y", '%.2f' % self.scale.y]
    if self.part == 4 :
        self.bfl_print = ["Scale UV", ('%.2f' % brush.texture_slot.scale.x) + ' , ' + ('%.2f' % brush.texture_slot.scale.y)]
    if self.part == 5:
        self.bfl_print = ["Scale UV X", '%.2f' % brush.texture_slot.scale.x]
    if self.part == 6:
        self.bfl_print = ["Scale UV Y", '%.2f' % brush.texture_slot.scale.y]
    if self.part == 7:
        self.bfl_print = ["Offset UV X", '%.2f' % brush.texture_slot.offset.x]
    if self.part == 8:
        self.bfl_print = ["Offset UV Y", '%.2f' % brush.texture_slot.offset.y]
    if self.part == 9:
        self.bfl_print = ["Opacity", ('%.0f' % brush.texture_overlay_alpha) + "%"]



############################## Fonctions utiles ###############################
def rotate_point(p, angle):
    s = sin(radians(angle));
    c = cos(radians(angle));
    v = Vector((p.x * c - p.y * s, p.x * s + p.y * c))
    return v

def find_part(self):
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


def func_key_val(self, context, event):
    if event.type in  key_list:
        if event.type in ['NUMPAD_PERIOD', 'PERIOD']:
            c = '.' if self.key_val.count('.') == 0 else ''
        else:
            c = event.type[7]
        self.key_val += c

    if event.type in key_sign:
        self.key_val = self.key_val.replace('+','-') if self.key_val[0] == '+' else self.key_val.replace('-','+')

def find_brush(context):
    tool_settings = context.tool_settings
    if context.mode == 'SCULPT':
        return tool_settings.sculpt.brush
    elif context.mode == 'PAINT_TEXTURE':
        return tool_settings.image_paint.brush
    elif context.mode == 'PAINT_VERTEX':
        return tool_settings.vertex_paint.brush
    else:
        return None

def clamp(minimum, x, maximum):
    return max(minimum, min(x, maximum))

def clamp_v(minimum, v, maximum):
    return Vector((clamp(minimum, v.x, maximum), clamp(minimum, v.y, maximum)))

def mul_v2v2(v1,v2):                  # multiplication de vecteurs
    return Vector((v1.x * v2.x, v1.y * v2.y))

def div_v2v2(v1,v2):                  # divisin de vecteurs
    return Vector((v1.x / v2.x, v1.y / v2.y))




########################   MAIN CLASS #########################################
class StencilWidget(Operator):

    bl_idname = "brush.stencil_widget"
    bl_label = "Stencil Widget for Brush"

    _handle_draw = None                 # Getionnaire de dessin du widget
    lmb = False                         # aucun clic du bouton-gauche de la souris
    first_key_val = True                # existe une valeur de la 1ere touche
    key_val = '+0'                      # valeur de la 1ere touche
    intuitive_scale = False             # par défaut non utilisation du mode intuitif
    #------------------------------------------------------------------------
    origine = Vector((0,0))             # ORIGINE 2D
    center = Vector((-1,-1))            # centre (x,y) du widget
    center_dist = 0                     # distance au centre du widget par defaut
    draw_angle = 0                      # angle d'inclinaison du widget par défaut
    #------------------------------------------------------------------------
    value = []                          # valeurs
    img_size = Vector((256,256))        # taille du stencil : 256 x 256 px
    scale = Vector((1,1))               # échelle 1 (x,y)
    icons = []                          # listes des icones des boutons
    icon_textures = []                  # textures GPU des icones
    bfl_print = ['', '']                # texte affiche au centre pendant l'action
    #------------------------------------------------------------------------
    tab_point = []                      # liste des points des clics souris


    @classmethod
    def poll(cls, context):                                                     # condition: être en vue3D et avoir une texture pour le pinceau.
        brush = find_brush(context)
        return (brush is not None and context.region is not None
                and context.region.type == 'WINDOW' and brush.texture_slot.texture is not None)

    # GERER LES EVENTS LIES AUX CLAVIER ET SOURIS
    def modal(self, context, event):
        try:
            return StencilWidget._modal(self, context, event)
        except Exception:
            # Une erreur ne doit jamais laisser un dessin orphelin : on nettoie et on annule.
            import traceback
            traceback.print_exc()
            widget_draw.remove_handle("stencil")
            try:
                self.icon_textures = []
                remove_icon(self.icons)
            except Exception:
                pass
            if context.area:
                context.area.tag_redraw()
            return {'CANCELLED'}

    def _modal(self, context, event):
        if context.area:
            context.area.tag_redraw()
        brush = find_brush(context)
        exit = False                                                            # Par defaut, on suppose que le clic ne sera pas hors du widget

#-------------------------------------------------------------------------------
        # A - utilisation du boutons 1 à 10 du widget
        if not self.intuitive_scale:
            if event.type == 'LEFTMOUSE' and event.value == 'PRESS':            # Enregistrement du premier clic souris!
                self.first_mouse = Vector((event.mouse_region_x,event.mouse_region_y))
                self.center_dist = (self.first_mouse-self.center).length        # distance du clic-souris au centre du widget

                if self.center_dist > tab_size[2] + 10: exit = True             # si clic hors du widget, on annule le widget

                self.part = find_part(self)                                     # sinon trouver le boutons cliqué?

                if self.part == 10: self.intuitive_scale = True                 # si c'est le bouton 10, passage au mode intuitif

                self.key_val = '+0'
                first_key_val = True                                            # on arme la 1ere touche de valeur
                self.lmb = True                                                 # on mémorise le clic-gauche

            if event.type == 'MOUSEMOVE' and self.lmb:
                widget_action(self, context, event, brush)                      # si on glisse le clic-souris c'est qu'on déplace le widget

            if event.type == 'LEFTMOUSE' and event.value == 'RELEASE':          # si on lache le clic-gauche c'est que c'est un clic simple
                self.draw_angle = 0                                             # on ré-initie l'angle de rotation du widget
                self.lmb = False                                                # et c'est la fin du clic gauche de la souris


# ------------------------------------------------------------------------------
            # s'il ne s'agit que de touches du clavier numérique!
            if event.type in (key_list + key_sign) and event.value == 'PRESS':
                widget_action_numpad(self, context, event, brush)
#-------------------------------------------------------------------------------
            # s'il s'agit de la touche d'entrer de fonctions
            if event.type in ['RET', 'NUMPAD_ENTER'] and event.value == 'PRESS':
                self.key_val = '+0'
                self.draw_angle = 0
                self.first_key_val = True                                       # mémorise la touche du clavier
#-------------------------------------------------------------------------------
            # s'il s'agit de la touche C
            # réintie les valeurs par défaut
            if event.type == 'C' and event.value == 'PRESS':
                clear_value(self, context, event, brush)



#-------------------------------------------------------------------------------
        # B - utilisation du boutons 11 pour dessiner des vecteurs 2D bleu et rouge
        else:
            if event.type == 'LEFTMOUSE' and event.value == 'PRESS':
                self.lmb = True                                                 # 1er clic du bouton-gauche de la souris
                # tab_point enregistre le 1er vecteur rouge
                v1 = (event.mouse_region_x,event.mouse_region_y)                # ajoute la positions du clic souris de départ
                self.tab_point.append(Vector(v1))
                v2 = (event.mouse_region_x,event.mouse_region_y)
                self.tab_point.append(Vector(v2))                               # ajoute la positions du clic arrivée


            if event.type == 'MOUSEMOVE' and self.lmb:                          # si le clic-souris gauche glisse, tournant autour du centre
                eX = event.mouse_region_x
                eY = event.mouse_region_y
                if len(self.tab_point) == 2:                                    # s'il y a déjà deux point-souris, chgt du 2e
                    self.tab_point[1] = Vector((eX,eY))
                if len(self.tab_point) == 4:                                    # s'il y a déjà quatre point-souris, chgt du 4e
                    self.tab_point[3] = Vector((eX,eY))


            if event.type == 'LEFTMOUSE' and event.value == 'RELEASE':          # fin de l'enregistrement souris par le relevé du bouton
                self.lmb = False
                if len(self.tab_point) >= 4:                                    # s'il y a au moins 4 points
                    v1 = self.tab_point[1] - self.tab_point[0]
                    v2 = self.tab_point[3] - self.tab_point[2]
                    # modif de la proportion grace à x uniquement
                    if v2.x != 0:
                        propx = v1.x / v2.x
                        self.scale *= abs(propx)                            # chgt de l'echelle selon x de l'image
                        brush.stencil_dimension *= abs(propx)                   # Echelle du stencil selon propx
                        self.tab_point = []                                     # on vide les points des clics
                        self.intuitive_scale = False                            # on ré-initie le mode intuitif au defaut
                    else:
                        print('You must draw two lines with your cursor, please')


#-------------------------------------------------------------------------------
        # déplacement de la position du stencil (la position (x,y) du widget au repère de l'écran)
        brush.stencil_pos = self.center + rotate_point(mul_v2v2(self.origine,self.scale), degrees(brush.texture_slot.angle))

        ret = 'RUNNING_MODAL'                                                   # poursuite des clics de la fonction intuitive


################################ Arrêt du widget ###############################
        if event.type in ['RIGHTMOUSE','Q'] and event.value == 'PRESS' or exit:
            global tab_first_time                                               # initialisation du tab_first_time
            for i in range(len(tab_first_time)):
                if tab_first_time[i][0] == brush:
                    tab_first_time[i][1] = Vector((brush.stencil_pos.x,brush.stencil_pos.y)) - self.center
                    tab_first_time[i][2] = degrees(brush.texture_slot.angle)
                    tab_first_time[i][3] = self.scale

            self.icon_textures = []
            remove_icon(self.icons)                                             # effacage des icones des boutons
            self.tab_point = []                                                 # effacage des points
            widget_draw.remove_handle("stencil")        # effacage du modal
            ret = 'FINISHED'                                                    # fin du modal

        return {ret}

    # EXECUTION AVEC MODALS -> INVOKE()) toujours en {'RUNNING_MODAL'}
    def invoke(self, context, event):
        brush = find_brush(context)
        brush.texture_overlay_alpha = int(round(clamp(0, brush.texture_overlay_alpha, 50)))
        bX = brush.stencil_pos.x            # position x du stencil
        bY = brush.stencil_pos.y            # position y du stencil
        sX = brush.stencil_dimension.x      # largeur x du stencil
        sY = brush.stencil_dimension.y      # hauteur y du stencil
        bA = brush.texture_slot.angle       # angle de la texture du stencil
        img = brush.texture_slot.texture.image

        # transformation en vecteur de la taille et de l'échelle de l'image du stencil
        try:
            ratio = img.size[1]/img.size[0]
            self.img_size = Vector((256,256*ratio))
        except:
            self.img_size = Vector((256, 256))
        self.scale = Vector((sX/self.img_size.x, sY/self.img_size.y))


        #-----------------------------------------------------------------------# initialisation des variables
        first_time = True
        global tab_first_time
        for b, c, a, s in tab_first_time:
            if b == brush:
                deplt = mul_v2v2(rotate_point(c,degrees(bA)-a),div_v2v2(self.scale,s))
                self.center = Vector((bX,bY)) - deplt
                first_time = False
        if first_time:                                                          # premier emploi:
            self.center = Vector((bX,bY))                                       # le clic devient le center du widget
            self.origine = Vector((0,0))                                         # initialisation de l'origine du widget
            tab_first_time.append([brush,Vector((bX,bY)),degrees(bA),self.scale])# enregistrement de la situation avec 'tab_first_time'
        else:                                                                   # sinon mise à jour simplement du vecteur 'Origine'
            self.origine = div_v2v2(rotate_point(Vector((bX,bY)) - self.center, -degrees(bA)), self.scale)

        self.icons, self.icon_textures = load_icon()
        widget_draw.set_icons("stencil", self.icons)                                                # chargt des icones
        self.tab_point = []                                                     # init des point de clics
        #-----------------------------------------------------------------------

        args = (draw_callback_px, (self, context), 'WINDOW', 'POST_PIXEL')
        self._handle_draw = widget_draw.add_handle("stencil", args[0], args[1])                  # ajout de la fnc de dessin du widget à la class
        context.window_manager.modal_handler_add(self)                          # ajout du modal au gestionnaire de fenêtres

        return {'RUNNING_MODAL'}
