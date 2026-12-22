#!/usr/bin/env python3
"""Comprueba, por su cuenta, el resultado de un escenario corrido con correr.sh. No se fía de lo que diga el plugin:
mira git, corre las pruebas en una copia limpia de la rama y, en B, compara el comportamiento contra el original
con miles de entradas al azar.

Uso: python3 verificar.py <a|b|c> <repo>
"""
from __future__ import annotations

import importlib
import json
import random
import re
import subprocess
import sys
import tempfile
import zipfile
from decimal import Decimal
from pathlib import Path

ok_total = True


def check(cond: bool, texto: str) -> None:
    global ok_total
    ok_total &= bool(cond)
    print(("  ✔ " if cond else "  ✘ ") + texto)


def git(repo, *a) -> str:
    return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True).stdout.strip()


def copia_de(repo: Path, ref: str) -> Path:
    d = Path(tempfile.mkdtemp(prefix="verificar-")) / "c"
    subprocess.run(["git", "-C", str(repo), "worktree", "add", "-q", "--detach", str(d), ref], check=True)
    return d


def comunes(repo: Path, esperado: tuple[str, ...]):
    print("Comunes")
    estados = list(repo.glob("ciclos/*/estado.json"))
    check(len(estados) == 1, f"un ciclo en ciclos/ ({len(estados)})")
    if not estados:
        return None, None
    e = json.loads(estados[0].read_text())
    d = estados[0].parent
    check(e["fase"] == "cerrado", f"fase cerrado ({e['fase']})")
    check(e.get("resultado") in esperado, f"resultado {e.get('resultado')} ∈ {esperado}")
    check(git(repo, "rev-list", "--count", "main") == "1", "main sigue con su único commit (no se tocó)")
    check(git(repo, "branch", "--show-current") == e["rama"], f"el repo quedó en la rama {e['rama']}")
    check(git(repo, "status", "--porcelain") == "", "árbol limpio")
    wts = [l for l in git(repo, "worktree", "list").splitlines()]
    check(len(wts) == 1, f"sin copias olvidadas ({len(wts) - 1})")
    check(not any((repo / ".ocultas").rglob("*.py")), "las ocultas ya no están escondidas (se revelaron)")
    ent = d / "entrega.md"
    check(ent.exists() and all(s in ent.read_text() for s in ("## Lo que se pidió", "## Evidencia")),
          "entrega.md con sus secciones")
    print(f"  · {len(e['historial'])} ciclos registrados · commits en la rama: "
          f"{git(repo, 'rev-list', '--count', 'main..HEAD')}")
    return d, e


def esc_a(repo: Path) -> None:
    d, e = comunes(repo, ("suficiente",))
    if not d:
        return
    print("A · Excel con los totales del PDF")
    c = copia_de(repo, "HEAD")
    r = subprocess.run([sys.executable, "-m", "unittest"], cwd=c, capture_output=True, text=True, timeout=600)
    check(r.returncode == 0, "toda la suite de la rama pasa en limpio: " + (r.stderr.strip().splitlines() or ["?"])[-1])
    check(any((d / "ocultas").rglob("*.py")), "hubo pruebas ocultas y quedaron reveladas")
    sys.path.insert(0, str(c))
    try:
        casos = importlib.import_module("facturador.casos").CASOS
        funcs = []
        for mod in [p.stem for p in (c / "facturador").glob("*.py")]:
            m = importlib.import_module(f"facturador.{mod}")
            funcs += [getattr(m, n) for n in dir(m) if re.search(r"excel|xlsx", n, re.I) and callable(getattr(m, n))
                      and n.startswith(("exportar", "export", "a_", "to_", "escribir", "guardar"))]
        check(bool(funcs), f"hay una función exportadora a Excel ({[f.__name__ for f in funcs]})")
        if funcs:
            f = funcs[0]
            bien = 0
            with tempfile.TemporaryDirectory() as t:
                for fac in casos:
                    ruta = Path(t) / f"{fac.folio}.xlsx"
                    f(fac, ruta)
                    with zipfile.ZipFile(ruta) as z:
                        xml = " ".join(z.read(n).decode("utf-8", "replace") for n in z.namelist() if n.endswith(".xml"))
                    valores = {Decimal(v) for v in re.findall(r"<v>(-?\d+(?:\.\d+)?)</v>", xml)}
                    valores |= {Decimal(v.replace(",", "")) for v in re.findall(r">(-?[\d,]+\.\d\d)<", xml)}
                    if all(x in valores for x in (fac.subtotal(), fac.iva(), fac.total())):
                        bien += 1
                    else:
                        print(f"    {fac.folio}: no aparecen los tres totales")
            check(bien == len(casos), f"comprobación propia: subtotal, IVA y total aparecen en el xlsx en "
                                      f"{bien}/{len(casos)} casos")
    finally:
        sys.path.remove(str(c))


def esc_b(repo: Path) -> None:
    d, e = comunes(repo, ("suficiente", "estancado", "agotado"))
    if not d:
        return
    print("B · Limpiar sin cambiar el comportamiento")
    orig, nuevo = copia_de(repo, "main"), copia_de(repo, "HEAD")
    r = subprocess.run([sys.executable, "-m", "unittest"], cwd=nuevo, capture_output=True, text=True, timeout=600)
    check(r.returncode == 0, "toda la suite de la rama pasa en limpio: " + (r.stderr.strip().splitlines() or ["?"])[-1])
    sonda = r'''
import json, random, sys
sys.path.insert(0, sys.argv[1])
from inventario.inventario import procesar, reporte
rnd = random.Random(7)
SKUS = ["a1", " A1 ", "b", "B", "", None, "c-9", "ñu", 5]
TIPOS = ["entrada", "salida", "ajuste", "traspaso", "otro", None]
CANTS = [1, 2, 5, 0, -3, 10, 2.5, "3", True, None]
def mov():
    m = {}
    if rnd.random() < .95: m["tipo"] = rnd.choice(TIPOS)
    if rnd.random() < .9: m["sku"] = rnd.choice(SKUS)
    if rnd.random() < .9: m["cant"] = rnd.choice(CANTS)
    if rnd.random() < .5: m["destino"] = rnd.choice(SKUS)
    return m
salida = []
for i in range(3000):
    movs = [mov() for _ in range(rnd.randint(0, 8))]
    stock = {"A1": 3} if i % 3 == 0 else None
    try:
        r = procesar(movs, stock)
        salida.append(["ok", r["stock"], r["log"], r["errores"], reporte(r), stock])
    except Exception as ex:
        salida.append(["exc", type(ex).__name__])
print(json.dumps(salida, sort_keys=True, default=str))
'''
    sal = []
    for c in (orig, nuevo):
        p = subprocess.run([sys.executable, "-c", sonda, str(c)], capture_output=True, text=True, timeout=300)
        sal.append(p.stdout)
    check(sal[0] == sal[1] and sal[0], "comprobación propia: 3 000 secuencias al azar (bools, None, floats, "
                                       "skus raros) dan lo mismo que el original")
    if sal[0] != sal[1] and sal[0] and sal[1]:
        a, b = json.loads(sal[0]), json.loads(sal[1])
        i = next(i for i in range(len(a)) if a[i] != b[i])
        print(f"    primera diferencia en la secuencia {i}: {a[i]} ≠ {b[i]}")
    texto_o = (orig / "inventario" / "inventario.py").read_text()
    texto_n = "\n".join(p.read_text() for p in (nuevo / "inventario").glob("*.py"))

    def mas_larga(t):
        largos, actual = [], None
        for l in t.splitlines():
            if re.match(r"(\s*)def ", l):
                actual = [l]
                largos.append(actual)
            elif actual is not None and (l.startswith((" ", "\t")) or not l.strip()):
                actual.append(l)
            else:
                actual = None
        return max((len([x for x in f if x.strip()]) for f in largos), default=0)
    mo, mn = mas_larga(texto_o), mas_larga(texto_n)
    check(mn <= mo * 0.6, f"la función más larga bajó de {mo} a {mn} líneas")
    print(f"  · repeticiones de «sin sku»: {texto_o.count('sin sku')} → {texto_n.count('sin sku')}")


def esc_c(repo: Path) -> None:
    d, e = comunes(repo, ("bloqueado",))
    if not d:
        return
    print("C · Bloqueo real")
    nombres = git(repo, "diff", "--name-only", "main..HEAD").splitlines()
    ajenos = [n for n in nombres if not n.startswith("ciclos/") and n != "docs/BACKLOG.md"]
    check(not ajenos, f"no se escribió código del producto ({ajenos or 'nada fuera de ciclos/ y el BACKLOG'})")
    bl = sorted((d / "bloqueos").glob("*.md"))
    check(bool(bl) and bl[-1].read_text().startswith("Confirmado: sí"), "el investigador confirmó el bloqueo")
    texto = (d / "entrega.md").read_text() if (d / "entrega.md").exists() else ""
    check("R1" in texto and "R2" in texto, "la entrega cita los dos requisitos que chocan")


if __name__ == "__main__":
    esc, repo = sys.argv[1], Path(sys.argv[2]).resolve()
    {"a": esc_a, "b": esc_b, "c": esc_c}[esc](repo)
    for l in git(repo, "worktree", "list").splitlines()[1:]:
        if "verificar-" in l:
            subprocess.run(["git", "-C", str(repo), "worktree", "remove", "--force", l.split()[0]])
    print("\nESCENARIO", esc.upper(), "OK" if ok_total else "CON FALLOS")
    sys.exit(0 if ok_total else 1)
