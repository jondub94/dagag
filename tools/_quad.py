from PIL import Image
from collections import Counter
import _render as render
PAL=render.PAL; BG=PAL[0]
QUAD=" ▘▝▀▖▌▞▛▗▚▐▜▄▙▟█"
def native(path):
    im=Image.open(path).convert('RGB')
    im=im.resize((im.width//4, im.height//4), Image.NEAREST)
    g=im.convert('L').point(lambda v:255 if v>40 else 0); x0,y0,x1,y1=g.getbbox()
    im=im.crop((x0,y0,x1,y1))
    W=im.width+im.width%2; H=im.height+im.height%2
    out=Image.new('RGB',(W,H),BG); out.paste(im,(0,0))
    return [[render.near(out.getpixel((x,y))) for x in range(W)] for y in range(H)]
def cells(px):
    """returns rows of (char, fg, bg) and the exact pixels they display"""
    H=len(px); W=len(px[0]); rows=[]
    shown=[[None]*W for _ in range(H)]
    for y in range(0,H,2):
        row=[]
        for x in range(0,W,2):
            q=[px[y][x],px[y][x+1],px[y+1][x],px[y+1][x+1]]
            c=Counter(q)
            if len(c)==1:
                fg=bg=q[0]
            else:
                top=sorted(c,key=lambda p:(-c[p],-PAL.index(p)))[:2]
                bg,fg=sorted(top,key=PAL.index)   # darker = bg
            def pick(p):
                if p==fg: return 1
                if p==bg: return 0
                d=lambda a:sum((i-j)**2 for i,j in zip(a,p))
                return 1 if d(fg)<d(bg) else 0
            bits=[pick(p) for p in q]
            m=bits[0]*1+bits[1]*2+bits[2]*4+bits[3]*8
            row.append((QUAD[m],fg,bg))
            for k,(dy,dx) in enumerate(((0,0),(0,1),(1,0),(1,1))):
                shown[y+dy][x+dx]=fg if bits[k] else bg
        rows.append(row)
    return rows,shown
def ansi(rows):
    out=[]
    for r in rows:
        s=''
        for ch,fg,bg in r:
            if ch==' ' and bg==BG: s+='\x1b[0m '
            else: s+=f'\x1b[38;2;{fg[0]};{fg[1]};{fg[2]}m\x1b[48;2;{bg[0]};{bg[1]};{bg[2]}m{ch}'
        out.append(s+'\x1b[0m')
    return '\n'.join(out)+'\n'
def sim(shown,cell=(8,16)):
    """terminal look: each pixel = half a cell wide/high"""
    H=len(shown); W=len(shown[0]); pw,ph=cell[0]//2,cell[1]//2
    im=Image.new('RGB',(W*pw,H*ph))
    for y in range(H):
        for x in range(W):
            im.paste(shown[y][x],(x*pw,y*ph,(x+1)*pw,(y+1)*ph))
    return im
def sixel(px,scale=2):
    H=len(px)*scale; W=len(px[0])*scale
    s='\x1bPq"1;1;%d;%d'%(W,H)
    for i,c in enumerate(PAL):
        s+='#%d;2;%d;%d;%d'%(i,*(round(v*100/255) for v in c))
    for band in range(0,H,6):
        for ci in range(len(PAL)):
            line=''; any_=False
            for x in range(W):
                v=0
                for b in range(6):
                    y=band+b
                    if y<H and PAL.index(px[y//scale][x//scale])==ci: v|=1<<b
                if v: any_=True
                line+=chr(63+v)
            if any_: s+='#%d'%ci+line+'$'
        s+='-'
    return s+'\x1b\\\n'
