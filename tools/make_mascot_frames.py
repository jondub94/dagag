"""Bygger dagag/mascot/frames_data.py från POSES/pose_01..48.png (utvecklarverktyg, kräver Pillow).

Kör:  python3 tools/make_mascot_frames.py <mapp med pose_XX.png>
Varje pose blir rader av celler (tecken, förgrund, bakgrund) med bara ▀▄▌▐█ och mellanslag,
så att alla vanliga terminaltypsnitt kan visa dem.
"""
import base64, json, sys, zlib, os
sys.path.insert(0, os.path.dirname(__file__))
import _quad as quad, _safe as safe, _render as render
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from dagag.mascot.poses import POSE_NAMES

PAL = render.PAL
GLYPHS = " ▀▄▌▐█"

def vhalf(px):
    out = [[max((px[y][x], px[y + 1][x] if y + 1 < len(px) else px[y][x]), key=PAL.index)
            for x in range(len(px[0]))] for y in range(0, len(px), 2)]
    if len(out) % 2:
        out.append([PAL[0]] * len(out[0]))
    return out

def main(src):
    frames = {}
    for i, name in enumerate(POSE_NAMES, 1):
        rows, _ = safe.cells(vhalf(quad.native(os.path.join(src, f"pose_{i:02d}.png"))))
        frames[name] = [bytes(GLYPHS.index(ch) * 36 + PAL.index(fg) * 6 + PAL.index(bg)
                              for ch, fg, bg in r).hex() for r in rows]
    blob = base64.b64encode(zlib.compress(json.dumps(frames).encode(), 9)).decode()
    lines = [blob[i:i + 76] for i in range(0, len(blob), 76)]
    out = os.path.join(os.path.dirname(__file__), "..", "dagag", "mascot", "frames_data.py")
    with open(out, "w", encoding="utf-8") as f:
        f.write('"""Genererad av tools/make_mascot_frames.py. Redigera inte för hand."""\n\n')
        f.write("PALETTE = " + repr(tuple(PAL)) + "\n")
        f.write("GLYPHS = " + repr(GLYPHS) + "\n")
        f.write("DATA = (\n" + "".join(f'    "{l}"\n' for l in lines) + ")\n")
    print(out, len(blob))

if __name__ == "__main__":
    main(sys.argv[1])
