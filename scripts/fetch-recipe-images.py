"""Resolve reviewed recipe-specific search candidates to local optimized image assets.
Input candidate file is a temporary research artifact; final attributions are tracked.
"""
import concurrent.futures, hashlib, io, json, pathlib, re, threading, urllib.request, sys
from PIL import Image, ImageOps
ROOT=pathlib.Path(__file__).resolve().parents[1]
source=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'scripts/recipe-image-sources.json'
raw=json.loads(source.read_text())
rows=raw if isinstance(raw,list) else [{'id':key,'name':e['name'],'candidates':[{'url':e['originalImage'],'source':e['source'],'title':e['sourceTitle']}]} for key,e in raw.items()]
preferred={'berry-oats':1,'potato-pepper':1,'extra-13':4,'extra-16':2,'extra-25':3,'extra-47':3,'extra-61':4,'extra-62':1,'extra-71':1,'extra-74':2,'extra-87':2,'extra-95':2,'extra-107':4}
for r in rows:
 if r['id']=='extra-103':r['candidates'].insert(0,{'url':'https://p1.itc.cn/q_70/images03/20210918/a3500559b20c4733ba829f28edf9aa78.png','source':'https://www.sohu.com/a/490741107_121119043','title':'蒸馒头，一斤面粉放多少水？','caption':'Homemade Steamed Mantou Buns'})
banned=re.compile(r'nipic|nximg|ibaotu|redocn|shutterstock|istock|alamy|vcg\.com|freepik|depositphotos|stock\.adobe|pngtree|rawpixel|miao333',re.I)
seen=set();lock=threading.Lock();out=ROOT/'dist/recipe-images';out.mkdir(exist_ok=True)
def download(r):
 candidates=r['candidates'][:];i=preferred.get(r['id'],0)
 if i<len(candidates):candidates.insert(0,candidates.pop(i))
 errors=[]
 for c in candidates:
  if banned.search(c['url']+' '+c['source']):continue
  try:
   url=c['url'].replace('width=%25s','width=1000')
   if not url.startswith('https://'):continue
   request=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
   with urllib.request.urlopen(request,timeout=15) as response:
    blob=response.read(12*1024*1024+1)
   if len(blob)>12*1024*1024:raise ValueError('image over 12 MB')
   image=Image.open(io.BytesIO(blob));image=ImageOps.exif_transpose(image).convert('RGB')
   if min(image.size)<150:raise ValueError('image too small')
   image.thumbnail((1100,900),Image.Resampling.LANCZOS)
   b=io.BytesIO();image.save(b,'WEBP',quality=85,method=5);data=b.getvalue();sha=hashlib.sha256(data).hexdigest()
   with lock:
    if sha in seen:raise ValueError('duplicate image')
    seen.add(sha)
   path=out/(r['id']+'.webp');path.write_bytes(data)
   return r['id'],{'src':'recipe-images/'+r['id']+'.webp','name':r['name'],'source':c['source'],'sourceTitle':c['title'],'originalImage':url,'caption':c.get('caption',''),'width':image.width,'height':image.height,'sha256':sha}
  except Exception as e:errors.append(type(e).__name__+': '+str(e)[:80])
 return r['id'],{'name':r['name'],'error':errors}
results={}
with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
 for id,result in ex.map(download,rows):
  results[id]=result
  print(json.dumps({'id':id,'name':result['name'],'ok':'src' in result,'source':result.get('sourceTitle'),'errors':result.get('error')},ensure_ascii=False),flush=True)
(ROOT/'scripts/recipe-image-sources.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
print('COMPLETE',sum('src'in r for r in results.values()),'/',len(results),flush=True)
