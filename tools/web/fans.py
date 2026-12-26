"""Descarga los modelos CC0 de Mint usados en Sierra Alta."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import subprocess

manifest = Path(__file__).resolve().parents[2] / 'web' / 'js' / 'fan-models.js'
names = re.findall(r'"([a-z-]+)"', manifest.read_text(encoding='utf8'))
folder = Path(__file__).resolve().parents[2] / 'web' / 'fans'
folder.mkdir(exist_ok=True)

def get(url):
    return subprocess.check_output(['curl','-fsSL','--retry','2','--max-time','45',url])

def download(name):
    target = folder / (name+'.glb')
    if target.exists():
        return
    page = get('https://mint.gg/free-3d-models/'+name).decode().replace(chr(92),'')
    url = re.search(r'"glbUrl":"(https://cdn\.mint\.gg/owned-artifacts/[0-9a-f]+)"',page)
    if not url or 'CC0' not in page:
        raise ValueError(name)
    data = get(url[1])
    if data[:4] != b'glTF':
        raise ValueError(name)
    target.write_bytes(data)
    print(name,len(data))

if __name__ == '__main__':
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(download,names))
