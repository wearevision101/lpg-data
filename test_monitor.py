# TEST_MONITOR_V1 - verifica daca serverul Monitorului raspunde de pe serverele GitHub
import ssl, time, urllib.request, urllib.error, subprocess, os

CERT_URL = "http://crt.sectigo.com/SectigoPublicServerAuthenticationCADVR36.crt"
URL = ("https://monitorulpreturilor.info/pmonsvc/Gas/GetGasItemsByLatLon"
       "?lon=26.100&lat=44.430&buffer=10000&CSVGasCatalogProductIds=31&OrderBy=dist")

def make_context():
    ctx = ssl.create_default_context()
    try:
        der = urllib.request.urlopen(CERT_URL, timeout=20).read()
        pem = ssl.DER_cert_to_PEM_cert(der)
        ctx.load_verify_locations(cadata=pem)
        print("certificat intermediar incarcat")
    except Exception as e:
        print("nu am putut incarca certificatul intermediar:", e)
    return ctx

def main():
    ctx = make_context()
    try:
        ip = urllib.request.urlopen("https://api.ipify.org", timeout=15).read().decode()
        print("IP-ul serverului GitHub:", ip)
    except Exception as e:
        print("IP necunoscut:", e)
    ok = 0
    for i in range(1, 7):
        req = urllib.request.Request(URL, headers={
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "ro-RO,ro;q=0.9",
            "User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36",
        })
        try:
            body = urllib.request.urlopen(req, timeout=30, context=ctx).read().decode("utf-8", "replace")
            n = body.count("<GasStation>")
            print(f"incercarea {i}: {len(body)} caractere, {n} statii")
            if n:
                ok += 1
                print(body[:300])
        except Exception as e:
            print(f"incercarea {i}: eroare {e}")
        time.sleep(20)
    print("REZULTAT: incercari cu statii =", ok, "din 6")

main()
