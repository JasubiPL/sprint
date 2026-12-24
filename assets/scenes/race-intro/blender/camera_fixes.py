"""
camera_fixes.py - Corrige dos camaras de la coreografia (Blender 5.2)

Tomas 171-245 (el 750S salia cortado) y 546-620 (el semaforo tapaba los autos).
Se ejecuta en la escena abierta despues de race_choreography.py, que debe estar
en la misma carpeta que este script. Solo cambia claves de "Camera"; no guarda ni renderiza.
Si se vuelve a aplicar la coreografia, hay que ejecutarlo otra vez.
"""
import bpy,runpy
from pathlib import Path
from bpy_extras import anim_utils
NUEVAS={
 171:(False,[(171,(26.5,0.8,3.9),(4.0,0.6,0.4),33),(245,(28.0,1.4,3.9),(5.0,0.9,0.4),33)]),
 546:(False,[(546,(20.0,-3.5,9.5),(5.0,0.0,0.0),32),(574,(21.0,-1.6,7.4),(5.0,0.1,0.0),29),
             (600,(16.5,0.5,4.7),(3.5,0.2,0.2),28),(620,(14.5,0.8,4.5),(3.0,0.2,0.3),28)]),
}


def ajustar(ruta_coreo, nuevas=None):
    c=runpy.run_path(ruta_coreo,run_name="coreo")
    if nuevas: c["CAMARAS"].update(nuevas)
    ref,au=c["calcular"](); cam=c["calcular_camara"](ref)
    err,_=c["comprobar_calculo"](ref,au,cam); assert not err,err[:5]
    sc=bpy.data.scenes["Scene"]; o=sc.objects["Camera"]
    tramos=[t[:2] for t in c["TOMAS"]]; tocadas={}
    def poner(d,ruta,i,vals):
        ad=d.animation_data; fc=anim_utils.action_get_channelbag_for_slot(ad.action,ad.action_slot).fcurves.find(ruta,index=i)
        cl=c["con_cortes"](vals); assert len(cl)==len(fc.keyframe_points),(ruta,i)
        for p,(t,v) in zip(fc.keyframe_points,cl):
            assert abs(p.co[0]-t)<1e-3
            if abs(p.co[1]-v)>1e-4:
                a=next(a for a,b in tramos if a-.5<=t<=b+.5); tocadas[a]=max(tocadas.get(a,0),abs(p.co[1]-v)); p.co=(p.co[0],v)
        fc.update()
    for i in range(3):
        poner(o,"location",i,{f:k[0][i] for f,k in cam.items()}); poner(o,"rotation_euler",i,{f:k[1][i] for f,k in cam.items()})
    poner(o.data,"lens",0,{f:k[2] for f,k in cam.items()})
    print("TOMAS CAMBIADAS",{k:round(v,3) for k,v in tocadas.items()}); return tocadas


if __name__=="__main__":
    ajustar(str(Path(__file__).resolve().parent/"race_choreography.py"), NUEVAS)
