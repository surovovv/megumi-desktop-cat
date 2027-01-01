"""Draw the original pixel sprites. Run with Pillow to rebuild the six sprite sheets."""
from PIL import Image, ImageDraw, ImageColor

ink = '#482838'
dark = '#9b4935'
stripe = '#c95b2f'
orange = '#f78b38'
light = '#ffb452'
gold = '#ffda82'
cream = '#fff4db'
shade = '#edc6a9'
pink = '#f88380'
rose = '#c75060'
eye = '#392333'
green = '#9cc88a'


def santa_hat(head, frame):
    """Keep the brim on the forehead and let the pom-pom lag behind the ears."""
    result = Image.new("RGBA", head.size)
    result.alpha_composite(head, (0, 4))
    d = ImageDraw.Draw(result)
    red = '#e5283d'
    crimson = '#ab1837'
    snow = '#fffdf5'
    lilac = '#cecce3'
    d.polygon([(9,12),(12,7),(16,3),(20,1),(24,0),(29,1),(34,4),
               (37,8),(37,11),(32,11),(29,9),(30,12)], fill=ink)
    d.polygon([(11,11),(14,7),(18,3),(24,1),(28,2),(33,5),(36,9),
               (35,10),(30,8),(27,7),(28,11)], fill=crimson)
    d.polygon([(12,10),(15,6),(20,3),(24,2),(28,3),(32,5),(34,8),
               (28,6),(25,6),(26,10)], fill=red)
    d.line([(15,7),(20,4),(24,3),(27,4)],fill='#ff7474',width=2)
    d.line([(26,5),(22,7),(22,9)],fill=crimson)
    d.line([(28,6),(30,7),(32,7)],fill='#ff5256')
    # Scalloped fur trim.
    d.polygon([(8,11),(12,9),(16,8),(23,8),(30,9),(34,11),(35,14),
               (33,16),(29,16),(25,14),(17,14),(12,16),(9,16),(7,14)], fill=ink)
    d.polygon([(9,12),(13,10),(17,9),(24,9),(30,10),(33,12),(33,14),
               (31,15),(26,13),(16,13),(11,15),(9,14)],fill=lilac)
    d.polygon([(9,12),(13,10),(17,9),(24,9),(30,10),(32,12),(31,13),
               (25,12),(17,12),(11,14),(9,13)], fill=snow)
    for x,y in [(12,11),(17,10),(23,11),(29,11)]:
        d.rectangle((x,y,x+1,y+1),fill='#eceaf6')
    x = 36 + (0,0,1,1,0,-1,-1,0)[frame]
    y = 9 + (0,1,1,0,0,-1,-1,0)[frame]
    d.ellipse((x-4,y-4,x+4,y+4),fill=ink)
    d.ellipse((x-3,y-3,x+3,y+3),fill=lilac)
    d.ellipse((x-3,y-3,x+2,y+1),fill=snow)
    d.point((x-1,y-2),fill='#ffffff')
    return result


def draw(pose, frame, gaze, head_only=False, rear=False, *, hat=False):
    image = Image.new("RGBA", (52, 52))
    d = ImageDraw.Draw(image)
    def poly(color, *points):
        d.polygon(points, fill=color)
    def line(color, *points):
        d.line(points, fill=color)
    def box(color, x, y, w=1, h=1):
        d.rectangle((x, y, x+w-1, y+h-1), fill=color)

    wave = (0, 1, 2, 1, 0, -1, -2, -1)[frame]
    asleep = pose == 'sleep'
    low = pose == 'crouch'
    hanging = pose == 'drag'
    washing = pose == 'wash'
    swatting = pose == 'swat'
    up = pose == 'look'
    jump = pose == 'jump'
    pleased = pose == 'pet'
    bob = int(wave > 0)
    # Tail with a curved, striped tip
    if not asleep:
        tip = 18 + wave + 4*low
        x = 44 + wave
        path = [(29,42), (37,45), (43,43), (46,39), (46,31), (x,tip+4)]
        for color, width in [(ink, 10), (dark, 8), (orange, 6)]:
            d.line(path, fill=color, width=width, joint="curve")
            d.ellipse((x-width//2,tip+4-width//2,x+width//2-1,tip+3+width//2), fill=color)
        for offset in (6, 11):
            cx = round(x+(46-x)*offset/(31-tip-4)) if tip+4+offset < 31 else 46
            y = min(tip+4+offset, 36)
            box(stripe,cx-3,y,6,2)
        box(stripe,39,41,2,6)
        box(gold,x-2,tip+2,4,2)
        box(light,x-3,tip+4,5,2)
        box(light,44,37,2,3)

    if asleep:
        poly(ink,(11,39),(19,29),(26,26),(36,26),(43,30),(47,36),(47,44),(42,49),(36,51),(12,51))
        poly(orange,(14,39),(21,30),(27,28),(36,28),(42,31),(45,36),(45,43),(40,47),(15,49))
        poly(light,(24,31),(29,28),(36,28),(41,31),(42,34),(36,32),(25,33))
        for x in (31,36,41):
            line(stripe,(x,29 if x<40 else 32),(x-2,34),(x-2,36))
            line(stripe,(x+1,30 if x<40 else 33),(x-1,35))
    else:
        body = 2 if low else 0
        poly(ink,(14,27+body),(29,27+body),(35,34+body),(37,40),(37,45),(34,48),(10,48),(7,45),(7,40),(10,33))
        poly(dark,(14,29),(28,29),(33,34+body),(35,40),(35,45),(33,46),(11,46),(9,44),(9,39),(12,34))
        poly(orange,(13,29),(29,29),(33,35+body),(34,42),(32,45),(12,45),(9,42),(10,36))
        poly(light,(12,33),(28,32),(30,40),(26,45),(14,44),(11,39))
        poly(shade,(14,32),(28,32),(29,41),(26,46),(16,46),(12,41))
        poly(cream,(15,33),(26,33),(27,40),(24,44),(17,44),(14,41))
        for side in (-1,1):
            x = 22+side*12
            line(stripe,(x,37),(x-side*2,38))
            line(stripe,(x,39),(x-side*2,40))
            y = 44 + (wave if hanging else 0)*side
            if hanging or jump:
                line(ink,(x,40),(x+side*2, y+1))
            box(ink,x-3,y-2,7,6)
            box(ink,x-2,y+4,5)
            box(shade,x-2,y-1,5,4)
            box(cream,x-2,y-1,5,2)
            box(shade,x,y,1,2)

    # Head and ears
    dx = (-4 if asleep else wave if low else 2 if swatting else 0)
    dy = (13+bob if asleep else 7+bob if low else 0 if up else 2+bob)
    head = Image.new('RGBA',(52,52))
    canvas = d
    d = ImageDraw.Draw(head)
    for side in (-1,1):
        flick = int(frame == (2 if side == 1 else 6))
        def ear(color,*points):
            poly(color,*[(22+side*(u+flick*(v<6)),v+flick) for u,v in points])
        ear(ink,(6,8),(10,4),(16,0),(18,0),(20,4),(20,13),(17,18),(9,16))
        ear(orange,(9,9),(12,5),(16,2),(17,2),(18,5),(18,13),(16,15))
        ear(light,(10,9),(13,5),(16,3),(16,5),(12,9))
        ear(dark,(12,9),(16,5),(17,7),(17,12),(15,13))
        ear(pink,(13,9),(16,6),(16,11),(14,12))
        ear(cream,(14,11),(16,9),(16,12),(13,13))
    poly(ink,(4,15),(6,11),(11,7),(16,5),(27,5),(33,7),(38,11),(40,15),(40,21),(42,23),(40,24),(41,26),(37,30),(32,32),(26,33),(17,33),(11,32),(6,30),(3,27),(4,25),(2,23),(4,21))
    poly(dark,(6,14),(11,9),(16,7),(27,7),(32,9),(38,14),(38,21),(40,23),(38,24),(39,26),(35,29),(30,31),(15,31),(9,29),(5,26),(6,24),(4,23),(6,21))
    poly(orange,(6,15),(11,9),(16,7),(27,7),(33,10),(38,15),(38,22),(39,23),(37,24),(38,26),(34,29),(28,30),(15,30),(9,28),(6,26),(7,24),(5,23),(6,22))
    poly(light,(8,14),(13,9),(18,7),(26,7),(32,10),(36,15),(36,22),(33,26),(27,29),(15,29),(9,26),(7,22))
    box(gold,15,8,5,1)
    box(gold,11,10,3,1)
    for side in (-1,1):
        x = 22+side*6
        line(stripe,(x+side*2,8),(x,11),(x,13))
        line(stripe,(x+side*3,9),(x+side,12))
        box(orange,22+side*13,15,2,2)
        line(stripe,(22+side*16,16),(22+side*13,17))
        line(stripe,(22+side*16,19),(22+side*14,20))
    poly(stripe,(19,6),(24,6),(23,11),(22,14),(21,14))
    if rear:
        for side in (-1,1):
            x = 22+side*16
            poly(orange,(x-side*4,9),(x,3),(x+side,5),(x+side,10),(x-side*2,12))
            line(light,(x,4),(x-side*3,8))
            for y in (20,24):
                line(stripe,(x,y),(x-side*5,y+2),(x-side*7,y+2))
                line(stripe,(x,y+1),(x-side*5,y+3))
        poly(orange,(12,25),(22,27),(32,25),(28,30),(16,30))
        return santa_hat(head, frame) if hat else head
    turn = -3 if head_only and gaze[0] < 0 else 0
    poly(shade,(7,24),(12,22),(17,22),(22,20),(26,22),(32,22),(37,25),(34,29),(27,31),(16,31),(10,29))
    poly(cream,(7,24),(11,22),(16,22),(20,20),(24,20),(28,22),(33,22),(37,24),(34,27),(27,30),(16,30),(10,27))
    if turn:
        poly(orange,(33,21),(38,20),(38,25),(35,28),(31,28))
        line(stripe,(38,21),(35,22))
        line(stripe,(38,24),(34,25))
        poly(light,(30,20),(34,21),(33,26),(30,28),(27,27))
        poly(cream,(6,23),(12,22),(14,22),(17,20),(21,20),(26,22),(30,22),(33,24),(31,27),(25,30),(15,30),(9,27))
    for side in (-1,1):
        x = 22+side*8+turn
        y = 18 - 2*up
        if asleep or pleased or pose == 'blink':
            h = -1 if pleased else 1
            line(eye,(x-3,y),(x-2,y+h),(x+2,y+h),(x+3,y))
            box(eye,x-2,y+h+1,5)
        elif pose == 'drowsy' or pose == 'idle':
            box(eye,x-3,y-2,7,2)
            box(eye,x-2,y,5,3)
            box(green,x-1,y+2,3)
            box(cream,x-1,y,2)
        else:
            box(eye,x-3,y-3,7,7)
            box(eye,x-2,y-4,5,9)
            box(green,x-2,y+2,5,2)
            gx,gy = gaze
            box(eye,x-1+gx,y-2+gy,3,5)
            box(cream,x-2+gx,y-2+gy,2,2)
            box(cream,x+1,y+1)
        box(pink,x-2,23,4,1)
        box(rose,x,23)
        root = 22+side*12+turn
        end = max(0,22+side*22+turn)
        mid = max(1,22+side*18+turn)
        line(ink,(root,24),(mid,22),(end,22+int(side>0)))
        line(ink,(root,26),(mid,27),(max(0,22+side*21+turn),29-int(side>0)))
    box(rose,20+turn,22,5,2)
    box(rose,21+turn,24,3)
    box(pink,20+turn,22,5)
    box(cream,21+turn,22)
    line(ink,(22+turn,25),(22+turn,26),(20+turn,27),(18+turn,26))
    line(ink,(22+turn,26),(24+turn,27),(26+turn,26))
    if washing and frame in (2,3,4):
        box(rose,21,27,3,2)
        box(pink,22,28,2)
    if hat:
        head = santa_hat(head, frame)
        dy = max(0, dy-3)
    if head_only:
        return head
    image.alpha_composite(head,(dx,dy))
    d = canvas
    if asleep:
        poly(ink,(16,47),(25,45),(31,42),(36,38),(40,37),(44,40),(44,45),(39,49),(33,51),(19,51))
        poly(orange,(19,48),(26,47),(33,43),(37,40),(40,39),(42,41),(42,44),(37,48),(31,49),(21,49))
        for x,y in [(27,46),(32,43),(37,40)]:
            line(stripe,(x,y),(x+2,y+3))
            line(stripe,(x+1,y),(x+3,y+3))
        box(gold,39,40,2,3)
        box(ink,10,46,8,5)
        box(shade,11,47,6,3)
        box(cream,11,47,5,2)
    else:
        for side in (-1,1):
            x = 22+side*6
            y = 45 + (wave*side if hanging else 0) - 5*jump - 2*low
            if washing and side == 1:
                x = 25+int(wave>0)
                y = 29-wave
            if swatting and side == -1:
                # Lift the sock, reach past the cheek, then tuck it back in.
                x, y = ((16,45),(14,40),(11,34),(8,29),(5,26),(6,28),(10,35),(14,41))[frame]
                for color, width in [(ink,9), (orange,7), (light,4)]:
                    d.line([(16,40),(13,38),(x,y+3)], fill=color, width=width)
                box(ink,x-4,y-1,9,7)
                box(ink,x-3,y-2,7,9)
                box(shade,x-3,y-1,7,7)
                box(cream,x-3,y-1,6,5)
                if 2 <= frame <= 6:
                    box(pink,x-1,y+2,3,2)
                    for toe in (-2,0,2):
                        box(pink,x+toe,y)
                continue
            if hanging:
                x += wave
            top = min(36+4*low,y-4) if not washing or side == -1 else y-2
            box(ink,x-4,top,9,y-top+6)
            box(ink,x-3,y+6,7)
            box(orange,x-3,top,7,y-top+1)
            box(light,x-2,top,4,y-top)
            box(shade,x-3,y,7,6)
            box(cream,x-3,y,6,4)
            box(shade,x-1,y+3,1,2)
            box(shade,x+2,y+3,1,2)
            if washing and side == 1:
                box(pink,x-1,y+1,3,2)
                box(pink,x-2,y)
                box(pink,x+2,y)
    return image


def moving(frame, running, facing, *, hat=False):
    """Draw a full-size head over a hand-animated gait, without resampling."""
    image = Image.new("RGBA", (52, 52))
    d = ImageDraw.Draw(image)
    stride = (0, 1, 2, 1, 0, -1, -2, -1)[frame]
    lift = (0, 1, 3, 4, 3, 1, 0, 0)[frame] if running else (0, 1, 1, 0, 0, 1, 1, 0)[frame]
    rear = facing == 'up'
    side = facing == 'left'
    y = 33 - lift
    sway = (0, 0, 1, 1, 0, 0, -1, -1)[frame]
    if side:
        # The tail follows the hips a beat behind the paws.
        x = 46 + min(0,sway)
        tip = 20 + stride - lift
        path = [(35,y+4),(40,y+4),(44,y+1),(46,y-4),(x,tip+3)]
    else:
        x = 44 + sway
        tip = 19 + stride - lift
        path = [(29,y+7),(38,y+9),(43,y+6),(45,y),(x,tip+4)]
    for color, width in [(ink,10), (dark,8), (orange,6)]:
        d.line(path,fill=color,width=width,joint='curve')
        d.ellipse((x-width//2,tip+4-width//2,x+width//2-1,tip+3+width//2),fill=color)
    d.rectangle((x-2,tip+2,x+1,tip+3),fill=gold)
    d.rectangle((x-3,tip+4,x+2,tip+5),fill=light)
    d.rectangle((x-3,tip+8,x+2,tip+9),fill=stripe)
    if side:
        d.line([(42,y+1),(44,y+5)],fill=stripe,width=2)
    else:
        d.line([(42,y+2),(46,y+6)],fill=stripe,width=2)

    def paw(x, bottom, far, leg):
        top = bottom-5
        if leg:
            origin = x
            if side:
                origin = round((x+(15 if x < 23 else 34))/2)
            for row in range(y+4, top+2):
                center = round(origin + (x-origin)*(row-y-4)/(top+1-y-4))
                d.line([(center-3,row),(center+3,row)],fill=ink)
                d.line([(center-2,row),(center+2,row)],fill=dark if far else orange)
                if not far:
                    d.point((center-1,row),fill=light)
        d.rectangle((x-4,top,x+3,bottom-1),fill=ink)
        d.rectangle((x-3,top-1,x+2,bottom),fill=ink)
        d.rectangle((x-3,top,x+2,bottom-1),fill=shade)
        if not far:
            d.rectangle((x-3,top,x+2,bottom-2),fill=cream)
            d.line([(x-1,bottom-2),(x-1,bottom-1)],fill=shade)
            d.point((x+1,bottom-2),fill=shade)

    if side:
        front = (13, 9, 7, 9, 14, 18, 19, 17) if running else (15, 13, 11, 12, 14, 16, 17, 16)
        back = (31, 35, 40, 41, 38, 34, 30, 29) if running else (34, 36, 38, 37, 35, 33, 32, 33)
        foot = (51, 50, 48, 46, 46, 48, 51, 51) if running else (51, 49, 48, 49, 51, 51, 51, 51)
        other = (frame+4)%8
        paw(front[other]+1, foot[other]-3, True, True)
        hind = frame if running else other
        far_hind = (hind+4)%8
        paw(back[far_hind]-2, foot[far_hind]-3, True, True)
        d.polygon([(10,y-4),(32,y-8),(39,y-5),(42,y),(42,y+7),(39,y+11),
                   (33,y+12),(25,y+10),(16,y+11),(10,y+8)],fill=ink)
        d.polygon([(12,y-4),(33,y-6),(38,y-4),(40,y),(40,y+7),(37,y+9),
                   (33,y+10),(23,y+8),(16,y+9),(12,y+7)],fill=orange)
        d.polygon([(13,y),(31,y-3),(36,y-2),(38,y+1),(37,y+6),(33,y+8),
                   (27,y+7),(19,y+8),(13,y+6)],fill=light)
        d.polygon([(12,y+2),(18,y+3),(21,y+6),(30,y+7),(28,y+9),(18,y+9),
                   (13,y+7)],fill=cream)
        for x in (32,36,39):
            d.line([(x,y-3),(x-1,y+1),(x-1,y+3)],fill=stripe,width=2)
        paw(back[hind],foot[hind],False,True)
        paw(front[frame],foot[frame],False,True)
    else:
        for i in (-1,1):
            paw(22+12*i, y+13 + i*sway, True, False)
        d.polygon([(12,y-6),(31,y-6),(36,y+2),(37,y+8),(33,y+12),
                   (11,y+12),(7,y+8),(8,y+1)],fill=ink)
        d.polygon([(13,y-4),(30,y-4),(34,y+2),(35,y+8),(32,y+10),
                   (12,y+10),(9,y+8),(10,y+1)],fill=orange)
        d.polygon([(12,y),(31,y),(32,y+7),(26,y+10),(16,y+9),(11,y+6)],fill=light)
        if not rear:
            d.polygon([(15,y),(28,y),(29,y+7),(25,y+10),(17,y+10),(14,y+7)],fill=cream)
        for i in (-1,1):
            x = 22+6*i
            bottom = 51 - max(0,i*stride)*(2 if running else 1) - lift//2
            paw(x+i*sway,bottom,False,True)
            if rear:
                d.line([(x-i*3,y+1),(x,y+3)],fill=stripe,width=2)

    head = draw('alert', frame, (-1 if side else 0, 0), head_only=True, rear=rear, hat=hat)
    if side:
        # A small forward lean and a delayed dip at the landing.
        head_y = (3,2,0,0,1,2,3,3)[frame] if running else 2-lift
        if hat:
            head_y = max(0, head_y-1)
        image.alpha_composite(head,(0, head_y))
    else:
        image.alpha_composite(head,(sway, max(0,y-32) if hat else y-31))
    return image


# Each palette replaces only the fur shades, preserving eyes, nose and socks.
palettes = {
    'ginger': (dark, stripe, orange, light, gold),
    'gray': ('#505069','#686a84','#979bb4','#b8bed2','#dee1ee'),
    'black': ('#251d30','#393246','#504b60','#6b667e','#a6a0b9'),
    'white': ('#a6a4b7','#c5c6d6','#e4e6f0','#f5f6fb','#ffffff'),
    'chocolate': ('#693829','#854a36','#a96a4a','#c98e65','#ecbd85'),
    'lilac': ('#73529b','#9366be','#b599e5','#d1b3fa','#e9d8ff'),
}


def build_atlas(hat):
    poses = ['idle','blink','alert','crouch','jump','drowsy','sleep','wash','look','pet','drag']
    atlas = Image.new('RGBA',(52*8,52*26))
    for row, pose in enumerate(poses):
        for frame in range(8):
            gaze = (0,-1 if pose=='look' else 0)
            atlas.alpha_composite(draw(pose,frame,gaze,hat=hat),(frame*52,row*52))
    for index, gaze in enumerate([(x,y) for y in (-1,0,1) for x in (-1,0,1)]):
        if gaze == (0,0):
            continue
        for frame in range(8):
            atlas.alpha_composite(draw('alert',frame,gaze,hat=hat),(frame*52,(11+index-(index>4))*52))
    for gait, running in enumerate((False, True)):
        for direction, facing in enumerate(('left','down','up')):
            for frame in range(8):
                row = 19 + gait*3 + direction
                atlas.alpha_composite(moving(frame,running,facing,hat=hat),(frame*52,row*52))
    for frame in range(8):
        atlas.alpha_composite(draw('swat',frame,(-1,0),hat=hat),(frame*52,25*52))
    return atlas


# The upper half is the original outfit, the lower half has the holiday hat.
plain = build_atlas(False)
atlas = Image.new('RGBA',(plain.width,plain.height*2))
atlas.alpha_composite(plain)
atlas.alpha_composite(build_atlas(True),(0,plain.height))
for key, palette in palettes.items():
    mapping = {ImageColor.getrgb(old): ImageColor.getrgb(new)
               for old,new in zip(palettes['ginger'],palette)}
    skin = atlas.copy()
    skin.putdata([(*mapping.get(pixel[:3],pixel[:3]),pixel[3]) for pixel in atlas.get_flattened_data()])
    skin.save('kitten.png' if key == 'ginger' else f'{key}.png')
