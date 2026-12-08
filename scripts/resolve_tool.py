#!/usr/bin/env python3
"""Resolve supported development tools to official public download URLs."""
import argparse,json,re,sys,urllib.request,xml.etree.ElementTree as ET
UA="Vesper-Fetch/1.0"
def get(url):
    req=urllib.request.Request(url,headers={"User-Agent":UA})
    with urllib.request.urlopen(req,timeout=45) as r: return r.read()
def google_package(path,version,destination):
    root=ET.fromstring(get("https://dl.google.com/android/repository/repository2-1.xml"))
    for pkg in root.iter():
        if pkg.tag.endswith("remotePackage") and pkg.attrib.get("path")==path:
            for archive in pkg.iter():
                if archive.tag.endswith("archive"):
                    host=next((e.text for e in archive.iter() if e.tag.endswith("host-os")),None)
                    if host not in (None,"linux"): continue
                    url=next((e.text for e in archive.iter() if e.tag.endswith("url")),None)
                    if url: return version,"https://dl.google.com/android/repository/"+url,url.rsplit("/",1)[-1],destination
    raise ValueError("Google repository has no Linux archive for "+path)
def resolve(tool,version):
    if tool=="gradle":
        v=version or json.loads(get("https://services.gradle.org/versions/current"))["version"]
        if not re.fullmatch(r"[0-9]+(?:\.[0-9]+){1,2}(?:-[A-Za-z0-9.-]+)?",v): raise ValueError("Invalid Gradle version")
        return v,f"https://services.gradle.org/distributions/gradle-{v}-bin.zip",f"gradle-{v}-bin.zip",f"tools/gradle/{v}"
    if tool=="temurin":
        v=version or "21"
        if not re.fullmatch(r"[0-9]+",v): raise ValueError("Use a JDK major version such as 21")
        return v,f"https://api.adoptium.net/v3/binary/latest/{v}/ga/linux/x64/jdk/hotspot/normal/eclipse",f"temurin-jdk-{v}-linux-x64.tar.gz",f"tools/jdk/{v}"
    if tool=="node":
        rows=json.loads(get("https://nodejs.org/dist/index.json"))
        v=version or next(x["version"].lstrip("v") for x in rows if x.get("lts"))
        if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+",v): raise ValueError("Invalid Node.js version")
        return v,f"https://nodejs.org/dist/v{v}/node-v{v}-linux-x64.tar.xz",f"node-v{v}-linux-x64.tar.xz",f"tools/node/{v}"
    if tool=="android-platform-tools":
        return version or "latest","https://dl.google.com/android/repository/platform-tools-latest-linux.zip","platform-tools-linux.zip","tools/android/platform-tools"
    if tool=="android-command-line-tools":
        return google_package("cmdline-tools;latest",version or "latest","tools/android/cmdline-tools")
    if tool=="android-platform":
        root=ET.fromstring(get("https://dl.google.com/android/repository/repository2-1.xml"))
        versions=sorted({int(p.attrib["path"].split("android-")[1]) for p in root.iter() if p.tag.endswith("remotePackage") and re.fullmatch(r"platforms;android-[0-9]+",p.attrib.get("path",""))})
        v=version or str(versions[-1])
        if not re.fullmatch(r"[0-9]+",v): raise ValueError("Use an Android API number such as 36")
        return google_package("platforms;android-"+v,v,"tools/android/platforms/android-"+v)
    if tool=="android-build-tools":
        root=ET.fromstring(get("https://dl.google.com/android/repository/repository2-1.xml"))
        versions=sorted({p.attrib["path"].split(";",1)[1] for p in root.iter() if p.tag.endswith("remotePackage") and re.fullmatch(r"build-tools;[0-9]+\.[0-9]+\.[0-9]+",p.attrib.get("path",""))},key=lambda x:tuple(map(int,x.split("."))))
        v=version or versions[-1]
        if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+",v): raise ValueError("Use a Build Tools version such as 36.0.0")
        return google_package("build-tools;"+v,v,"tools/android/build-tools/"+v)
    raise ValueError("Unsupported tool: "+tool)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--tool",required=True,choices=["gradle","temurin","node","android-platform-tools","android-command-line-tools","android-platform","android-build-tools"])
    p.add_argument("--version",default="")
    a=p.parse_args()
    v,url,name,dest=resolve(a.tool,a.version.strip())
    print(json.dumps({"tool":a.tool,"version":v,"url":url,"filename":name,"destination":dest}))
if __name__=="__main__":
    try: main()
    except Exception as e: print(str(e),file=sys.stderr); raise SystemExit(1)
