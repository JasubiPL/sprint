"""Descarga materiales y cielo CC0 desde Poly Haven a la carpeta indicada."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import sys
from urllib.request import Request, urlopen

def fetch(url):
    with urlopen(Request(url,headers={'User-Agent':'Sprint-SierraAlta/1.0'}),timeout=150) as response:
        return response.read()

def load(asset):
    url=asset['url']
    if not url.startswith('https://dl.polyhaven.org/'):
        raise ValueError(url)
    dest=root/url.rsplit('/',1)[1]
    if dest.exists() and dest.stat().st_size==asset['size']:
        return
    data=fetch(url)
    if len(data)!=asset['size']:
        raise ValueError('Descarga incompleta: '+url)
    dest.write_bytes(data)

if __name__=='__main__':
    root=Path(sys.argv[1])
    root.mkdir(parents=True,exist_ok=True)
    jobs=[]
    for name in ('asphalt_track','driving_school','rock_face_03','forest_ground_04'):
        entry=json.loads(fetch('https://api.polyhaven.com/files/'+name))
        if 'hdri' in entry:
            jobs.append(entry['hdri']['8k']['hdr'])
        else:
            size='4k' if name=='asphalt_track' else '2k'
            jobs.extend(entry[key][size]['jpg'] for key in ('Diffuse','Rough','Displacement'))
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(load,jobs))
