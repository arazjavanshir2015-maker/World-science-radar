#!/usr/bin/env python3
"""World Science Radar RSS aggregator - Python standard library only."""
import http.server, socketserver, urllib.request, xml.etree.ElementTree as ET, json, time, os, re, html
from datetime import datetime, timezone
BASE=os.path.dirname(os.path.abspath(__file__))
PORT=int(os.environ.get("PORT","8000"))
FEEDS=[
("electronics","IEEE Spectrum","https://spectrum.ieee.org/rss"),
("telecom","IEEE Spectrum","https://spectrum.ieee.org/rss"),
("power","IEEE PES","https://ieee-pes.org/feed/"),
("control","Control Engineering","https://www.controleng.com/feed/"),
("ai","MIT News AI","https://news.mit.edu/rss/topic/artificial-intelligence2"),
("physics","ScienceDaily Physics","https://www.sciencedaily.com/rss/matter_energy/physics.xml"),
("space","NASA","https://www.nasa.gov/feed/"),
("energy","ScienceDaily Energy","https://www.sciencedaily.com/rss/matter_energy/energy.xml"),
("universities","MIT News","https://news.mit.edu/rss"),
("papers","arXiv Electrical Engineering","https://export.arxiv.org/rss/eess"),
("papers","arXiv Signal Processing","https://export.arxiv.org/rss/eess.SP"),
("papers","arXiv Systems and Control","https://export.arxiv.org/rss/eess.SY"),
("papers","arXiv Power","https://export.arxiv.org/rss/eess.PE"),
("papers","arXiv AI","https://export.arxiv.org/rss/cs.AI"),
("physics","Quanta Magazine","https://www.quantamagazine.org/feed/"),
]
cache={"time":0,"items":[]}; CACHE_SECONDS=900
def strip_tags(s):
    return re.sub(r'\\s+',' ',html.unescape(re.sub('<[^>]+>',' ',s or ''))).strip()
def parse_feed(cat,source,url):
    req=urllib.request.Request(url,headers={"User-Agent":"WorldScienceRadar/1.0 (RSS reader)"})
    with urllib.request.urlopen(req,timeout=12) as res: raw=res.read()
    root=ET.fromstring(raw); out=[]
    for node in root.findall('.//item')[:30]:
        title=node.findtext('title') or ''; link=node.findtext('link') or ''
        desc=node.findtext('description') or ''
        date=node.findtext('pubDate') or node.findtext('{http://www.w3.org/2005/Atom}updated') or ''
        title=strip_tags(title); desc=strip_tags(desc)
        if not title or not link: continue
        out.append({"id":link,"cat":cat,"category":cat,"title":title,"english":title,"summary":desc[:650],"source":source,"date":date[:100],"url":link,"tags":[cat],"priority":"medium"})
    # Atom support
    if not out:
        ns={'a':'http://www.w3.org/2005/Atom'}
        for node in root.findall('.//a:entry',ns)[:30]:
            title=node.findtext('a:title',default='',namespaces=ns)
            linkel=node.find('a:link',ns); link=linkel.attrib.get('href','') if linkel is not None else ''
            desc=node.findtext('a:summary',default='',namespaces=ns) or node.findtext('a:content',default='',namespaces=ns)
            date=node.findtext('a:updated',default='',namespaces=ns)
            if title and link: out.append({"id":link,"cat":cat,"category":cat,"title":strip_tags(title),"english":strip_tags(title),"summary":strip_tags(desc)[:650],"source":source,"date":date,"url":link,"tags":[cat],"priority":"medium"})
    return out
def fetch_news():
    if cache["items"] and time.time()-cache["time"]<CACHE_SECONDS: return cache["items"]
    results=[]
    for cat,source,url in FEEDS:
        try: results.extend(parse_feed(cat,source,url))
        except Exception as e: print("Feed failed",source,url,str(e)[:150])
    seen=set(); unique=[]
    for x in results:
        k=x["title"].lower()
        if k not in seen:seen.add(k);unique.append(x)
    cache["items"]=unique;cache["time"]=time.time()
    return unique
class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):super().__init__(*args,directory=BASE,**kwargs)
    def do_GET(self):
        if self.path.startswith('/api/news'):
            try:
                items=fetch_news(); body=json.dumps({"updated":datetime.now(timezone.utc).isoformat(),"items":items},ensure_ascii=False).encode()
                self.send_response(200);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
            except Exception as e:
                body=json.dumps({"error":"Feed retrieval failed","items":[]}).encode();self.send_response(502);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(body)
        else:
            if self.path=='/':self.path='/index.html'
            super().do_GET()
    def log_message(self,fmt,*args):print(fmt%args)
class Server(socketserver.ThreadingTCPServer):allow_reuse_address=True
if __name__=="__main__":
 print(f"World Science Radar running: http://localhost:{PORT}")
 with Server(("",PORT),Handler) as httpd:httpd.serve_forever()
