#!/usr/bin/env python3
"""World Science Radar v2: RSS aggregation with source-level health and force refresh."""
import http.server, socketserver, urllib.request, xml.etree.ElementTree as ET, json, time, os, re, html, concurrent.futures
from datetime import datetime, timezone
BASE=os.path.dirname(os.path.abspath(__file__))
PORT=int(os.environ.get('PORT','8000'))
FEEDS=[
 ('electronics','IEEE Spectrum','https://spectrum.ieee.org/rss'),
 ('telecom','IEEE Spectrum Communications','https://spectrum.ieee.org/rss'),
 ('power','IEEE PES','https://ieee-pes.org/feed/'),
 ('control','Control Engineering','https://www.controleng.com/feed/'),
 ('ai','MIT News AI','https://news.mit.edu/rss/topic/artificial-intelligence2'),
 ('physics','ScienceDaily Physics','https://www.sciencedaily.com/rss/matter_energy/physics.xml'),
 ('space','NASA','https://www.nasa.gov/feed/'),
 ('energy','ScienceDaily Energy','https://www.sciencedaily.com/rss/matter_energy/energy.xml'),
 ('universities','MIT News','https://news.mit.edu/rss'),
 ('papers','arXiv Electrical Engineering','https://export.arxiv.org/rss/eess'),
 ('telecom','arXiv Signal Processing','https://export.arxiv.org/rss/eess.SP'),
 ('control','arXiv Systems and Control','https://export.arxiv.org/rss/eess.SY'),
 ('power','arXiv Power','https://export.arxiv.org/rss/eess.PE'),
 ('ai','arXiv AI','https://export.arxiv.org/rss/cs.AI'),
 ('physics','Quanta Magazine','https://www.quantamagazine.org/feed/'),
]
CAT_NAMES={'electronics':'الکترونیک','telecom':'مخابرات و پردازش سیگنال','power':'مهندسی قدرت','control':'کنترل و سیستم‌ها','ai':'هوش مصنوعی','physics':'فیزیک و ریاضی','space':'فضا و نجوم','energy':'انرژی','universities':'دانشگاه‌ها','papers':'مقالات علمی'}
cache={'time':0,'items':[],'health':[]}; CACHE_SECONDS=600

def clean(s):
 return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]*>',' ',s or ''))).strip()
def parse_feed(cat,source,url):
 req=urllib.request.Request(url,headers={'User-Agent':'WorldScienceRadar/2.0 (+RSS aggregator)'})
 with urllib.request.urlopen(req,timeout=9) as res: raw=res.read()
 root=ET.fromstring(raw); out=[]
 for node in root.findall('.//item')[:35]:
  title=clean(node.findtext('title')); link=node.findtext('link') or ''; desc=clean(node.findtext('description')); date=node.findtext('pubDate') or ''
  if title and link: out.append({'id':link,'cat':cat,'category':CAT_NAMES.get(cat,cat),'title':title,'english':title,'summary':desc[:700],'source':source,'date':date[:120],'url':link,'tags':[cat,source],'priority':'medium'})
 if not out:
  ns={'a':'http://www.w3.org/2005/Atom'}
  for node in root.findall('.//a:entry',ns)[:35]:
   title=clean(node.findtext('a:title',default='',namespaces=ns)); linkel=node.find('a:link',ns); link=linkel.attrib.get('href','') if linkel is not None else ''; desc=clean(node.findtext('a:summary',default='',namespaces=ns) or node.findtext('a:content',default='',namespaces=ns)); date=node.findtext('a:updated',default='',namespaces=ns)
   if title and link: out.append({'id':link,'cat':cat,'category':CAT_NAMES.get(cat,cat),'title':title,'english':title,'summary':desc[:700],'source':source,'date':date[:120],'url':link,'tags':[cat,source],'priority':'medium'})
 return out

def fetch_news(force=False):
 if not force and cache['items'] and time.time()-cache['time']<CACHE_SECONDS:return cache['items'],cache['health'],cache['time']
 results=[]; health=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
  futures={pool.submit(parse_feed,*f):f for f in FEEDS}
  for future,f in futures.items():
   cat,source,url=f
   try:
    items=future.result(timeout=10); results.extend(items);health.append({'source':source,'category':cat,'ok':True,'count':len(items),'url':url})
   except Exception as e: health.append({'source':source,'category':cat,'ok':False,'count':0,'url':url,'error':str(e)[:120]})
 seen=set(); unique=[]
 for a in results:
  key=(a['title'].strip().lower(),a['url'])
  if key not in seen:seen.add(key);unique.append(a)
 # Preserve usable old cache if all feeds fail, but report feed health.
 if unique or not cache['items']:cache['items']=unique;cache['time']=time.time()
 cache['health']=health
 return cache['items'],health,cache['time']
class Handler(http.server.SimpleHTTPRequestHandler):
 def __init__(self,*args,**kwargs):super().__init__(*args,directory=BASE,**kwargs)
 def send_json(self,status,data):
  body=json.dumps(data,ensure_ascii=False).encode();self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
 def do_GET(self):
  path=self.path.split('?',1)[0]
  if path=='/api/news':
   force='refresh=1' in self.path
   try:
    items,health,updated=fetch_news(force);self.send_json(200,{'items':items,'sources':health,'updated':datetime.fromtimestamp(updated,timezone.utc).isoformat(),'cached':not force and time.time()-updated<CACHE_SECONDS})
   except Exception as e:self.send_json(502,{'error':'Feed retrieval failed','detail':str(e),'items':[]})
  elif path=='/api/health':self.send_json(200,{'status':'ok','cache_age':round(time.time()-cache['time'],1) if cache['time'] else None,'items':len(cache['items']),'sources':cache['health']})
  else:
   if path=='/':self.path='/index.html'
   super().do_GET()
 def do_POST(self):
  if self.path=='/api/refresh':
   items,health,updated=fetch_news(True);self.send_json(200,{'items':items,'sources':health,'updated':datetime.fromtimestamp(updated,timezone.utc).isoformat(),'cached':False})
  else:self.send_json(404,{'error':'Not found'})
 def log_message(self,fmt,*args):print(fmt%args)
class Server(socketserver.ThreadingTCPServer):allow_reuse_address=True
if __name__=='__main__':
 print(f'World Science Radar v2 running on port {PORT}')
 with Server(('',PORT),Handler) as httpd:httpd.serve_forever()
