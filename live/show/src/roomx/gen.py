"""聖誕版房間與待機圖：沿用 s02x/gen.py 的產圖函式（.11 codex-image，共用 ~/.cache/cg_jobs 排隊）。
用法 python3 gen.py room_a room_b standby_a standby_b"""
import os, sys, importlib.util
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
spec = importlib.util.spec_from_file_location('xgen', os.path.join(HERE, '../s02x/gen.py')); G = importlib.util.module_from_spec(spec); spec.loader.exec_module(G)
ab = lambda p: 'X/' + os.path.abspath(p)
ROOM = ("Edit reference image 1, an anime background painting of a cozy bedroom studio. Decorate the whole room for Christmas Eve. "
        "Same room, same camera angle, same furniture, and every lamp, plush toy, robot, shelf, cabinet, desk item, bed, stool and pipe stays in the same place with the same shape, pixel-aligned with image 1. Same painting style. ")
DECO = ("A large bushy decorated Christmas tree stands on the floor right of the middle of the picture, in front of the dark cabinets and the left curtain, its trunk at about 58 percent of the picture width, its gold star tip reaching close to the ceiling, "
        "with warm fairy lights, red and gold baubles and wrapped presents around its foot. "
        "Outside the window it is a snowy winter evening: big soft snowflakes falling, snow on the rooftops and on the window sill, many warm lit windows in the city. "
        "A thick green pine garland with red bows, pine cones and warm golden bulbs hangs along the ceiling line together with the existing string lights. A round pine wreath with a red bow hangs in the upper part of the window. "
        "Red and cream knitted stockings hang from the wall shelf, small Santa hats sit on the robots, a red plaid blanket lies on the bed, a few wrapped gifts sit on the floor. ")
LIGHT = {'a': "LIGHT: warm and festive, golden light from the string lights, tree, desk lamp and lanterns fills the room, honey and cream highlights, soft warm brown walls, a gentle blue-violet snowy dusk only outside the window. Bright enough that the whole room reads clearly. ",
         'b': "LIGHT: a glowing Christmas Eve night, warm amber pools of light from the tree, garland and lamps, walls in warm rosy brown, cream bedding, deep pine green and red accents, the snow outside softly bright. Bright enough that the whole room reads clearly. "}
END = "The plain wall above the desk in the middle-left stays empty and calm. Keep important things away from the very top and bottom edges. No people, no characters, no text, no letters."
STAND = ("Edit reference image 1. Keep the same girl with the same face, wink, grin, hair, pose, pointing hand, fingers, size and position, and the same line art and soft anime colouring. The picture is a little taller than image 1: the room simply continues above and below. "
         "Dress her in the Christmas outfit from reference image 2. " + G.OUTFIT + G.HAT + "Her skirt, wrist device and the phone hanging from the strap stay as in image 1. "
         "Turn the room into a warm Christmas room: a decorated Christmas tree with warm lights, red and gold baubles and a gold star in the right background, a pine garland with red bows and golden bulbs along the top, a pine wreath, falling snow and snowy rooftops outside the window on the left instead of the moonlit night, wrapped presents, a red and cream knitted blanket and cushions on the sofa. "
         "The pixel cat neon sign on the wall stays in its place and glows warm gold. Warm golden light and cream, red and pine green colours replace the purple and cyan room light; her blue and lavender hair keeps its own colours. The space around the girl stays uncluttered. No text except the ERROR badge.")
for v in 'ab':
    G.P['room_' + v] = ([ab('../room/room-warm.png' if os.path.exists('../room/room-warm.png') else '../room/room-warm.webp')], ROOM + DECO + LIGHT[v] + END)
    G.P['standby_' + v] = ([ab('../../standby.webp'), ab('../s02x/full.png')], STAND)
if __name__ == '__main__':
    with ThreadPoolExecutor(4) as ex: list(ex.map(G.gen, sys.argv[1:]))
