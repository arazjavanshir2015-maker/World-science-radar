#!/usr/bin/env python3
"""World Science Radar v2.1: improved RSS/Atom coverage and Persian translations."""
import http.server, socketserver, urllib.request, urllib.parse, xml.etree.ElementTree as ET, json, time, os, re, html, concurrent.futures
from datetime import datetime, timezone
BASE=os.path.dirname(os.path.abspath(__file__)); PORT=int(os.environ.get('PORT','8000'))
FEEDS=[
 ('electronics','IEEE Spectrum','https://spectrum.ieee.org/rss'),
 ('electronics','arXiv Hardware','https://export.arxiv.org/rss/eess.IV'),
 ('telecom','arXiv Signal Processing','https://export.arxiv.org/rss/eess.SP'),
 ('telecom','arXiv Information Theory','https://export.arxiv.org/rss/eess.IT'),
 ('telecom','IEEE Communications','https://feeds.feedburner.com/IEEECommunications'),
 ('power','arXiv Power and Energy','https://export.arxiv.org/rss/eess.PE'),
 ('power','IEEE PES','https://ieee-pes.org/feed/'),
 ('control','arXiv Systems and Control','https://export.arxiv.org/rss/eess.SY'),
 ('control','Control Engineering','https://www.controleng.com/feed/'),
 ('ai','MIT News AI','https://news.mit.edu/rss/topic/artificial-intelligence2'),
 ('ai','arXiv AI','https://export.arxiv.org/rss/cs.AI'),
 ('physics','ScienceDaily Physics','https://www.sciencedaily.com/rss/matter_energy/physics.xml'),
 ('space','NASA','https://www.nasa.gov/feed/'),
 ('energy','ScienceDaily Energy','https://www.sciencedaily.com/rss/matter_energy/energy.xml'),
 ('universities','MIT News','https://news.mit.edu/rss'),
 ('papers','arXiv Electrical Engineering','https://export.arxiv.org/rss/eess'),
 ('papers','arXiv Computer Science','https://export.arxiv.org/rss/cs'),
 ('papers','Nature Research','https://www.nature.com/subjects/engineering.rss'),
 ('ai','Quanta AI/Science','https://www.quantamagazine.org/feed/'),
]
CAT_NAMES={'electronics':'الکترونیک','telecom':'مخابرات و پردازش سیگنال','power':'مهندسی قدرت','control':'کنترل و سیستم‌ها','ai':'هوش مصنوعی','physics':'فیزیک و ریاضی','space':'فضا و نجوم','energy':'انرژی','universities':'دانشگاه‌ها','papers':'مقالات علمی'}
cache={'time':0,'items':[],'health':[]}; CACHE_SECONDS=300; translation_cache={}
def clean(s):return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]*>',' ',s or ''))).strip()
def atom_parse(root,cat,source):
 out=[]; ns={'a':'http://www.w3.org/2005/Atom'}
 for n in root.findall('.//a:entry',ns)[:15]:
  title=clean(n.findtext('a:title',default='',namespaces=ns)); le=n.find('a:link',ns); link=le.attrib.get('href','') if le is not None else ''
  desc=clean(n.findtext('a:summary',default='',namespaces=ns) or n.findtext('a:content',default='',namespaces=ns)); date=n.findtext('a:published',default='',namespaces=ns) or n.findtext('a:updated',default='',namespaces=ns)
  if title and link:out.append(dict(id=link,cat=cat,category=CAT_NAMES[cat],title=title,english=title,summary=desc[:700],source=source,date=date[:120],url=link,tags=[cat,source],priority='medium'))
 return out
def parse_feed(cat,source,url):
 req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (compatible; WorldScienceRadar/2.1)'})
 with urllib.request.urlopen(req,timeout=12) as res: raw=res.read()
 root=ET.fromstring(raw);out=[]
 for n in root.findall('.//item')[:15]:
  title=clean(n.findtext('title')); link=clean(n.findtext('link')); desc=clean(n.findtext('description') or n.findtext('content:encoded')); date=clean(n.findtext('pubDate') or n.findtext('date'))
  if title and link:out.append(dict(id=link,cat=cat,category=CAT_NAMES[cat],title=title,english=title,summary=desc[:700],source=source,date=date[:120],url=link,tags=[cat,source],priority='medium'))
 if not out:out=atom_parse(root,cat,source)
 return out
def translate(text):
 text=clean(text)
 if not text:return ''
 if text in translation_cache:return translation_cache[text]
 try:
  url='https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=fa&dt=t&q='+urllib.parse.quote(text[:1200])
  req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
  with urllib.request.urlopen(req,timeout=8) as r:data=json.loads(r.read().decode())
  out=''.join(x[0] for x in data[0] if x and x[0]); translation_cache[text]=out or text;return out or text
 except Exception:return text

def fetch_news(force=False):
 if not force and cache['items'] and time.time()-cache['time']<CACHE_SECONDS:return cache['items'],cache['health'],cache['time']
 results=[];health=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
  futures={pool.submit(parse_feed,*f):f for f in FEEDS}
  for future,f in futures.items():
   cat,source,url=f
   try:items=future.result(timeout=14);results.extend(items);health.append({'source':source,'category':cat,'ok':True,'count':len(items),'url':url})
   except Exception as e:health.append({'source':source,'category':cat,'ok':False,'count':0,'url':url,'error':str(e)[:160]})
 unique=[];seen=set()
 for a in results:
  key=a['url']
  if key not in seen:seen.add(key);unique.append(a)
 # Translate the newest 50 cards concurrently; remaining cards retain English text.
 with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
  jobs=[]
  for a in unique[:50]:
   ft=pool.submit(translate,a['title']); fs=pool.submit(translate,a.get('summary','')[:900]) if a.get('summary') else None
   jobs.append((a,ft,fs))
  for a,ft,fs in jobs:
   try:a['title_fa']=ft.result(timeout=10)
   except Exception:a['title_fa']=a['title']
   try:a['summary_fa']=fs.result(timeout=10) if fs else ''
   except Exception:a['summary_fa']=a.get('summary','')
 for a in unique[50:]:a['title_fa']=a['title'];a['summary_fa']=a.get('summary','')
 if unique or not cache['items']:cache['items']=unique;cache['time']=time.time()
 cache['health']=health;return cache['items'],health,cache['time']
class Handler(http.server.SimpleHTTPRequestHandler):
 def __init__(self,*args,**kwargs):super().__init__(*args,directory=BASE,**kwargs)
 def send_json(self,status,data):
  body=json.dumps(data,ensure_ascii=False).encode();self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
 def do_GET(self):
  path=self.path.split('?',1)[0]
  if path=='/api/news':
   try:items,health,updated=fetch_news('refresh=1' in self.path);self.send_json(200,{'items':items,'sources':health,'updated':datetime.fromtimestamp(updated,timezone.utc).isoformat(),'cached':False})
   except Exception as e:self.send_json(502,{'error':'Feed retrieval failed','detail':str(e),'items':[]})
  elif path=='/api/health':self.send_json(200,{'status':'ok','cache_age':round(time.time()-cache['time'],1) if cache['time'] else None,'items':len(cache['items']),'sources':cache['health']})
  else:
   if path=='/':self.path='/index.html'
   super().do_GET()
 def do_POST(self):
  if self.path=='/api/refresh':items,health,updated=fetch_news(True);self.send_json(200,{'items':items,'sources':health,'updated':datetime.fromtimestamp(updated,timezone.utc).isoformat(),'cached':False})
  else:self.send_json(404,{'error':'Not found'})
 def log_message(self,fmt,*args):print(fmt%args)
class Server(socketserver.ThreadingTCPServer):allow_reuse_address=True
if __name__=='__main__':
 print('World Science Radar v2.1 running on port',PORT)
 with Server(('',PORT),Handler) as httpd:httpd.serve_forever()
