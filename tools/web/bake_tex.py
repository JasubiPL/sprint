"""Hornea cielo, asfalto, cesped, concreto y hojas del juego web. uso: bake_tex.py CARPETA"""
import sys
OUT=sys.argv[1].rstrip('/')+'/'
import numpy as np, cv2
rng=np.random.default_rng(11)
def fn(n,beta,lo=1,seed=None,ax=1,ay=1):
    r=np.random.default_rng(seed) if seed is not None else rng
    f=np.fft.fftfreq(n)*n; k=np.sqrt((f[None]*ax)**2+(f[:,None]*ay)**2); k[0,0]=1
    a=np.where(k<lo,0,k**(-beta/2)); z=np.fft.ifft2(np.fft.fft2(r.standard_normal((n,n)))*a).real
    return ((z-z.mean())/z.std()).astype('f4')
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def save(p,a,q=88): cv2.imwrite(OUT+p,cv2.cvtColor(np.clip(a*255,0,255).astype('u1'),cv2.COLOR_RGB2BGR),[cv2.IMWRITE_JPEG_QUALITY,q])
def normal(h,s):
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*s; dy=(np.roll(h,-1,0)-np.roll(h,1,0))*s; l=np.sqrt(dx*dx+dy*dy+1); return np.stack([-dx/l,dy/l,1/l],-1)*.5+.5
# ---- cielo
W,H=4096,2048; u=(np.arange(W)+.5)/W; v=(np.arange(H)+.5)/H
az=(u-.5)*2*np.pi; el=(.5-v)*np.pi; X=(np.cos(el)[:,None]*np.cos(az)[None]).astype('f4'); Z=(np.cos(el)[:,None]*np.sin(az)[None]).astype('f4'); Y=np.repeat(np.sin(el)[:,None],W,1).astype('f4')
sa,se=np.radians(222),np.radians(31); S=np.array([np.cos(se)*np.cos(sa),np.sin(se),-np.cos(se)*np.sin(sa)]); print('SUN',S)
mu=X*S[0]+Y*S[1]+Z*S[2]; y=np.clip(Y,0,1)
def mixc(a,b,t): return a*(1-t[...,None])+b*t[...,None]
c=lambda *k:np.array(k,'f4')
hor=mixc(c(.62,.60,.66),c(1.25,.80,.48),np.clip(mu*.5+.5,0,1)**2.2)
mid=mixc(c(.24,.40,.66),c(.62,.60,.62),np.clip(mu,0,1)**3)
sky=mixc(hor,mid,ss(0,.30,y)); sky=mixc(sky,np.broadcast_to(c(.075,.20,.46),sky.shape),ss(.15,.95,y))
g=np.clip(mu,0,1); sky+=c(1,.72,.42)*(.55*g**24+.9*g**180)[...,None]+c(1,.9,.7)*(6*ss(.99955,.99985,mu))[...,None]
n1=fn(2048,3.3,2,5); n2=fn(2048,2.6,24,6); n3=fn(2048,3.2,2,7,ax=1,ay=2.6)
def layer(h,sc,noise,ox=0,oy=0):
    t=h/np.maximum(Y+.035,.02); px=(X*t*sc+ox)%2048; pz=(Z*t*sc+oy)%2048
    return cv2.remap(noise,px.astype('f4'),pz.astype('f4'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
fade=ss(.015,.14,Y)
cum=n1*.85+n2*.42; d=ss(.25,1.5,layer(1,190,cum)); dl=ss(.25,1.5,layer(1,190,cum,S[0]*26,S[2]*26))
lit=np.exp(-dl*1.7)*(1-.35*d); cloud=mixc(np.broadcast_to(c(.34,.35,.45),sky.shape),mixc(c(1.02,.80,.66),c(1.5,1.08,.74),np.clip(mu,0,1)**2),np.clip(lit,0,1))
cloud+=c(1.1,.75,.42)*((g**14)*(1-d)*1.1)[...,None]
sky=mixc(sky,cloud,d*fade*.93)
cir=ss(.3,2.4,layer(1,75,n3,300,40))*.42*ss(.05,.3,Y); sky=mixc(sky,mixc(c(.95,.80,.76),c(1.4,1.05,.8),g**2),cir)
# sierras lejanas
rg=np.random.default_rng(4)
def ridge(seed,amp,base,p):
    r=np.random.default_rng(seed); s=np.zeros(W)
    for k in range(2,260): s+=np.cos(np.arange(W)*2*np.pi*k/W+r.uniform(0,6.28))*k**(-p)
    return base+amp*s/s.std()
E=np.repeat(el[:,None],W,1)
for sd,am,ba,p,t in((21,.0095,.058,1.25,.80),(22,.0085,.038,1.15,.60),(23,.0055,.021,1.05,.42)):
    m=ss(0,.0022,ridge(sd,am,ba,p)[None]-E); col=mixc(np.broadcast_to(c(.13,.19,.22),sky.shape),hor*c(.86,.88,.95),np.full(E.shape,t,'f4')); sky=mixc(sky,col.astype('f4'),m.astype('f4'))
sky=np.where((Y<0)[...,None],hor*.35+c(.03,.05,.02),sky)
enc=np.clip(sky/2.2,0,1)**(1/2.2); enc+=(rng.random(enc.shape)-.5)/255; save('sky.jpg',enc[:H//2+64],90)
print('sky rows',H//2+64)
# ---- asfalto: 4 m por mosaico
n=1024; ag=np.zeros((n,n),'f4'); tone=np.zeros((n,n),'f4')
for i in range(26000):
    x,yy=rng.integers(0,n,2); r=rng.choice([1,2,2,3,3,4]); h=rng.uniform(.35,1); t=rng.normal(0,1)
    for ox in(0,-n,n) if (x<6 or x>n-6) else (0,):
        for oy in(0,-n,n) if(yy<6 or yy>n-6) else (0,):
            cv2.ellipse(ag,(int(x+ox),int(yy+oy)),(int(r),max(1,int(r*.7))),float(rng.uniform(0,180)),0,360,float(h),-1); cv2.ellipse(tone,(int(x+ox),int(yy+oy)),(int(r),max(1,int(r*.7))),0,0,360,float(t),-1)
ag=cv2.GaussianBlur(ag,(3,3),.7,borderType=cv2.BORDER_WRAP if False else cv2.BORDER_REFLECT); mac=fn(n,2.2,2,9)
col=.42+.055*tone+.05*(ag-.5)+.028*mac; save('asphalt.jpg',np.stack([col*1.01,col,col*.985],-1),86); save('asphalt_n.jpg',normal(ag+.04*mac,1.5),90)
# ---- ruido general RGBA: r macro, g medio, b estrias a lo largo (v)
save('noise.jpg',np.stack([fn(512,2.6,2,31)*.17+.5,fn(512,1.6,6,32)*.17+.5,fn(512,1.4,4,33,ax=.12,ay=3)*.17+.5],-1),92)
# ---- cesped
bl=np.zeros((n,n,3),'f4'); bl[:]=(.13,.19,.06); hh=np.zeros((n,n),'f4')
for i in range(42000):
    x,yy=rng.integers(-10,n+10,2); a=rng.uniform(0,6.28); L=rng.uniform(6,17); q=i/42000; k=rng.uniform(.75,1.2)*(.55+.55*q); dry=rng.random()<.13
    cc=np.array((.46,.42,.20) if dry else (.24,.36,.10))*k
    p=(int(x),int(yy)); e=(int(x+np.cos(a)*L),int(yy+np.sin(a)*L)); cv2.line(bl,p,e,[float(z) for z in cc],2 if rng.random()<.3 else 1,cv2.LINE_AA)
bl*=(1+.05*fn(n,2.4,2,41))[...,None]; save('grass.jpg',bl,86)
# ---- concreto
m1=fn(n,2.3,2,51); m2=fn(n,1.2,20,52); st=fn(n,1.7,3,53,ax=2.5,ay=.22); col=.62+.05*m1+.022*m2-.05*np.clip(st-.6,0,3); pits=ss(2.3,3,fn(n,.7,40,54)); col-=pits*.14
save('concrete.jpg',np.stack([col*1.0,col*.985,col*.95],-1),84)
# ---- hojas (RGBA) dos racimos: frondoso y pino
at=np.zeros((512,1024,4),'f4')
def leafs(x0,kind,cnt):
    for i in range(cnt):
        a=rng.uniform(0,6.28); r=np.sqrt(rng.random())*205; q=i/cnt; x=x0+256+np.cos(a)*r; yy=256+np.sin(a)*r; k=.45+.75*q
        if kind==0:
            L=rng.uniform(13,24); an=rng.uniform(0,180); cc=np.array((.30,.40,.12))*k*rng.uniform(.8,1.2); cv2.ellipse(at,(int(x),int(yy)),(int(L),int(L*.48)),an,0,360,(*cc.tolist(),1.),-1,cv2.LINE_AA)
        else:
            an=a+rng.normal(0,.35); L=rng.uniform(40,75); cc=np.array((.17,.29,.13))*k*rng.uniform(.8,1.2); p=np.array((x,yy)); d=np.array((np.cos(an),np.sin(an))); nrm=np.array((-d[1],d[0]))
            for t in np.linspace(0,1,13):
                b=p+d*L*t; w=16*(1-t*.6)
                for s in(-1,1): e=b+d*7+nrm*s*w; cv2.line(at,tuple(int(z) for z in b),tuple(int(z) for z in e),(*cc.tolist(),1.),2,cv2.LINE_AA)
leafs(0,0,620); leafs(512,1,330)
al=at[...,3]; rgb=at[...,:3]; base=np.zeros_like(rgb); base[:,:512]=(.2,.27,.09); base[:,512:]=(.11,.19,.09); rgb=np.where(al[...,None]>.02,rgb/np.maximum(al[...,None],.02),base)
out=np.dstack([rgb[...,::-1],al]); cv2.imwrite(OUT+'leaves.png',np.clip(out*255,0,255).astype('u1'))
