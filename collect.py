# COLLECT_V1 - colecteaza statiile GPL din Monitorul Preturilor cand serverul raspunde
import ssl, time, json, os, math, urllib.request, datetime
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

CERT_URL = "http://crt.sectigo.com/SectigoPublicServerAuthenticationCADVR36.crt"
BASE = "https://monitorulpreturilor.info/pmonsvc/Gas/GetGasItemsByLatLon"
OUT = "stations.json"
LOG = "log.csv"

def make_context():
    ctx = ssl.create_default_context()
    try:
        der = urllib.request.urlopen(CERT_URL, timeout=20).read()
        ctx.load_verify_locations(cadata=ssl.DER_cert_to_PEM_cert(der))
    except Exception as e:
        print("certificat intermediar indisponibil:", e)
    return ctx

CTX = make_context()

def fetch(lat, lon, buf):
    url = f"{BASE}?lon={lon:.3f}&lat={lat:.3f}&buffer={buf}&CSVGasCatalogProductIds=31&OrderBy=dist"
    req = urllib.request.Request(url, headers={
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "ro-RO,ro;q=0.9",
        "User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36",
    })
    try:
        return urllib.request.urlopen(req, timeout=30, context=CTX).read().decode("utf-8", "replace")
    except Exception as e:
        print("eroare", lat, lon, e)
        return ""

def local(tag):
    return tag.split("}")[-1].lower()

def child(el, name):
    for c in el:
        if local(c.tag) == name:
            return c
    return None

def text(el, *path):
    for p in path:
        if el is None:
            return ""
        el = child(el, p)
    return (el.text or "").strip() if el is not None else ""

def parse(xml):
    out = {}
    if "<GasStation" not in xml:
        return out
    root = ET.fromstring(xml)
    prices = {}
    prods = child(root, "products")
    if prods is not None:
        for p in prods:
            if text(p, "catprod", "id") == "31" or text(p, "catprod", "id") == "":
                try:
                    prices[text(p, "stationid")] = float(text(p, "price").replace(",", "."))
                except ValueError:
                    pass
    sts = child(root, "stations")
    if sts is None:
        return out
    for s in sts:
        sid = text(s, "id")
        try:
            lat = float(text(s, "addr", "location", "lat").replace(",", "."))
            lon = float(text(s, "addr", "location", "lon").replace(",", "."))
        except ValueError:
            continue
        if sid not in prices:
            continue
        out[sid] = {"id": sid, "name": text(s, "name"), "net": text(s, "network", "name"),
                    "addr": text(s, "addr", "addrstring"), "lat": lat, "lon": lon,
                    "price": prices[sid], "upd": text(s, "updatedate")}
    return out

def probe():
    for i in range(3):
        n = len(parse(fetch(44.430, 26.100, 10000)))
        print(f"proba {i+1}: {n} statii")
        if n:
            return n
        if i < 2:
            time.sleep(20)
    return 0

def grid(buf):
    step_km = buf / 1000 * 1.3
    dlat = step_km / 111.0
    pts = []
    lat = 43.6
    while lat <= 48.3:
        dlon = step_km / (111.0 * math.cos(math.radians(lat)))
        lon = 20.2
        while lon <= 29.8:
            pts.append((lat, lon))
            lon += dlon
        lat += dlat
    return pts

def log(n, total, buf):
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M")
    lines = open(LOG).read().splitlines() if os.path.exists(LOG) else ["utc,probe_statii,total,buffer"]
    lines.append(f"{now},{n},{total},{buf}")
    open(LOG, "w").write("\n".join(lines[:1] + lines[-2000:]) + "\n")

def main():
    n = probe()
    old = json.load(open(OUT)) if os.path.exists(OUT) else {}
    if not n:
        log(0, len(old), 0)
        print("serverul raspunde gol, nu schimb nimic")
        return
    n40 = len(parse(fetch(44.430, 26.100, 40000)))
    buf = 40000 if n40 >= n else 10000
    print(f"buffer 10000: {n}, buffer 40000: {n40} -> folosesc {buf}")
    pts = grid(buf)
    print("puncte in grila:", len(pts))
    found = {}
    with ThreadPoolExecutor(4) as ex:
        for res in ex.map(lambda p: parse(fetch(p[0], p[1], buf)), pts):
            found.update(res)
    print("statii gasite:", len(found))
    if found:
        old.update(found)
        json.dump(old, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    log(n, len(old), buf)

main()
