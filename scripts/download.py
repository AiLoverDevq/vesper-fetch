#!/usr/bin/env python3
"""HTTPS-only downloader with redirect and destination safety checks."""
import hashlib, ipaddress, json, os, socket, sys, urllib.parse, urllib.request

MAX_BYTES = 1800 * 1024 * 1024
UA = "Vesper-Fetch/1.0"
def validate(url):
    p=urllib.parse.urlsplit(url)
    if p.scheme != "https" or not p.hostname or p.username or p.password:
        raise ValueError("Somente URLs HTTPS públicas são aceitas")
    host=p.hostname.lower()
    if host in {"localhost","localhost.localdomain"} or host.endswith((".local",".internal")):
        raise ValueError("Host local/interno bloqueado")
    try:
        infos=socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
        for info in infos:
            ip=ipaddress.ip_address(info[4][0])
            if not ip.is_global: raise ValueError("Destino IP não público bloqueado")
    except socket.gaierror:
        pass
    return url

class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate(newurl)
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def main():
    if len(sys.argv)!=3: raise SystemExit("usage: download.py URL OUTPUT")
    url=validate(sys.argv[1]); out=os.path.abspath(sys.argv[2])
    os.makedirs(os.path.dirname(out),exist_ok=True)
    opener=urllib.request.build_opener(SafeRedirect)
    req=urllib.request.Request(url,headers={"User-Agent":UA})
    h=hashlib.sha256(); total=0
    tmp=out+".partial"
    try:
        with opener.open(req,timeout=60) as r, open(tmp,"wb") as f:
            length=r.headers.get("Content-Length")
            if length and int(length)>MAX_BYTES: raise ValueError("Arquivo excede o limite de 1.8 GB")
            while True:
                block=r.read(1024*1024)
                if not block: break
                total+=len(block)
                if total>MAX_BYTES: raise ValueError("Arquivo excede o limite de 1.8 GB")
                f.write(block); h.update(block)
        os.replace(tmp,out)
    except Exception:
        if os.path.exists(tmp): os.unlink(tmp)
        raise
    print(json.dumps({"path":out,"bytes":total,"sha256":h.hexdigest()}))
if __name__=="__main__":
    try: main()
    except Exception as e:
        print("download error: "+str(e),file=sys.stderr); raise SystemExit(1)
