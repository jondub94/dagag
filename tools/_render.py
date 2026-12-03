from PIL import Image
import sys, html
PAL=[(2,12,4),(10,47,18),(21,94,34),(43,209,70),(65,255,90),(184,255,192)]
BG=PAL[0]
def near(c):
    return min(PAL,key=lambda p:sum((a-b)**2 for a,b in zip(p,c[:3])))
def load(path, width):
    im=Image.open(path).convert('RGB')
    im=im.resize((im.width//4, im.height//4), Image.NEAREST)  # native 200x150
    g=im.convert('L').point(lambda v:255 if v>40 else 0)
    x0,y0,x1,y1=g.getbbox()
    im=im.crop((max(0,x0-1),max(0,y0-1),x1+1,y1+1))
    h=round(im.height*width/im.width); h+=h%2
    im=im.resize((width,h), Image.BOX)
    return [[near(im.getpixel((x,y))) for x in range(width)] for y in range(h)]
def rows(px):
    for y in range(0,len(px),2):
        yield [(px[y][x],px[y+1][x]) for x in range(len(px[0]))]
def ansi(px):
    out=[]
    for r in rows(px):
        s=''
        for t,b in r:
            if t==BG and b==BG: s+='\x1b[0m '
            else: s+=f'\x1b[38;2;{t[0]};{t[1]};{t[2]}m\x1b[48;2;{b[0]};{b[1]};{b[2]}m▀'
        out.append(s+'\x1b[0m')
    return '\n'.join(out)
def htmlblock(px):
    lines=[]
    for r in rows(px):
        lines.append(''.join(f'<span style="color:rgb{t};background:rgb{b}">▀</span>' for t,b in r))
    return '<br>'.join(lines)
