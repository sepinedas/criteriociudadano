"""Descarga y extrae metadatos de expedientes de delfino.cr/asamblea/proyecto/N.
Uso: python3 -I scrape_del.py INICIO FIN SALIDA.jsonl
"""
import json, re, sys, time, urllib.request, html as H

MESES = {m: i for i, m in enumerate(
    "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), 1)}

def fetch(n):
    req = urllib.request.Request(f"https://delfino.cr/asamblea/proyecto/{n}",
                                 headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:
        return 0, str(e)

def text_of(doc):
    t = re.sub(r"<script.*?</script>", " ", doc, flags=re.S)
    t = re.sub(r"<[^>]+>", "\n", t)
    lines = [H.unescape(x).strip() for x in t.split("\n")]
    return [x for x in lines if x]

def after(lines, label):
    for i, x in enumerate(lines):
        if x == label and i + 1 < len(lines):
            return lines[i + 1]
    return None

def parse(n, doc):
    lines = text_of(doc)
    m = re.search(r"Expediente \d+ - (.*?) \| Delfino", doc)
    title = H.unescape(m.group(1)) if m else None
    pres = None
    mm = re.search(r"Presentado.{0,400}?(\d{1,2}) de (\w+) de (\d{4})", "\n".join(lines), re.S)
    if mm and mm.group(2).lower() in MESES:
        pres = f"{mm.group(3)}-{MESES[mm.group(2).lower()]:02d}-{int(mm.group(1)):02d}"
    # Firma principal y coproponentes desde el JSON embebido (RSC)
    raw = doc.replace('\\"', '"')
    def block(name):
        i = raw.find(f'"children":"{name}"')
        if i < 0:
            return []
        j = raw.find('"representatives":[', i)
        k = raw.find('"type":"list"', j)
        seg = raw[j:k]
        return re.findall(r'"name":"([^"]+)","description".*?"party":\{"id":"([^"]*)"', seg)
    principal = block("Firma Principal")
    copro = block("Co-proponentes")
    return {
        "n": n, "title": title, "presentado": pres,
        "tipo": after(lines, "Tipo"), "estado": after(lines, "Estado"),
        "principal": principal, "coproponentes_partidos": [p for _, p in copro],
        "n_coproponentes": len(copro),
        "firma": after(lines, "Firma Principal"),
        "categoria": after(lines, "Categorías"),
        "comision": after(lines, "Comisión"),
    }

if __name__ == "__main__":
    a, b, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    with open(out, "a") as f:
        for n in range(a, b + 1):
            st, doc = fetch(n)
            rec = {"n": n, "status": st}
            if st == 200 and doc:
                try:
                    rec.update(parse(n, doc))
                except Exception as e:
                    rec["error"] = str(e)
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            time.sleep(1.2)
