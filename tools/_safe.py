import _quad as quad, _render as render
from collections import Counter
PAL=render.PAL; BG=PAL[0]
# masks over (UL,UR,LL,LR); only glyphs found in Consolas/Lucida/most fonts
GLYPHS={0b0000:' ',0b0011:'▀',0b1100:'▄',0b1111:'█',0b0101:'▌',0b1010:'▐'}
def cells(px):
    rows=[];H=len(px);W=len(px[0]);shown=[[None]*W for _ in range(H)]
    for y in range(0,H,2):
        row=[]
        for x in range(0,W,2):
            q=[px[y][x],px[y][x+1],px[y+1][x],px[y+1][x+1]]
            best=None
            cols=list(set(q))
            pairs=[(a,b) for a in cols for b in cols] or [(q[0],q[0])]
            for m,ch in GLYPHS.items():
                for fg,bg in pairs:
                    disp=[fg if (m>>k)&1 else bg for k in range(4)]
                    err=sum(sum((i-j)**2 for i,j in zip(d,o)) for d,o in zip(disp,q))
                    # prefer brighter pixels being kept (outlines)
                    err+=sum(1500 for d,o in zip(disp,q) if PAL.index(o)>PAL.index(d))
                    if best is None or err<best[0]: best=(err,ch,fg,bg,disp)
            _,ch,fg,bg,disp=best
            row.append((ch,fg,bg))
            for k,(dy,dx) in enumerate(((0,0),(0,1),(1,0),(1,1))): shown[y+dy][x+dx]=disp[k]
        rows.append(row)
    return rows,shown
