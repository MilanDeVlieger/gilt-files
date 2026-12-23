import sys; from PIL import Image,ImageDraw,ImageFont
i=Image.open(sys.argv[1]).convert('RGB').resize((2560,1440),Image.LANCZOS); d=ImageDraw.Draw(i)
def line(t,f,y,c,tr):
    F=ImageFont.truetype(f,tr[0]); w=sum(F.getlength(x) for x in t)+tr[1]*(len(t)-1); x=1280-w/2
    for q in t: d.text((x,y),q,font=F,fill=c,anchor='ls'); x+=F.getlength(q)+tr[1]
    return w
w=line('GILT FILES','BarlowCondensed-SemiBold.ttf',745,(255,214,140),(215,16))
line('TRUE HEISTS AND ESCAPES, IN METAL','BarlowCondensed-Medium.ttf',842,(214,222,232),(58,5)); print(w)
i.save(sys.argv[2],quality=94); i.crop((507,508,2053,932)).resize((773,212)).save('safe.png')
