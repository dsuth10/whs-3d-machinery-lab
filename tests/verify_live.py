"""Compare the public WHS files with a fresh Hostinger download or a saved capture."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageChops, ImageStat
import argparse, subprocess

root=Path(__file__).resolve().parents[1]
site=root.parents[1]/'Code Projects/douglassutherland.com/site/whs'
args=argparse.ArgumentParser()
args.add_argument('--allow-recompressed-jpeg',action='store_true')
args.add_argument('--capture',type=Path,help='Read an existing folder of downloaded files')
opt=args.parse_args()
capture=opt.capture or root/'output/live-check'
paths=subprocess.check_output(['git','ls-files','-z','--','.'],cwd=site).decode().strip('\0').split('\0')

def verify(name):
    original,served=site/name,capture/name
    if not opt.capture:
        served.parent.mkdir(parents=True,exist_ok=True)
        url='https://douglassutherland.com/whs/'+name.removesuffix('index.html')
        subprocess.run(['curl.exe','-fsSL','--retry','1','--max-time','60',url,'-o',str(served)],check=True)
    a,b=original.read_bytes(),served.read_bytes()
    if a==b:return True
    if original.suffix in ('.js','.css','.html','.json','.txt'):
        return a.replace(b'\r\n',b'\n')==b.replace(b'\r\n',b'\n')
    if original.suffix in ('.jpg','.png'):
        with Image.open(original) as src, Image.open(served) as dst:
            if src.size==dst.size and src.convert('RGBA').tobytes()==dst.convert('RGBA').tobytes():return True
            if opt.allow_recompressed_jpeg and original.suffix=='.jpg' and dst.format=='JPEG':
                expected=src.convert('RGB')
                if src.size!=dst.size:
                    if name not in ('side-curled.jpg','side-curl-start.jpg') or dst.size!=(1600,900) or src.size!=(1920,1080):return False
                    expected=expected.resize(dst.size,Image.Resampling.LANCZOS)
                rms=ImageStat.Stat(ImageChops.difference(expected,dst.convert('RGB'))).rms
                print(name,src.size,'to',dst.size,'max channel RMS',round(max(rms),3))
                return max(rms)<5
    return False

with ThreadPoolExecutor(4) as workers:
    failed=[name for name,ok in zip(paths,workers.map(verify,paths)) if not ok]
print(len(paths)-len(failed),'of',len(paths),'files verified',failed)
if failed:raise SystemExit(1)
