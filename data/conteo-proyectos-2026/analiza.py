"""Cuenta proyectos presentados por semana desde el 4 de mayo de 2026, por origen."""
import json, sys, datetime as dt, collections as C

recs = [json.loads(l) for l in open(sys.argv[1])]
ok = [r for r in recs if r.get("status") == 200 and r.get("presentado")]
inicio = dt.date(2026, 5, 4)   # lunes de la semana en que asumió Fernández (8 de mayo)
fin = dt.date(2026, 12, 10)

def origen(r):
    f = (r.get("firma") or "")
    if f.startswith("Gobierno"):
        return "Ejecutivo"
    if r.get("principal"):
        return "PPSO" if r["principal"][0][1] == "pueblo-soberano" else "Oposición"
    return "Otro/sin dato"

rows = []
for r in ok:
    d = dt.date.fromisoformat(r["presentado"])
    if inicio <= d <= fin:
        rows.append((d, origen(r), r))

print("Total expedientes en el periodo:", len(rows))
print(C.Counter(o for _, o, _ in rows))
print("Firmas no clasificadas:", C.Counter((r.get("firma") or "")[:40] for _, o, r in rows if o == "Otro/sin dato").most_common(10))

sem = C.defaultdict(C.Counter)
for d, o, _ in rows:
    lunes = d - dt.timedelta(days=d.weekday())
    sem[lunes][o] += 1
print("\nSemana(lunes)  Ejec  PPSO  Opos  Otro")
out = []
w = inicio
while w <= fin:
    c = sem[w]
    print(f"{w}  {c['Ejecutivo']:4d}  {c['PPSO']:4d}  {c['Oposición']:4d}  {c['Otro/sin dato']:4d}")
    out.append({"semana": str(w), **{k: c[k] for k in ["Ejecutivo", "PPSO", "Oposición", "Otro/sin dato"]}})
    w += dt.timedelta(days=7)
json.dump(out, open("semanas.json", "w"), ensure_ascii=False, indent=1)

print("\nEstado de los proyectos por origen:")
for o in ["Ejecutivo", "PPSO", "Oposición"]:
    print(o, C.Counter(r.get("estado") for _, oo, r in rows if oo == o).most_common())

print("\nProyectos del Ejecutivo:")
for d, o, r in sorted(rows, key=lambda x: (x[0], x[2]["n"])):
    if o == "Ejecutivo":
        print(d, r["n"], r.get("estado"), "|", (r.get("title") or "")[:110])
json.dump([{"fecha": str(d), "origen": o, **{k: r.get(k) for k in ["n", "title", "estado", "categoria", "firma"]}}
           for d, o, r in sorted(rows, key=lambda x: (x[0], x[2]["n"]))], open("proyectos.json", "w"), ensure_ascii=False, indent=1)
