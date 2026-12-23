#!/usr/bin/env python3
"""ciclo.py: las operaciones deterministas de metodo-ciclico. Solo biblioteca estándar.

Lo que no debe depender del juicio de un agente vive aquí: abrir y congelar el contrato, medir una copia con lo
congelado de la base, la puerta de integración, descartar, registrar y las reglas de parada. El conductor (la sesión
que corre la skill) lo llama por Bash; el guardián (`hooks/guardia.py`) importa las funciones de rutas y estado.

Subcomandos:
  nuevo <nombre> <meta...>       rama ciclico/NNN-nombre y ciclos/NNN-nombre/ (fase contrato)
  congelar                       valida contrato y guardia, mide la base contra lo esperado y hace el commit base
  enlazar <copia>                enlaza en una copia lo de guardia.enlazar (p. ej. .venv, node_modules)
  medir <copia> <cN-hK>          mide la copia con las pruebas congeladas de la base; deja candidatos/<id>/
  ranking <n>                    ordena los candidatos del ciclo n (embudo hacia los críticos)
  integrar <copia> <cN-hK> <t>   la puerta: entra solo lo que eligió el juez, mejora, no toca lo vedado y es lo medido
  descartar <copia> <cN-hK>      guarda el intento en intentos/<id>.patch y su lección en descartados.md
  registrar <n>                  bitácora e historial del ciclo n desde su veredicto; commit de ciclos/<meta>/
  siguiente                      reglas de parada: seguir | suficiente | escalar | estancado | agotado
  cerrar <resultado>             fase entrega: revela las pruebas ocultas y limpia las copias
  terminar                       valida entrega.md, commit final y fase cerrado
  estado                         imprime el estado

Salida: 0 bien; 3 «Parado: motivo» (un alto esperado, con su porqué); 2 uso incorrecto.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

VERSION = "0.7.0"  # la misma que plugins/ciclico/.claude-plugin/plugin.json (scripts/validar.py lo comprueba)
AQUI = Path(__file__).resolve().parent
FORMATOS = AQUI.parent / "formatos"
FASES = ("contrato", "ciclos", "entrega", "cerrado")
RESULTADOS = ("suficiente", "bloqueado", "estancado", "agotado")
TIPOS = ("aceptacion", "oculta", "regresion", "caracterizacion")
GRAVEDADES = ("bloqueante", "mayor", "menor")
RECOMENDACIONES = ("seguir", "suficiente", "escalar")
INTENSIDADES = {"S": (1, 2), "M": (2, 3), "L": (3, 3)}  # (ejecutores, críticos)
SECCIONES_CONTRATO = ("## Objetivo", "## Criterios de aceptación", "## Lo que no se toca", "## Supuestos y respuestas",
                      "## Presupuesto")
SECCIONES_ENTREGA = ("## Lo que se pidió", "## Lo que se entregó", "## Lo que se probó", "## Lo que se descartó",
                     "## Lo que queda pendiente", "## Evidencia", "## Cómo integrarlo")
EXCLUIR = ("/.claude/worktrees/", "/.ocultas/")
ID_CANDIDATO = re.compile(r"^c(\d+)-h(\d+)$")
DESCONOCIDO = 999  # hallazgos sin medir cuentan como los peores


class Parado(Exception):
    """Un alto esperado: se imprime «Parado: …» y sale con 3."""


# --- git y rutas (las usa también guardia.py) -------------------------------------------------------------------

def git(donde, *args, check=True, env=None) -> str:
    r = subprocess.run(["git", "-C", str(donde), *args], capture_output=True, text=True, env=env)
    if check and r.returncode != 0:
        raise Parado(f"git {' '.join(args[:3])} falló: {(r.stderr or r.stdout).strip()[:400]}")
    return r.stdout.rstrip("\n")


def raiz_principal(desde=None) -> Path:
    """La raíz del checkout principal, también si `desde` es una copia de .claude/worktrees/."""
    desde = Path(desde or os.getcwd())
    r = subprocess.run(["git", "-C", str(desde), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise Parado("esto no es un repo git")
    comun = Path(r.stdout.strip())
    if comun.name == ".git":
        return comun.parent.resolve()
    return Path(git(desde, "rev-parse", "--show-toplevel")).resolve()


def rel(ruta: str) -> str:
    ruta = ruta.replace("\\", "/")
    while ruta.startswith("./"):
        ruta = ruta[2:]
    return ruta


def _una(ruta: str, regla: str) -> bool:
    base = regla.rstrip("/")
    if any(c in base for c in "*?["):  # patrón: contra la ruta, su nombre o cualquier carpeta que la contiene
        partes = ruta.rstrip("/").split("/")
        for i in range(1, len(partes) + 1):
            tramo = "/".join(partes[:i])
            if fnmatch.fnmatchcase(tramo, base) or fnmatch.fnmatchcase(partes[i - 1], base):
                return True
        return False
    return ruta.rstrip("/") == base or ruta.startswith(base + "/")


def coincide(ruta: str, reglas) -> bool:
    """`ruta` (relativa) cae en las reglas: un archivo exacto, una carpeta terminada en «/» o un patrón
    (`*.sqlite`, `.env.*`). Una regla con «!» delante exceptúa (`!.env.example`); como en .gitignore, gana la última."""
    ruta = rel(ruta)
    res = False
    for r in reglas or ():
        r = rel(str(r))
        neg = r.startswith("!")
        r = r[1:] if neg else r
        if r and _una(ruta, r):
            res = not neg
    return res


def leer_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def escribir_json(p: Path, datos) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def metas(root: Path):
    for e in sorted((root / "ciclos").glob("*/estado.json")):
        try:
            yield e.parent, leer_json(e)
        except (OSError, ValueError):
            yield e.parent, {"fase": "ilegible"}


def abierta(root: Path):
    """(carpeta, estado) del ciclo abierto, o (None, None). Más de uno abierto es un error."""
    act = [(d, e) for d, e in metas(root) if e.get("fase") != "cerrado"]
    if len(act) > 1:
        raise Parado("hay más de un ciclo abierto: " + ", ".join(d.name for d, _ in act))
    return act[0] if act else (None, None)


def vedados(guardia: dict, meta: str) -> dict:
    """Las reglas de rutas de un ciclo, por clase."""
    return {
        "congelados": list(guardia.get("congelados") or []) + [f"ciclos/{meta}/contrato.md",
                                                               f"ciclos/{meta}/guardia.json"],
        "prohibidos": list(guardia.get("prohibidos") or []),
        "fuera_de_alcance": list(guardia.get("fuera_de_alcance") or []),
        # el estado del ciclo y el sitio donde se copian las ocultas: un candidato que los toca no es apto
        "estado_del_ciclo": ["ciclos/", ".ocultas/", rel(guardia.get("ocultas_destino") or "pruebas/ocultas/")],
    }


def toca(nombres, reglas: dict) -> dict:
    return {clase: sorted(n for n in nombres if coincide(n, rs)) for clase, rs in reglas.items()
            if any(coincide(n, rs) for n in nombres)}


# --- utilidades del ciclo --------------------------------------------------------------------------------------

def hoy() -> str:
    return dt.date.today().isoformat()


def cargar() -> tuple[Path, Path, dict, dict]:
    root = raiz_principal()
    d, estado = abierta(root)
    if d is None:
        raise Parado("no hay ningún ciclo abierto en este repo (ciclo.py nuevo)")
    g = d / "guardia.json"
    guardia = leer_json(g) if g.exists() else {}
    return root, d, estado, guardia


def guardar(d: Path, estado: dict) -> None:
    estado["actualizado"] = dt.datetime.now().isoformat(timespec="seconds")
    escribir_json(d / "estado.json", estado)


def exigir_fase(estado: dict, *fases) -> None:
    if estado.get("fase") not in fases:
        raise Parado(f"la fase es «{estado.get('fase')}» y esto pide {' o '.join(fases)}")


def excluir(root: Path, patrones) -> None:
    comun = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    f = comun / "info" / "exclude"
    f.parent.mkdir(parents=True, exist_ok=True)
    hay = f.read_text(encoding="utf-8").splitlines() if f.exists() else []
    nuevos = [p for p in patrones if p not in hay]
    if nuevos:
        with f.open("a", encoding="utf-8") as h:
            h.write(("\n" if hay and hay[-1] else "") + "# metodo-ciclico\n" + "\n".join(nuevos) + "\n")


def es_copia(root: Path, copia: Path) -> bool:
    try:
        copia.resolve().relative_to((root / ".claude" / "worktrees").resolve())
        return copia.resolve() != (root / ".claude" / "worktrees").resolve()
    except ValueError:
        return False


def copia_valida(root: Path, copia: str) -> Path:
    c = Path(copia).resolve()
    if not es_copia(root, c) or not c.is_dir():
        raise Parado(f"«{copia}» no es una copia de .claude/worktrees/ de este repo")
    return c


def arbol_de(copia: Path) -> tuple[str, str]:
    """El árbol de todo lo que hay en la copia (con lo no commiteado) y su HEAD, sin tocar su índice."""
    fd, idx = tempfile.mkstemp(prefix="ciclico-idx-")
    os.close(fd)
    os.unlink(idx)
    env = dict(os.environ, GIT_INDEX_FILE=idx)
    try:
        git(copia, "read-tree", "HEAD", env=env)
        git(copia, "add", "-A", env=env)
        arbol = git(copia, "write-tree", env=env)
        padre = git(copia, "rev-parse", "HEAD")
    finally:
        if os.path.exists(idx):
            os.unlink(idx)
    return arbol, padre


def commit_de(root: Path, arbol: str, padre: str, mensaje: str) -> str:
    return git(root, "commit-tree", arbol, "-p", padre, "-m", mensaje)


def candado(root: Path, copia: Path) -> str | None:
    """El motivo del candado de la copia («claude agent …» cuando Claude Code cree vivo a su subagente), o None."""
    bloque = None
    for linea in git(root, "worktree", "list", "--porcelain", check=False).splitlines() + [""]:
        if linea.startswith("worktree "):
            bloque = Path(linea[9:]).resolve() == copia.resolve()
        elif bloque and (linea == "locked" or linea.startswith("locked ")):
            return linea[7:].strip() or "sin motivo"
    return None


def borrar_copia(root: Path, copia: Path) -> str | None:
    """Quita una copia de candidato aunque tenga candado: ciclo.py solo la borra cuando su diff ya quedó guardado
    (integrado o en intentos/), y un candado de un subagente que ya entregó dejaba el ciclo parado (B19).
    Devuelve el motivo del candado que quitó, o None."""
    rama = git(copia, "branch", "--show-current", check=False) if copia.exists() else ""
    motivo = candado(root, copia) if copia.exists() else None
    git(root, "worktree", "remove", "--force", "--force", str(copia), check=False)
    if copia.exists():  # algo dentro no se dejó quitar por git: la carpeta es nuestra, se borra igual
        shutil.rmtree(copia, ignore_errors=True)
    git(root, "worktree", "prune", check=False)
    if copia.exists():
        raise Parado(f"no se pudo quitar la copia {copia}: algo la sigue usando; para el proceso que corre ahí y "
                     "vuelve a correr el mismo comando")
    if rama and rama.startswith("worktree-"):
        git(root, "branch", "-D", rama, check=False)
    return motivo


def aviso_candado(motivo: str | None) -> str:
    return f" · tenía candado ({motivo}) y se quitó" if motivo else ""


def fallas_de(salida: str) -> list[str]:
    pats = (r"^(?:FAIL|ERROR): (\S+)", r"^FAILED (\S+)", r"^(\S+) \.\.\. (?:FAIL|ERROR)$")
    vistos = []
    for linea in salida.splitlines():
        for p in pats:
            m = re.match(p, linea.strip())
            if m and m.group(1) not in vistos:
                vistos.append(m.group(1))
    return vistos[:20]


def medir_commit(root: Path, d: Path, estado: dict, guardia: dict, sha: str, destino: Path) -> dict:
    """Mide `sha` en una copia limpia: lo congelado se restaura desde la base, las ocultas se copian dentro."""
    meta = d.name
    destino.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="ciclico-medir-"))
    copia = tmp / "copia"
    git(root, "worktree", "add", "--detach", str(copia), sha)
    criterios = {}
    try:
        base = estado.get("base")
        if base and base != sha:
            for p in vedados(guardia, meta)["congelados"]:
                p = rel(p).rstrip("/")
                destino_p = copia / p
                if destino_p.is_dir() and not destino_p.is_symlink():
                    shutil.rmtree(destino_p)
                elif destino_p.exists() or destino_p.is_symlink():
                    destino_p.unlink()
                if subprocess.run(["git", "-C", str(root), "cat-file", "-e", f"{base}:{p}"],
                                  capture_output=True).returncode == 0:
                    git(copia, "checkout", base, "--", p)
        ocultas = root / ".ocultas" / meta
        if ocultas.is_dir():
            dst = copia / rel(guardia.get("ocultas_destino") or "pruebas/ocultas/")
            if dst.exists():  # lo que el candidato haya sembrado ahí no cuenta
                shutil.rmtree(dst) if dst.is_dir() else dst.unlink()
            shutil.copytree(ocultas, dst)
        for e in guardia.get("enlazar") or []:
            src, dst = root / e, copia / e
            if src.exists() and not dst.exists():
                os.symlink(src, dst, target_is_directory=src.is_dir())
        if guardia.get("preparar"):
            subprocess.run(guardia["preparar"], shell=True, cwd=copia, capture_output=True, text=True, timeout=900)
        for m in guardia.get("medicion") or []:
            t0 = time.monotonic()
            try:
                r = subprocess.run(m["cmd"], shell=True, cwd=copia, capture_output=True, text=True,
                                   timeout=int(m.get("timeout") or 600))
                rc, salida = r.returncode, (r.stdout or "") + (r.stderr or "")
            except subprocess.TimeoutExpired as ex:
                rc, salida = "tiempo", f"Se pasó de {m.get('timeout')} s.\n" + str(ex.stdout or "")[-2000:]
            c = {"nombre": m["nombre"], "tipo": m["tipo"], "pasa": rc == 0, "rc": rc,
                 "seg": round(time.monotonic() - t0, 1)}
            if m["tipo"] == "oculta":
                c["fallas"] = fallas_de(salida)  # de las ocultas solo se dicen los nombres que fallan
            else:
                (destino / f"{m['id']}.log").write_text(salida[-8000:], encoding="utf-8")
            criterios[m["id"]] = c
    finally:
        git(root, "worktree", "remove", "--force", str(copia), check=False)
        git(root, "worktree", "prune", check=False)
        shutil.rmtree(tmp, ignore_errors=True)
    return criterios


def puntaje(pasa: int, bloq: int, mayor: int) -> list:
    return [pasa, -bloq, -mayor]


def graves(hs) -> list:
    return [{k: h[k] for k in ("firma", "gravedad", "resumen", "sensible") if k in h} for h in hs
            if h["gravedad"] != "menor"]


def vigente_ajustado(estado: dict, v: dict) -> tuple[list, list]:
    """Lo vigente con lo que los críticos de este ciclo hallaron también en él (candidato «vigente»): así se compara
    con el mismo rigor que a los candidatos, y no gana quien fue revisado con menos ojos."""
    hs = {h["firma"]: h for h in estado.get("hallazgos_vigentes") or []}
    for h in graves(hallazgos_de(v, "vigente")):
        hs.setdefault(h["firma"], h)
    lista = list(hs.values())
    base = estado.get("puntaje_vigente") or [0, -DESCONOCIDO, -DESCONOCIDO]
    if -base[1] == DESCONOCIDO and not lista and not estado.get("hallazgos_vigentes"):
        return lista, base  # la base sin diagnóstico sigue sin medir
    return lista, puntaje(base[0], cuenta(lista, "bloqueante"), cuenta(lista, "mayor"))


def mejora(pasa: int, hs: list, vigente: list) -> str | None:
    """La única regla de quién puede entrar (la cita el juez). None si mejora; si no, el porqué."""
    nuevo = puntaje(pasa, cuenta(hs, "bloqueante"), cuenta(hs, "mayor"))
    if cuenta(hs, "bloqueante") and pasa <= vigente[0] and -vigente[1] == DESCONOCIDO:
        return "trae bloqueantes y no pasa más criterios que una base sin diagnóstico"
    if nuevo <= vigente:
        return f"no mejora lo vigente: {nuevo} frente a {vigente} (criterios que pasan, −bloqueantes, −mayores)"
    return None


def finalistas(d: Path, n: int) -> list[str]:
    return sorted({p.name.rsplit("-", 1)[0] for p in (d / "criticas").glob(f"c{n}-h*-*.md")})


def errores_ganador(d: Path, n: int, v: dict, estado: dict) -> list[str]:
    """El ganador lo decide el número: el finalista apto que más mejora lo vigente (empate: el que elija el juez)."""
    if n == 0:
        return []
    _, vig = vigente_ajustado(estado, v)
    mejores, puntos = [], {}
    for cid in finalistas(d, n):
        f = d / "candidatos" / cid / "marcador.json"
        if not f.exists():
            continue
        m = leer_json(f)
        if m["vedados"] or m["regresiones"]:
            continue
        hs = hallazgos_de(v, cid)
        if mejora(m["pasa"], hs, vig) is None:
            puntos[cid] = puntaje(m["pasa"], cuenta(hs, "bloqueante"), cuenta(hs, "mayor"))
    if puntos:
        tope = max(puntos.values())
        mejores = sorted(k for k, p in puntos.items() if p == tope)
    g = v.get("ganador")
    if g is None and mejores:
        return [f"ganador null, pero {', '.join(mejores)} mejora lo vigente ({tope} frente a {vig}); "
                "el juez tiene que elegirlo (la regla es ciclo.mejora, no otra)"]
    if g is not None and g not in mejores:
        return [f"el ganador {g} no es el que más mejora lo vigente "
                f"({'ninguno mejora' if not mejores else ', '.join(mejores) + ' con ' + str(tope)})"]
    return []


def hallazgos_de(veredicto: dict, candidato: str) -> list:
    return [h for h in veredicto.get("hallazgos") or [] if h.get("candidato") == candidato]


def cuenta(hs, gravedad) -> int:
    return sum(1 for h in hs if h.get("gravedad") == gravedad)


def titulos_hipotesis(d: Path, n: int) -> dict:
    f = d / "hipotesis" / f"c{n}.md"
    if not f.exists():
        return {}
    return {m.group(1): m.group(2).strip() for m in re.finditer(r"^## (h\d+) · (.+)$", f.read_text(encoding="utf-8"),
                                                                 re.M)}


# --- validación de contrato, guardia y veredicto ---------------------------------------------------------------

def errores_guardia(g: dict) -> list[str]:
    e = []
    if g.get("intensidad") not in INTENSIDADES:
        e.append("intensidad tiene que ser S, M o L")
    for clave in ("congelados", "prohibidos", "fuera_de_alcance", "enlazar", "leer_fuera"):
        if not isinstance(g.get(clave, []), list):
            e.append(f"{clave} tiene que ser una lista")
    for clave in ("congelados", "enlazar"):
        if any(any(c in str(x) for c in "*?[!") for x in g.get(clave) or []):
            falla_patron = f"{clave} lleva rutas exactas, sin patrones ni «!» (se restauran o enlazan una por una)"
            e.append(falla_patron)
    for x in g.get("leer_fuera") or []:
        if not str(x).startswith(("/", "~")) or any(c in str(x) for c in "*?["):
            e.append(f"leer_fuera lleva carpetas absolutas, sin patrones: «{x}»")
        elif re.search(r"(^|/)\.(ssh|aws|gnupg|claude|config)(/|$)", str(x)) or str(x).rstrip("/") in ("~", "/home"):
            e.append(f"leer_fuera no abre credenciales, la configuración ni la carpeta personal entera: «{x}»")
    if any(coincide(".ocultas/x", [p]) or coincide("ciclos/x", [p]) for p in g.get("prohibidos") or []):
        e.append("prohibidos no lleva .ocultas/ ni ciclos/: esas las cuida el guardián por papel")
    if not g.get("congelados"):
        e.append("congelados está vacío: las pruebas de aceptación tienen que quedar congeladas")
    med = g.get("medicion")
    if not isinstance(med, list) or not med:
        e.append("medicion está vacía")
        med = []
    ids = set()
    for i, m in enumerate(med):
        if not isinstance(m, dict):
            e.append(f"medicion[{i}] no es un objeto")
            continue
        for k in ("id", "nombre", "tipo", "cmd", "al_congelar"):
            if not m.get(k) or "…" in str(m.get(k)):
                e.append(f"medicion[{i}].{k} falta o sigue con «…»")
        if m.get("tipo") not in TIPOS:
            e.append(f"medicion[{i}].tipo tiene que ser uno de {', '.join(TIPOS)}")
        if m.get("al_congelar") not in ("pasa", "falla"):
            e.append(f"medicion[{i}].al_congelar tiene que ser «pasa» o «falla»")
        if m.get("id") in ids:
            e.append(f"medicion: el id {m.get('id')} se repite")
        ids.add(m.get("id"))
    if not any(m.get("tipo") in ("aceptacion", "caracterizacion") for m in med if isinstance(m, dict)):
        e.append("medicion no tiene ningún criterio de aceptación ni de caracterización")
    p = g.get("presupuesto") or {}
    for k in ("ciclos_max", "sin_mejora_max", "repeticion_max"):
        if not isinstance(p.get(k), int) or p.get(k) < 1:
            e.append(f"presupuesto.{k} tiene que ser un entero ≥ 1")
    return e


def errores_contrato(texto: str) -> list[str]:
    e = [f"falta la sección «{s}»" for s in SECCIONES_CONTRATO if s not in texto]
    if "PENDIENTE" in texto:
        e.append("quedan marcas PENDIENTE")
    if "{{" in texto:
        e.append("quedan marcadores {{…}}")
    return e


def errores_veredicto(v: dict, n: int) -> list[str]:
    e = []
    if v.get("ciclo") != n:
        e.append(f"ciclo tiene que ser {n}")
    if v.get("ganador") is not None and not isinstance(v.get("ganador"), str):
        e.append("ganador tiene que ser un id o null")
    if v.get("recomendacion") not in RECOMENDACIONES:
        e.append(f"recomendacion tiene que ser una de {', '.join(RECOMENDACIONES)}")
    for i, h in enumerate(v.get("hallazgos") or []):
        for k in ("candidato", "firma", "gravedad", "lente", "resumen"):
            if not h.get(k):
                e.append(f"hallazgos[{i}].{k} falta")
        if "sensible" in h and not isinstance(h["sensible"], bool):
            e.append(f"hallazgos[{i}].sensible es true o false (expone datos privados o rompe una invariante)")
        if h.get("gravedad") not in GRAVEDADES:
            e.append(f"hallazgos[{i}].gravedad tiene que ser una de {', '.join(GRAVEDADES)}")
    if not isinstance(v.get("descartes", []), list):
        e.append("descartes tiene que ser una lista")
    return e


# --- subcomandos -----------------------------------------------------------------------------------------------

VAGAS = {"ajuste", "ajustes", "pendiente", "pendientes", "cambio", "cambios", "mejora", "mejoras", "arreglo",
         "arreglos", "varios", "parte", "nombre", "tarea", "meta", "fix", "wip", "otros", "cosas", "resolver",
         "backlog", "slice", "fase", "ciclo", "entrada", "de", "del", "la", "el", "los", "las", "y", "en", "a"}


def errores_titulo(titulo: str) -> list[str]:
    """El título dice qué entrega la meta, leído solo: no un código ni una palabra vacía."""
    t = (titulo or "").strip()
    if not t:
        return ["falta el título: qué entrega la meta, en pocas palabras (p. ej. «El Excel con los mismos totales"
                " que el PDF»)"]
    e = []
    if len(t) > 90:
        e.append(f"el título pasa de 90 caracteres ({len(t)}): dilo más corto")
    if "PENDIENTE" in t or "{{" in t or "\n" in t:
        e.append("el título lleva relleno o saltos de línea")
    sin_codigos = re.sub(r"\b(?:[BbSs]|meta|fase|slice|adr|ADR)[ -]?\d+(?:\.\d+)*\b", " ", t)
    palabras = [w.lower() for w in re.findall(r"[^\W\d_]{2,}", sin_codigos)]
    utiles = [w for w in palabras if w not in VAGAS]
    if len(utiles) < 2:
        e.append(f"«{t}» no dice qué entrega: un código (B1, S0) o «ajustes» no se entienden solos; "
                 "di el resultado, p. ej. «El arnés no deja un pase viejo tras un error de argumentos»")
    return e


def nombre_meta(meta: str, estado: dict | None) -> str:
    """«Meta 002 · título»: como se nombra la meta ante el autor, en commits, bitácora y entrega."""
    num = meta.split("-", 1)[0]
    titulo = (estado or {}).get("titulo")
    if not titulo:
        titulo = meta.split("-", 1)[-1].replace("-", " ") + " (título provisional)"
    return f"Meta {num} · {titulo}"


def cmd_titular(a) -> None:
    """Pone o cambia el título de la meta abierta (una abierta con una versión sin títulos, o uno mejor)."""
    root, d, estado, _ = cargar()
    titulo = " ".join(a.titulo).strip()
    e = errores_titulo(titulo)
    if e:
        raise Parado("; ".join(e))
    estado["titulo"] = titulo
    guardar(d, estado)
    print(f"Título: {nombre_meta(d.name, estado)}")


def cmd_nuevo(a) -> None:
    root = raiz_principal()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,40}", a.nombre):
        raise Parado("el nombre va en minúsculas, con guiones, de 2 a 41 caracteres (p. ej. exportar-excel)")
    if re.fullmatch(r"(?:[bs]|meta|fase|slice)-?\d+", a.nombre) or a.nombre in VAGAS:
        raise Parado(f"el nombre «{a.nombre}» es solo un código: di qué entrega (p. ej. reporte-sin-pase-viejo)")
    titulo = (a.titulo or "").strip()
    e = errores_titulo(titulo)
    if e:
        raise Parado("; ".join(e))
    d0, _ = abierta(root)
    if d0 is not None:
        raise Parado(f"ya hay un ciclo abierto: ciclos/{d0.name}/ (retómalo o ciérralo)")
    origen = git(root, "branch", "--show-current", check=False)
    if not origen or subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", "HEAD"],
                                    capture_output=True).returncode:
        raise Parado("hace falta una rama con al menos un commit")
    if origen.startswith("ciclico/"):  # se retoma desde la rama de un ciclo cerrado: el origen sigue siendo el suyo
        previo = next((e for _, e in metas(root) if e.get("rama") == origen), None)
        if previo is None:
            raise Parado(f"la rama {origen} parece de un ciclo, pero no encuentro su estado.json")
        origen = previo["rama_origen"]
    excluir(root, EXCLUIR)
    if git(root, "status", "--porcelain"):
        raise Parado("el árbol tiene cambios sin commit: guárdalos antes de abrir un ciclo")
    nums = [int(m.group(1)) for p in (root / "ciclos").glob("*") if (m := re.match(r"(\d{3})-", p.name))]
    meta = f"{(max(nums) + 1) if nums else 1:03d}-{a.nombre}"
    rama = f"ciclico/{meta}"
    git(root, "switch", "-c", rama)
    d = root / "ciclos" / meta
    d.mkdir(parents=True)
    texto_meta = " ".join(a.meta).strip()
    nombre_completo = nombre_meta(meta, {"titulo": titulo})
    for nombre in ("contrato.md", "guardia.json", "bitacora.md", "descartados.md"):
        t = (FORMATOS / nombre).read_text(encoding="utf-8")
        t = t.replace("{{NOMBRE}}", nombre_completo.replace('"', "'"))
        t = t.replace("{{META}}", meta).replace("{{FECHA}}", hoy()).replace("{{RAMA}}", rama)
        t = t.replace("{{PEDIDO}}", texto_meta.replace("\n", " ").replace('"', "'"))
        (d / nombre).write_text(t, encoding="utf-8")
    (root / ".ocultas" / meta).mkdir(parents=True, exist_ok=True)
    estado = {"metodo": VERSION, "meta": meta, "titulo": titulo, "pedido": texto_meta, "rama": rama, "rama_origen": origen,
              "origen_sha": git(root, "rev-parse", "HEAD"), "fase": "contrato", "resultado": None, "base": None,
              "ciclo": 0, "marcador_vigente": None, "puntaje_vigente": None, "hallazgos_vigentes": None,
              "ultimo_integrado": None, "historial": [], "menores": [], "copias_vistas": [], "abierto": hoy()}
    guardar(d, estado)
    print(json.dumps({"meta": meta, "nombre": nombre_completo, "rama": rama, "carpeta": f"ciclos/{meta}/", "ocultas": f".ocultas/{meta}/",
                      "rama_origen": origen}, ensure_ascii=False))


def cmd_congelar(a) -> None:
    root, d, estado, guardia = cargar()
    exigir_fase(estado, "contrato")
    meta = d.name
    errs = errores_guardia(guardia) + errores_contrato((d / "contrato.md").read_text(encoding="utf-8"))
    if errs:
        raise Parado("el contrato no se puede congelar: " + "; ".join(errs))
    reglas = vedados(guardia, meta)
    for p in reglas["congelados"]:
        if not (root / rel(p).rstrip("/")).exists():
            raise Parado(f"lo congelado no existe: {p}")
    if any(m["tipo"] == "oculta" for m in guardia["medicion"]):
        if not any((root / ".ocultas" / meta).rglob("*")):
            raise Parado(f"hay criterios ocultos pero .ocultas/{meta}/ está vacía")
    excluir(root, [f"/{rel(e).rstrip('/')}" for e in guardia.get("enlazar") or []])
    cambios = [rel(l[3:].split(" -> ")[-1].strip('"')) for l in git(root, "status", "--porcelain",
                                                                         "--untracked-files=all").splitlines()]
    permitidos = list(guardia["congelados"]) + [f"ciclos/{meta}/"]
    ajenos = [c for c in cambios if not coincide(c, permitidos)]
    if ajenos:
        raise Parado("en el contrato solo se escriben las pruebas congeladas y ciclos/<meta>/; también cambió: "
                     + ", ".join(ajenos[:10]))
    fd, idx = tempfile.mkstemp(prefix="ciclico-idx-")
    os.close(fd)
    os.unlink(idx)
    env = dict(os.environ, GIT_INDEX_FILE=idx)
    try:
        git(root, "read-tree", "HEAD", env=env)
        git(root, "add", "-A", env=env)
        arbol = git(root, "write-tree", env=env)
    finally:
        if os.path.exists(idx):
            os.unlink(idx)
    previo = commit_de(root, arbol, git(root, "rev-parse", "HEAD"), "medición de la base")
    destino = d / "candidatos" / "c0-h0"
    criterios = medir_commit(root, d, {"base": None}, guardia, previo, destino)
    desvios = []
    for m in guardia["medicion"]:
        c = criterios[m["id"]]
        esperado = m["al_congelar"] == "pasa"
        if c["pasa"] != esperado:
            pista = ""
            if m["tipo"] in ("regresion", "caracterizacion") and not c["pasa"]:
                pista = " (lo que ya funcionaba falla en la base: ¿dependencia rota? → investigador)"
            if m["tipo"] in ("aceptacion", "oculta") and c["pasa"]:
                pista = " (una prueba de algo que aún no existe no puede pasar: no prueba nada)"
            desvios.append(f"{m['id']} · {m['nombre']}: se esperaba «{m['al_congelar']}» y dio "
                           f"«{'pasa' if c['pasa'] else 'falla'}»{pista}")
    pasa = sum(1 for c in criterios.values() if c["pasa"])
    escribir_json(destino / "marcador.json", {"id": "c0-h0", "arbol": arbol, "padre": None, "archivos": [],
                                              "vedados": {}, "regresiones": [], "criterios": criterios,
                                              "pasa": pasa, "total": len(criterios), "diff": ""})
    if desvios:
        raise Parado("la base no da lo esperado; no se congela: " + " | ".join(desvios)
                     + f" (detalle en ciclos/{meta}/candidatos/c0-h0/)")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", f"Congela el contrato de {nombre_meta(meta, estado)}")
    estado.update({"base": git(root, "rev-parse", "HEAD"), "fase": "ciclos", "ciclo": 0,
                   "marcador_vigente": {k: c["pasa"] for k, c in criterios.items()},
                   "puntaje_vigente": puntaje(pasa, DESCONOCIDO, DESCONOCIDO)})
    guardar(d, estado)
    git(root, "add", "-A", "--", f"ciclos/{meta}")
    git(root, "commit", "-q", "-m", f"Abre los ciclos de {nombre_meta(meta, estado)}")
    print(f"Congelado: base {estado['base'][:9]} · {pasa}/{len(criterios)} criterios pasan en la base, como se "
          f"esperaba · intensidad {guardia['intensidad']} · hasta {guardia['presupuesto']['ciclos_max']} ciclos")


def cmd_enlazar(a) -> None:
    root, d, estado, guardia = cargar()
    copia = copia_valida(root, a.copia)
    hechos = []
    for e in guardia.get("enlazar") or []:
        src, dst = root / e, copia / e
        if src.exists() and not dst.exists():
            os.symlink(src, dst, target_is_directory=src.is_dir())
            hechos.append(e)
    print("Enlazado: " + (", ".join(hechos) if hechos else "nada que enlazar"))


def cmd_medir(a) -> None:
    root, d, estado, guardia = cargar()
    exigir_fase(estado, "ciclos")
    if not ID_CANDIDATO.match(a.id):
        raise Parado("el id es cN-hK, p. ej. c2-h1")
    copia = copia_valida(root, a.copia)
    arbol, padre = arbol_de(copia)
    cabeza = git(root, "rev-parse", estado["rama"])
    if padre != cabeza:
        raise Parado(f"la copia nació de {padre[:9]} y la rama está en {cabeza[:9]}: se mide solo lo que nace "
                     "de la cabeza del ciclo")
    sha = commit_de(root, arbol, padre, f"candidato {a.id}")
    nombres = [n for n in git(root, "diff", "--name-only", padre, sha).splitlines() if n]
    malos = toca(nombres, vedados(guardia, d.name))
    destino = d / "candidatos" / a.id
    criterios = medir_commit(root, d, estado, guardia, sha, destino)
    vig = estado.get("marcador_vigente") or {}
    regresiones = [k for k, c in criterios.items() if vig.get(k) and not c["pasa"]]
    diff = git(root, "diff", padre, sha)
    (destino / "diff.patch").write_text(diff + ("\n" if diff else ""), encoding="utf-8")
    stat = git(root, "diff", "--shortstat", padre, sha).strip()
    pasa = sum(1 for c in criterios.values() if c["pasa"])
    escribir_json(destino / "marcador.json", {"id": a.id, "arbol": arbol, "padre": padre, "copia": str(copia),
                                              "archivos": nombres, "vedados": malos, "regresiones": regresiones,
                                              "criterios": criterios, "pasa": pasa, "total": len(criterios),
                                              "diff": stat})
    if str(copia) not in estado["copias_vistas"]:
        estado["copias_vistas"].append(str(copia))
        guardar(d, estado)
    print(f"{a.id}: {pasa}/{len(criterios)} criterios · regresiones: {', '.join(regresiones) or 'ninguna'} · "
          f"vedados: {sum(len(v) for v in malos.values()) or 'ninguno'} · {stat or 'sin cambios'}")


def cmd_ranking(a) -> None:
    root, d, estado, guardia = cargar()
    filas = []
    for f in sorted((d / "candidatos").glob(f"c{a.n}-h*/marcador.json")):
        m = leer_json(f)
        lineas = sum(int(x) for x in re.findall(r"(\d+) (?:insertion|deletion)", m.get("diff") or ""))
        filas.append(((not m["vedados"], not m["regresiones"], m["pasa"], -lineas), m, lineas))
    if not filas:
        raise Parado(f"no hay candidatos medidos del ciclo {a.n}")
    sin_informe = [m["id"] for _, m, _ in filas if not (d / "candidatos" / m["id"] / "informe.md").exists()]
    if sin_informe:  # B18: sin informe, el juez no ve lo que el marcador no puede medir
        raise Parado("falta informe.md de " + ", ".join(sin_informe) + ": vuelve a lanzar a su verificador (lo "
                     "escribe con Write, no desde la shell) antes de las críticas")
    filas.sort(key=lambda x: x[0], reverse=True)
    for i, (_, m, lineas) in enumerate(filas, 1):
        apto = "apto" if not m["vedados"] and not m["regresiones"] else "NO APTO"
        print(f"{i}. {m['id']} · {m['pasa']}/{m['total']} · {apto} · regresiones: "
              f"{', '.join(m['regresiones']) or '—'} · vedados: {json.dumps(m['vedados'], ensure_ascii=False)} · "
              f"{lineas} líneas")


def cmd_revisar(a) -> None:
    """Valida el veredicto del ciclo N antes de tocar ninguna copia: formato y que el ganador sea el que da la regla."""
    root, d, estado, _ = cargar()
    exigir_fase(estado, "ciclos")
    fv = d / "veredictos" / f"c{a.n}.json"
    if not fv.exists():
        raise Parado(f"falta veredictos/c{a.n}.json")
    v = leer_json(fv)
    errs = errores_veredicto(v, a.n) or errores_ganador(d, a.n, v, estado)
    if errs:
        raise Parado("el veredicto no sigue la regla: " + "; ".join(errs) + " (vuelve a lanzar al juez con esto)")
    _, vig = vigente_ajustado(estado, v)
    print(f"Veredicto c{a.n} válido: ganador {v.get('ganador') or 'ninguno'} · vigente {vig}")


def cmd_integrar(a) -> None:
    root, d, estado, guardia = cargar()
    exigir_fase(estado, "ciclos")
    m_id = ID_CANDIDATO.match(a.id)
    if not m_id:
        raise Parado("el id es cN-hK")
    n = int(m_id.group(1))
    copia = copia_valida(root, a.copia)
    fm = d / "candidatos" / a.id / "marcador.json"
    fv = d / "veredictos" / f"c{n}.json"
    if not fm.exists():
        raise Parado(f"{a.id} no está medido (ciclo.py medir)")
    if not fv.exists():
        raise Parado(f"no hay veredicto del ciclo {n}: integra solo lo que elige el juez")
    marcador, veredicto = leer_json(fm), leer_json(fv)
    errs = errores_veredicto(veredicto, n)
    if errs:
        raise Parado("el veredicto no es válido: " + "; ".join(errs))
    if veredicto.get("ganador") != a.id:
        raise Parado(f"el juez eligió {veredicto.get('ganador')}, no {a.id}")
    if marcador["vedados"] or marcador["regresiones"]:
        raise Parado(f"{a.id} toca lo vedado o rompe lo que pasaba: {marcador['vedados']} {marcador['regresiones']}")
    arbol, padre = arbol_de(copia)
    if arbol != marcador["arbol"]:
        raise Parado("la copia cambió después de medirla: se integra solo lo medido (vuelve a medir)")
    if padre != git(root, "rev-parse", "HEAD") or git(root, "branch", "--show-current") != estado["rama"]:
        raise Parado(f"la rama {estado['rama']} se movió desde que nació la copia")
    hs = hallazgos_de(veredicto, a.id)
    nuevo = puntaje(marcador["pasa"], cuenta(hs, "bloqueante"), cuenta(hs, "mayor"))
    _, vig = vigente_ajustado(estado, veredicto)
    porque = mejora(marcador["pasa"], hs, vig)
    if porque:
        raise Parado(f"{a.id} {porque}")
    errs = errores_ganador(d, n, veredicto, estado)
    if errs:
        raise Parado("el veredicto no sigue la regla: " + "; ".join(errs) + " (vuelve a lanzar al juez con esto)")
    titulo = a.titulo.strip().replace("\n", " ")[:72]
    sha = commit_de(root, arbol, padre, f"Ciclo {n} · {a.id}: {titulo}")
    git(root, "merge", "--ff-only", "-q", sha)
    estado.update({"marcador_vigente": {k: c["pasa"] for k, c in marcador["criterios"].items()},
                   "puntaje_vigente": nuevo, "ultimo_integrado": n,
                   "hallazgos_vigentes": graves(hs)})
    guardar(d, estado)
    motivo = borrar_copia(root, copia)
    print(f"Integrado: {a.id} como {sha[:9]} · {marcador['pasa']}/{marcador['total']} · puntaje {nuevo}"
          f"{aviso_candado(motivo)}")


def cmd_descartar(a) -> None:
    root, d, estado, guardia = cargar()
    m_id = ID_CANDIDATO.match(a.id)
    if not m_id:
        raise Parado("el id es cN-hK")
    n = int(m_id.group(1))
    c = Path(a.copia).resolve()
    if not es_copia(root, c):
        raise Parado(f"«{a.copia}» no es una copia de .claude/worktrees/ de este repo")
    diff = ""
    if c.is_dir():  # una copia sin cambios puede no existir ya: Claude Code la borra sola
        arbol, padre = arbol_de(c)
        diff = git(root, "diff", padre, commit_de(root, arbol, padre, f"descartado {a.id}"))
    copia = c
    if diff:
        (d / "intentos").mkdir(exist_ok=True)
        (d / "intentos" / f"{a.id}.patch").write_text(diff + "\n", encoding="utf-8")
    fv = d / "veredictos" / f"c{n}.json"
    nota = {}
    if fv.exists():
        nota = next((x for x in leer_json(fv).get("descartes") or [] if x.get("candidato") == a.id), {})
    titulo = titulos_hipotesis(d, n).get(a.id.split("-")[1], "sin título")
    with (d / "descartados.md").open("a", encoding="utf-8") as h:
        h.write(f"- **{a.id} · {titulo}** · {hoy()} · por qué: {nota.get('por_que', 'sin motivo registrado')} · "
                f"lección: {nota.get('leccion', 'sin lección registrada')}"
                f"{f' · intento: intentos/{a.id}.patch' if diff else ''}\n")
    motivo = borrar_copia(root, copia) if copia.exists() else None
    print(f"Descartado: {a.id} · {'patch guardado' if diff else 'sin cambios'}{aviso_candado(motivo)}")


def cmd_registrar(a) -> None:
    root, d, estado, guardia = cargar()
    exigir_fase(estado, "ciclos")
    n = a.n
    fv = d / "veredictos" / f"c{n}.json"
    if not fv.exists():
        raise Parado(f"falta veredictos/c{n}.json")
    v = leer_json(fv)
    errs = errores_veredicto(v, n)
    if errs:
        raise Parado("el veredicto no es válido: " + "; ".join(errs))
    if any(h["ciclo"] == n for h in estado["historial"]):
        raise Parado(f"el ciclo {n} ya está registrado")
    if not v.get("ganador") or estado.get("ultimo_integrado") != n:
        errs = errores_ganador(d, n, v, estado)
        if errs:
            raise Parado("el veredicto no sigue la regla: " + "; ".join(errs) + " (vuelve a lanzar al juez con esto)")
    if n != estado["ciclo"] + (0 if n == 0 else 1):
        raise Parado(f"toca registrar el ciclo {estado['ciclo'] + 1}, no el {n}")
    mejoro = False
    if n == 0:
        hs = hallazgos_de(v, "c0-h0")
        estado["hallazgos_vigentes"] = [{k: h[k] for k in ("firma", "gravedad", "resumen")} for h in hs
                                        if h["gravedad"] != "menor"]
        estado["puntaje_vigente"] = puntaje(estado["puntaje_vigente"][0], cuenta(hs, "bloqueante"),
                                            cuenta(hs, "mayor"))
    elif v.get("ganador"):
        if estado.get("ultimo_integrado") != n:
            raise Parado(f"el juez eligió {v['ganador']} y no está integrado (ciclo.py integrar)")
        mejoro = True
    else:  # sin ganador, lo vigente sigue, con lo que este ciclo halló también en él
        estado["hallazgos_vigentes"], estado["puntaje_vigente"] = vigente_ajustado(estado, v)
    pendientes = []
    for f in (d / "candidatos").glob(f"c{n}-h*/marcador.json") if n else []:
        c = leer_json(f).get("copia") or ""
        if c and Path(c).exists() and es_copia(root, Path(c)):
            pendientes.append(f.parent.name)
    if pendientes:
        raise Parado("quedan copias sin descartar: " + ", ".join(pendientes))
    abiertas = [h["firma"] for h in estado.get("hallazgos_vigentes") or []]
    menores = [{"ciclo": n, "candidato": h["candidato"], "firma": h["firma"], "resumen": h["resumen"]}
               for h in v.get("hallazgos") or [] if h["gravedad"] == "menor"
               and h["candidato"] == (v.get("ganador") or "c0-h0")]
    estado["menores"].extend(menores)
    estado["historial"].append({"ciclo": n, "ganador": v.get("ganador"), "mejoro": mejoro,
                                "firmas_abiertas": abiertas, "recomendacion": v["recomendacion"],
                                "motivo": v.get("motivo", ""), "fecha": hoy()})
    estado["ciclo"] = n
    guardar(d, estado)
    titulos = titulos_hipotesis(d, n)
    filas = []
    for f in sorted((d / "candidatos").glob(f"c{n}-h*/marcador.json")):
        m = leer_json(f)
        hk = m["id"].split("-")[1]
        dec = "integrado" if m["id"] == v.get("ganador") else "descartado"
        filas.append(f"| {m['id']} | {titulos.get(hk, '—')} | {m['pasa']}/{m['total']} | "
                     f"{'sí' if m['vedados'] else 'no'} | {', '.join(m['regresiones']) or '—'} | {dec} |")
    hs_todos = v.get("hallazgos") or []
    with (d / "bitacora.md").open("a", encoding="utf-8") as h:
        h.write(f"\n## Ciclo {n} · {hoy()} · {'mejora integrada' if mejoro else ('diagnóstico de la base' if n == 0 else 'sin avance')}\n\n")
        if filas:
            h.write("| Candidato | Hipótesis | Criterios | Toca lo vedado | Regresiones | Decisión |\n"
                    "| --- | --- | --- | --- | --- | --- |\n" + "\n".join(filas) + "\n\n")
        h.write(f"- Hallazgos: {cuenta(hs_todos, 'bloqueante')} bloqueantes · {cuenta(hs_todos, 'mayor')} mayores · "
                f"{cuenta(hs_todos, 'menor')} menores (detalle en veredictos/c{n}.md)\n")
        h.write(f"- Abiertos tras el ciclo: {', '.join(abiertas) or 'ninguno'}\n")
        h.write(f"- Recomendación del juez: {v['recomendacion']} · {v.get('motivo', '')}\n")
        for x in v.get("descartes") or []:
            h.write(f"- Lección de {x.get('candidato')}: {x.get('leccion', '—')}\n")
    git(root, "add", "-A", "--", f"ciclos/{d.name}")
    git(root, "commit", "-q", "-m", f"Registra el ciclo {n} de {nombre_meta(d.name, estado)}")
    print(f"Registrado: ciclo {n} · {'mejoró' if mejoro else 'no mejoró'} · abiertos: {len(abiertas)} · "
          f"recomendación {v['recomendacion']}")


def decidir(estado: dict, guardia: dict) -> dict:
    """Las reglas de parada, en orden. Puras: las prueban test_ciclo.py."""
    hist = estado.get("historial") or []
    ciclos = [h for h in hist if h["ciclo"] > 0]
    p = guardia.get("presupuesto") or {}
    vig = estado.get("marcador_vigente") or {}
    abiertas = estado.get("hallazgos_vigentes")
    siguiente = (ciclos[-1]["ciclo"] + 1) if ciclos else 1
    if hist and hist[-1]["recomendacion"] == "escalar":
        return {"decision": "escalar", "motivo": hist[-1].get("motivo") or "el juez pide escalar"}
    if hist and vig and all(vig.values()) and abiertas == []:
        return {"decision": "suficiente", "motivo": "todos los criterios pasan y no quedan bloqueantes ni mayores"}
    if len(ciclos) >= p.get("ciclos_max", 6):
        return {"decision": "agotado", "motivo": f"se usaron los {len(ciclos)} ciclos del presupuesto"}
    r = p.get("repeticion_max", 2)
    if len(ciclos) >= r and len(hist) > r:
        # abierto antes de los últimos r ciclos y en cada uno de ellos: sobrevivió r intentos de arreglarlo
        persistentes = set(hist[-1]["firmas_abiertas"])
        for h in hist[-(r + 1):]:
            persistentes &= set(h["firmas_abiertas"])
        if persistentes:
            return {"decision": "estancado", "motivo": f"siguen abiertos tras {r} ciclos que intentaron cerrarlos: "
                                                       + ", ".join(sorted(persistentes))}
    s = p.get("sin_mejora_max", 2)
    if len(ciclos) >= s and not any(h["mejoro"] for h in ciclos[-s:]):
        return {"decision": "estancado", "motivo": f"{s} ciclos seguidos sin mejora integrada"}
    return {"decision": "seguir", "ciclo": siguiente,
            "motivo": f"abiertos: {', '.join(h['firma'] for h in abiertas or []) or 'sin diagnóstico'} · "
                      f"criterios que fallan: {', '.join(k for k, ok in vig.items() if not ok) or 'ninguno'}"}


def cmd_siguiente(a) -> None:
    root, d, estado, guardia = cargar()
    exigir_fase(estado, "ciclos")
    print(json.dumps(decidir(estado, guardia), ensure_ascii=False))


def cmd_cerrar(a) -> None:
    root, d, estado, guardia = cargar()
    exigir_fase(estado, "contrato", "ciclos")
    if a.resultado not in RESULTADOS:
        raise Parado(f"el resultado es uno de {', '.join(RESULTADOS)}")
    if a.resultado == "suficiente" and (estado["fase"] != "ciclos"
                                        or decidir(estado, guardia)["decision"] != "suficiente"):
        raise Parado("«suficiente» solo cuando las reglas lo dicen (ciclo.py siguiente)")
    if a.resultado in ("bloqueado",) and not any((d / "bloqueos").glob("*.md")):
        raise Parado("un bloqueo se cierra con su confirmación en bloqueos/ (agente investigador)")
    ocultas = root / ".ocultas" / d.name
    if ocultas.is_dir():
        dst = d / "ocultas"
        shutil.copytree(ocultas, dst, dirs_exist_ok=True)
        shutil.rmtree(ocultas)
    for c in estado.get("copias_vistas") or []:
        if Path(c).exists() and es_copia(root, Path(c)):
            borrar_copia(root, Path(c))
    estado.update({"fase": "entrega", "resultado": a.resultado, "cerrado_con": a.motivo or ""})
    guardar(d, estado)
    print(f"En entrega: {d.name} · {a.resultado}. Falta entrega.md (agente relator) y ciclo.py terminar.\n"
          f"Integrar: {comando_fusion(estado)}")


def cmd_terminar(a) -> None:
    root, d, estado, guardia = cargar()
    exigir_fase(estado, "entrega")
    f = d / "entrega.md"
    if not f.exists():
        raise Parado("falta entrega.md")
    texto = f.read_text(encoding="utf-8")
    faltan = [s for s in SECCIONES_ENTREGA if s not in texto]
    if faltan or "PENDIENTE" in texto:
        raise Parado("entrega.md incompleta: " + ", ".join(faltan or ["quedan marcas PENDIENTE"]))
    if comando_fusion(estado) not in texto:  # B21: una ruta armada a mano puede no existir
        raise Parado(f"entrega.md no trae el comando de integración tal cual; en «Cómo integrarlo» va: "
                     f"{comando_fusion(estado)} (vuelve a lanzar al relator con esa línea)")
    estado["fase"] = "cerrado"
    estado["cerrado"] = hoy()
    guardar(d, estado)
    rutas = [f"ciclos/{d.name}"] + (["docs/BACKLOG.md"] if (root / "docs" / "BACKLOG.md").exists() else [])
    git(root, "add", "-A", "--", *rutas)
    git(root, "commit", "-q", "-m", f"Cierra {nombre_meta(d.name, estado)}: {estado['resultado']}")
    print(f"Cerrado: {nombre_meta(d.name, estado)} · {estado['resultado']} · rama {estado['rama']} sin tocar {estado['rama_origen']}.\n"
          f"Para verlo: ciclo.py ver · Para integrarlo (lo decide el autor): {comando_fusion(estado)}")


def meta_para_ver(root: Path, nombre: str | None) -> tuple[Path, dict]:
    """La meta pedida, o la abierta, o la última cerrada."""
    todas = list(metas(root))
    if not todas:
        raise Parado("no hay ciclos en este repo")
    if nombre:
        elegidas = [(d, e) for d, e in todas if d.name == nombre or d.name.split("-", 1)[-1] == nombre]
        if not elegidas:
            raise Parado(f"no hay una meta «{nombre}»: " + ", ".join(d.name for d, _ in todas))
        return elegidas[-1]
    d, e = abierta(root)
    return (d, e) if d is not None else todas[-1]


def deshecha(root: Path, estado: dict) -> str | None:
    """El commit que deshizo la integración de la meta, si es lo último que le pasó en su origen."""
    r = subprocess.run(["git", "-C", str(root), "log", estado.get("rama_origen", "-"), "-E", "--format=%H %B%x00",
                        f"--grep=^Ciclico-(deshace|reintegra): {re.escape(estado.get('rama', '-'))}$"],
                       capture_output=True, text=True)
    ultimo = r.stdout.split("\x00")[0].strip() if r.returncode == 0 else ""
    return ultimo.split()[0] if ultimo and f"Ciclico-deshace: {estado.get('rama')}" in ultimo else None


def integrada(root: Path, estado: dict) -> bool:
    rama, origen = estado.get("rama", "-"), estado.get("rama_origen", "-")
    if subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", "-q", f"refs/heads/{rama}"],
                      capture_output=True).returncode:
        # sin la rama (borrada, o un clon): la carpeta de la meta solo llega al origen integrándola
        r = subprocess.run(["git", "-C", str(root), "show", f"{origen}:ciclos/{estado.get('meta', '-')}/estado.json"],
                           capture_output=True, text=True)
        try:
            dentro_origen = r.returncode == 0 and json.loads(r.stdout).get("fase") == "cerrado"
        except ValueError:
            dentro_origen = False
        return dentro_origen and not deshecha(root, estado)
    return subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", rama, origen],
                          capture_output=True).returncode == 0 and not deshecha(root, estado)


def abiertos(d: Path, estado: dict) -> dict:
    """Lo grave que queda abierto al cerrar, separado en lo que ya traía el origen y lo que la meta introdujo."""
    v0 = d / "veredictos" / "c0.json"
    base = {h["firma"] for h in (leer_json(v0).get("hallazgos") or []) if h.get("candidato") == "c0-h0"} \
        if v0.exists() else set()
    hs = estado.get("hallazgos_vigentes") or []
    nuevos = [h for h in hs if h["gravedad"] == "bloqueante" and h["firma"] not in base]
    return {"nuevos": nuevos, "sensibles": [h for h in nuevos if h.get("sensible")],
            "previos": [h for h in hs if h["gravedad"] == "bloqueante" and h["firma"] in base],
            "mayores": [h for h in hs if h["gravedad"] == "mayor"], "mejoro": bool(estado.get("ultimo_integrado"))}


def opciones(root: Path, d: Path, estado: dict) -> dict:
    """La pregunta del cierre: opciones, orden, recomendada (la primera) y qué hacer si nadie contesta. El conductor
    la copia tal cual; así una mala recomendación no depende del criterio de un agente (B11)."""
    o, res, origen = abiertos(d, estado), estado.get("resultado"), estado.get("rama_origen")
    firmas = lambda hs: ", ".join(h["firma"] for h in hs)  # noqa: E731
    integrar = {"etiqueta": f"Integrar a {origen}", "accion": "fusionar",
                "consecuencia": f"Lo logrado entra a {origen}.", "deshacer": "ciclo.py deshacer (un commit que lo revierte)"}
    ver = {"etiqueta": "Ver la entrega", "accion": "ver", "consecuencia": "Abre la entrega en el navegador; no cambia "
           "nada y después se vuelve a preguntar.", "deshacer": "no hace falta"}
    dejar = {"etiqueta": "Dejarlo en la rama", "accion": "nada", "consecuencia": f"No se toca {origen}; todo queda en "
             f"{estado.get('rama')}.", "deshacer": "no hace falta"}
    seguir = {"etiqueta": "Seguir en una meta nueva", "accion": "meta-nueva", "consecuencia": f"No se toca {origen}: "
              "una meta nueva parte de esta rama para lo abierto y al integrarla entra todo junto.",
              "deshacer": "no hace falta (nada entra a " + str(origen) + ")"}
    if integrada(root, estado):
        lista = [{**dejar, "etiqueta": "Dejarlo así", "consecuencia": f"Ya está integrada en {origen}."}, ver,
                 {"etiqueta": "Deshacer la integración", "accion": "deshacer", "consecuencia": f"Revierte la "
                  f"integración en {origen} con un commit propio.", "deshacer": "ciclo.py fusionar la vuelve a integrar"}]
        por_que = "ya está integrada"
    elif res == "bloqueado":
        lista = [{"etiqueta": "Meta nueva con la opción X", "accion": "meta-nueva", "consecuencia": "Hasta tres, una "
                  "por opción de bloqueos/<n>.md, la recomendada primero.", "deshacer": "no hace falta"}, ver, dejar]
        por_que = "la meta se bloqueó: decide el autor entre las opciones del bloqueo"
    elif o["nuevos"]:
        seguir["etiqueta"] = "Arreglarlo en una meta nueva"
        lista = [seguir, ver, dejar]
        por_que = f"la meta introdujo bloqueantes que siguen abiertos ({firmas(o['nuevos'])})"
        if o["sensibles"]:
            por_que += "; exponen datos privados o rompen una invariante, así que no se integran"
        else:
            lista.insert(2, {**integrar, "etiqueta": "Integrar de todos modos", "accion": "fusionar --con-bloqueantes",
                             "consecuencia": f"{origen} queda con {firmas(o['nuevos'])}; pide un motivo en una línea "
                             "que se guarda en el commit."})
    elif res == "suficiente" or not o["mayores"]:
        lista = [integrar, ver, dejar]
        if res != "suficiente":
            integrar["consecuencia"] += " Lo que queda son menores: van al BACKLOG, no a otra meta."
        por_que = "cumple" if res == "suficiente" else "lo que queda abierto es solo pulido"
        if not o["mejoro"] and res != "suficiente":
            lista, por_que = [dejar, ver, integrar], "no hubo ninguna mejora integrada: no hay nada nuevo que llevar"
    elif o["mejoro"]:
        lista = [{**integrar, "etiqueta": "Integrar y seguir", "accion": "fusionar y meta-nueva", "consecuencia":
                  f"Lo logrado entra a {origen} y una meta nueva sigue con {firmas(o['mayores'])}."},
                 {**integrar, "etiqueta": "Integrar y anotar", "consecuencia": f"Lo logrado entra a {origen}; lo "
                  "abierto queda en el BACKLOG."}, ver, dejar]
        por_que = f"mejoró y quedan mayores abiertos ({firmas(o['mayores'])})"
    else:
        lista, por_que = [seguir, ver, dejar], "no hubo ninguna mejora integrada y quedan mayores abiertos"
    lista[0] = {**lista[0], "recomendada": True}
    return {"pregunta": f"¿Qué hago con {nombre_meta(d.name, estado)}?", "por_que": por_que, "opciones": lista,
            "sin_respuesta": "nada: no se integra; se dan los comandos para verlo e integrarlo",
            "bloqueantes_previos": firmas(o["previos"]) or None}


def comando_fusion(estado: dict) -> str:
    """Integrar es siempre con `fusionar`, que frena los bloqueantes; un `git merge` a mano se los saltaría."""
    return f'python3 "{Path(__file__).resolve()}" fusionar {estado.get("meta", "")}'.rstrip()


def cmd_ver(a) -> None:
    import tempfile
    import webbrowser
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import pagina
    root = raiz_principal()
    d, estado = meta_para_ver(root, a.meta)
    f = d / "entrega.md"
    texto = f.read_text(encoding="utf-8") if f.exists() else \
        "## Sin entrega todavía\n\nLa meta sigue abierta; la bitácora va abajo.\n\n" + \
        ((d / "bitacora.md").read_text(encoding="utf-8") if (d / "bitacora.md").exists() else "")
    mb = d / "candidatos" / "c0-h0" / "marcador.json"
    base = {k: v.get("pasa") for k, v in (leer_json(mb).get("criterios") or {}).items()} if mb.exists() else None
    comando = comando_fusion(estado) if estado.get("fase") == "cerrado" and not integrada(root, estado) else ""
    destino = Path(tempfile.gettempdir()) / "metodo-ciclico" / f"{root.name}-{d.name}.html"
    pagina.escribir(destino, d.name, estado, texto, root, comando, base, nombre_meta(d.name, estado))
    print(f"Página: {destino}")
    if not a.no_abrir and not os.environ.get("CICLICO_NO_ABRIR"):
        print("Abierta en el navegador." if webbrowser.open(destino.as_uri()) else
              "No encontré navegador: abre la ruta de arriba.")


def cmd_opciones(a) -> None:
    root = raiz_principal()
    d, estado = meta_para_ver(root, a.meta)
    exigir_fase(estado, "cerrado")
    print(json.dumps(opciones(root, d, estado), ensure_ascii=False, indent=2))


def cmd_fusionar(a) -> None:
    """Integra una meta cerrada a su rama de origen. Solo cuando el autor lo eligió."""
    root = raiz_principal()
    d, estado = meta_para_ver(root, a.meta)
    exigir_fase(estado, "cerrado")
    o = abiertos(d, estado)
    if o["sensibles"]:
        raise Parado(f"no se integra: {', '.join(h['firma'] for h in o['sensibles'])} expone datos privados o rompe "
                     "una invariante, y la meta lo introdujo. Arréglalo en una meta nueva que parta de esta rama")
    motivo = (a.con_bloqueantes or "").strip()
    if o["nuevos"] and len(motivo.split()) < 3:
        raise Parado(f"la meta deja bloqueantes abiertos que introdujo ({', '.join(h['firma'] for h in o['nuevos'])}): "
                     "lo seguro es arreglarlo en una meta nueva que parta de esta rama. Para integrar de todos modos: "
                     "fusionar --con-bloqueantes \"<por qué, en una línea>\"")
    if git(root, "status", "--porcelain").strip():
        raise Parado("el árbol tiene cambios sin commit: guárdalos o descártalos antes de integrar")
    rama, origen = estado["rama"], estado["rama_origen"]
    for r in (rama, origen):
        if subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", "-q", f"refs/heads/{r}"],
                          capture_output=True).returncode:
            raise Parado(f"no existe la rama {r}")
    if integrada(root, estado):
        raise Parado(f"{rama} ya está integrada en {origen}")
    cuerpo = f"\n\nCon bloqueantes abiertos: {', '.join(h['firma'] for h in o['nuevos'])}\nMotivo: {motivo}" \
        if o["nuevos"] else ""
    previo = deshecha(root, estado)
    git(root, "switch", "-q", origen)
    if previo:  # se deshizo antes: se vuelve a integrar revirtiendo esa reversión
        r = subprocess.run(["git", "-C", str(root), "revert", "--no-edit", previo], capture_output=True, text=True)
        if r.returncode == 0:
            git(root, "commit", "-q", "--amend", "-m", f"Integra otra vez {nombre_meta(d.name, estado)} "
                f"({estado.get('resultado')}){cuerpo}\n\nCiclico-reintegra: {rama}")
    else:
        r = subprocess.run(["git", "-C", str(root), "merge", "--no-ff", "-q", rama, "-m",
                            f"Integra {nombre_meta(d.name, estado)} ({estado.get('resultado')}){cuerpo}"],
                           capture_output=True, text=True)
    if r.returncode:
        subprocess.run(["git", "-C", str(root), "revert" if previo else "merge", "--abort"], capture_output=True)
        git(root, "switch", "-q", rama)
        raise Parado(f"el merge choca con {origen} y quedó deshecho; resuélvelo a mano: "
                     f"git switch {origen} && git merge --no-ff {rama}")
    print(f"Integrado: {nombre_meta(d.name, estado)} · {rama} → {origen} ({git(root, 'rev-parse', '--short', 'HEAD').strip()}).")


def cmd_deshacer(a) -> None:
    """Revierte la integración de una meta con un commit propio en su origen (B13)."""
    root = raiz_principal()
    d, estado = meta_para_ver(root, a.meta)
    exigir_fase(estado, "cerrado")
    rama, origen = estado["rama"], estado["rama_origen"]
    if not integrada(root, estado):
        raise Parado(f"{rama} no está integrada en {origen}: no hay nada que deshacer")
    if git(root, "status", "--porcelain").strip():
        raise Parado("el árbol tiene cambios sin commit: guárdalos o descártalos antes de deshacer")
    punta = git(root, "rev-parse", rama).strip()
    merges = [l.split() for l in git(root, "log", origen, "--merges", "--format=%H %P").splitlines()]
    m = next((x[0] for x in merges if punta in x[2:]), None)
    if not m:
        raise Parado(f"no encuentro el merge de {rama} en {origen} (¿se integró a mano o por avance rápido?)")
    encima = [b for b in git(root, "branch", "--contains", m, "--format=%(refname:short)").split() if b != origen]
    if encima and not a.aun_asi:
        raise Parado(f"{', '.join(encima)} ya parte de esta integración: si se deshace, al integrar esas ramas su "
                     "código llegaría sin esta base. Ciérralas o deséchalas antes, o repite con --aun-asi")
    git(root, "switch", "-q", origen)
    r = subprocess.run(["git", "-C", str(root), "revert", "-m", "1", "--no-edit", m], capture_output=True, text=True)
    if r.returncode:
        subprocess.run(["git", "-C", str(root), "revert", "--abort"], capture_output=True)
        raise Parado(f"deshacer choca con lo que entró después a {origen} y quedó como estaba; a mano: "
                     f"git switch {origen} && git revert -m 1 {m[:9]}")
    git(root, "commit", "-q", "--amend", "-m", f"Deshace la integración de {nombre_meta(d.name, estado)}"
        f"\n\nCiclico-deshace: {rama}")
    corto = git(root, "rev-parse", "--short", "HEAD").strip()
    git(root, "switch", "-q", rama)  # como antes de integrarla: la meta y su carpeta siguen a la vista
    print(f"Deshecho: {nombre_meta(d.name, estado)} ya no está en {origen} ({corto}); quedas en {rama}. "
          "Para volver a integrarla: ciclo.py fusionar")


CONFIG = Path(".claude") / "ciclico.json"
MARCA_CLAUDE = "<!-- ciclico -->"
# Lo que un proyecto tiene que poder hacer y lo que tiene que quedar negado (lo prueba `proyecto` contra sus permisos).
PERMITIDAS = (".env.example", "ciclos/001-x/contrato.md", ".claude/worktrees/agent-x/src/a.py",
              "pruebas/aceptacion/test_a.py", "docs/BACKLOG.md")
NEGADAS = (".env", ".env.local")


def config_proyecto(root: Path) -> dict:
    f = root / CONFIG
    try:
        return leer_json(f) if f.exists() else {}
    except (OSError, ValueError):
        return {"ilegible": True}


def version_tupla(v) -> tuple:
    try:
        return tuple(int(x) for x in str(v).split("."))
    except ValueError:
        return (0,)


def _regla_ruta(regla: str):
    """`Read(.env.*)` -> `.env.*`; None si la regla no es de archivos del proyecto (otra herramienta, ruta absoluta)."""
    m = re.fullmatch(r"(Read|Edit|Write|MultiEdit|NotebookEdit)\((.+)\)", regla.strip())
    if not m:
        return None
    r = m.group(2).strip()
    if r.startswith(("//", "~")):
        return None
    return r[2:] if r.startswith("./") else r.lstrip("/")


def revisar_permisos(root: Path) -> dict:
    reglas = []
    for nombre in ("settings.json", "settings.local.json"):
        f = root / ".claude" / nombre
        try:
            deny = ((leer_json(f).get("permissions") or {}).get("deny") or []) if f.exists() else []
        except (OSError, ValueError):
            deny = []
        reglas += [(nombre, r) for r in deny if isinstance(r, str)]
    choques = [f"{r} ({n}) niega {p}" for n, r in reglas if (x := _regla_ruta(r)) for p in PERMITIDAS
               if coincide(p, [x]) or coincide(p, [x.replace("**/", "")])]
    lectura = [x for _, r in reglas if r.startswith("Read(") and (x := _regla_ruta(r))]
    sin_negar = [p for p in NEGADAS if not any(coincide(p, [x]) for x in lectura)]
    return {"choques": choques, "sin_negar": sin_negar}


def candidatos(root: Path, patrones) -> list:
    vistos = []
    for carpeta in (root, root / "docs", root / "SPECS", root / "specs"):
        for pat in patrones:
            vistos += [p.relative_to(root).as_posix() for p in sorted(carpeta.glob(pat)) if p.is_file()]
    return sorted(set(vistos))


def piezas_proyecto(root: Path) -> list:
    """Qué tiene el proyecto de lo que monta `iniciar-proyecto`: ok, falta, choca o desactualizada."""
    cfg = config_proyecto(root)
    p = []
    if not cfg:
        p.append({"id": "config", "ruta": CONFIG.as_posix(), "estado": "falta"})
    elif cfg.get("ilegible") or version_tupla(cfg.get("version")) < version_tupla(VERSION):
        p.append({"id": "config", "ruta": CONFIG.as_posix(), "estado": "desactualizada" if not cfg.get("ilegible")
                  else "choca", "detalle": f"plantillas {cfg.get('version')}, método {VERSION}"})
    else:
        p.append({"id": "config", "ruta": CONFIG.as_posix(), "estado": "ok"})
    for clave, pats in (("hoja_de_ruta", ("*NORTH_STAR*.md", "*ROADMAP*.md", "*HOJA*RUTA*.md", "*hoja-de-ruta*.md")),
                        ("invariantes", ("*INVARIANT*.md", "*invariant*.md"))):
        ruta = cfg.get(clave)
        if ruta and (root / ruta).is_file():
            p.append({"id": clave, "ruta": ruta, "estado": "ok"})
        else:
            p.append({"id": clave, "ruta": ruta, "estado": "falta", "candidatos": candidatos(root, pats)})
    claude = root / "CLAUDE.md"
    p.append({"id": "claude_md", "ruta": "CLAUDE.md", "estado": "ok" if claude.is_file() and MARCA_CLAUDE in
              claude.read_text(encoding="utf-8") else "falta"})
    bl = cfg.get("backlog") or "docs/BACKLOG.md"
    p.append({"id": "backlog", "ruta": bl, "estado": "ok" if (root / bl).is_file() else "falta"})
    perm = revisar_permisos(root)
    p.append({"id": "permisos", "ruta": ".claude/settings.json", "estado": "choca" if perm["choques"] else
              ("falta" if perm["sin_negar"] else "ok"), "detalle": "; ".join(perm["choques"] + [
                  f"{x} no está negado para Read" for x in perm["sin_negar"]]) or None})
    return p


def cmd_proyecto(a) -> None:
    root = raiz_principal()
    d, _ = abierta(root)
    print(json.dumps({"metodo": VERSION, "plantillas": config_proyecto(root).get("version"),
                      "meta_abierta": d.name if d is not None else None, "piezas": piezas_proyecto(root)},
                     ensure_ascii=False, indent=2))


def cmd_preparar(a) -> None:
    """Escribe `.claude/ciclico.json` y crea el BACKLOG si falta. Lo demás (CLAUDE.md, invariantes, permisos) lo
    escribe quien corre `iniciar-proyecto`, con el «autorizado» del autor."""
    root = raiz_principal()
    d, _ = abierta(root)
    if d is not None:
        raise Parado(f"hay una meta abierta (ciclos/{d.name}/): prepara el proyecto cuando cierre")
    cfg = {k: v for k, v in config_proyecto(root).items() if k != "ilegible"}
    for clave in ("hoja_de_ruta", "invariantes"):
        valor = getattr(a, clave)
        if valor:
            if not (root / valor).is_file():
                raise Parado(f"{clave}: no existe {valor} en el repo")
            cfg[clave] = rel(valor)
    cfg["backlog"] = cfg.get("backlog") or "docs/BACKLOG.md"
    cfg["version"] = VERSION
    (root / ".claude").mkdir(exist_ok=True)
    (root / CONFIG).write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    bl = root / cfg["backlog"]
    if not bl.exists():
        bl.parent.mkdir(parents=True, exist_ok=True)
        bl.write_text("# BACKLOG\n\nLo que queda pendiente, con número y título. Lo llenan las metas al cerrar.\n\n"
                      "## Índice de lo abierto\n\n*Alta: 0 · Media: 0 · Baja: 0.*\n", encoding="utf-8")
    print(json.dumps(cfg, ensure_ascii=False))


def cambia_reglas(vieja, nueva) -> bool:
    """Semver del plugin: el mayor rompe ciclos abiertos y el menor cambia reglas o papeles (con 0.x, el menor
    cuenta como mayor)."""
    v, n = version_tupla(vieja) + (0, 0), version_tupla(nueva) + (0, 0)
    return v[:2] != n[:2]


def marketplace() -> Path:
    return Path(os.environ.get("CICLICO_MARKETPLACE") or
                Path.home() / ".claude" / "plugins" / "marketplaces" / "metodo-ciclico") / "plugins" / "ciclico"


def cambios(texto: str, desde: str, hasta: str) -> list:
    """Las entradas de CAMBIOS.md con versión > desde y <= hasta, de la más nueva a la más vieja."""
    out = []
    for m in re.finditer(r"^## (\d+\.\d+\.\d+)[^\n]*\n(.*?)(?=^## \d|\Z)", texto, re.M | re.S):
        if version_tupla(desde) < version_tupla(m.group(1)) <= version_tupla(hasta):
            out.append({"version": m.group(1), "texto": m.group(2).strip()})
    return out


def cmd_actualizar(a) -> None:
    """¿Hay versión nueva, qué trae y si es buen momento para pasar el proyecto a ella (no la instala)."""
    root = raiz_principal()
    mk = marketplace()
    try:
        disponible = leer_json(mk / ".claude-plugin" / "plugin.json").get("version")
    except (OSError, ValueError):
        disponible = None
    texto = (mk / "CAMBIOS.md").read_text(encoding="utf-8") if (mk / "CAMBIOS.md").exists() else ""
    d, estado = abierta(root)
    nueva = bool(disponible) and version_tupla(disponible) > version_tupla(VERSION)
    if not nueva:
        seguro, motivo = True, "no hay una versión más nueva que la que corre"
    elif d is None:
        seguro, motivo = True, "no hay ninguna meta abierta"
    elif cambia_reglas(estado.get("metodo") or VERSION, disponible):
        seguro, motivo = False, (f"la meta abierta ({nombre_meta(d.name, estado)}) empezó con {estado.get('metodo')} y "
                                 f"{disponible} cambia reglas o papeles: termínala con la versión que tiene")
    else:
        seguro, motivo = False, (f"hay una meta abierta ({nombre_meta(d.name, estado)}): actualiza al cerrarla, para que "
                                 "toda la meta se mida con una sola versión")
    print(json.dumps({"instalada": VERSION, "disponible": disponible, "nueva": nueva, "seguro": seguro,
                      "motivo": motivo, "meta_abierta": d.name if d is not None else None,
                      "cambios": cambios(texto, VERSION, disponible) if nueva else []}, ensure_ascii=False, indent=2))


def cmd_metas(a) -> None:
    """Todas las metas del repo con su resultado y si se integraron: lo que lee `retomar`."""
    root = raiz_principal()
    lista = []
    for d, e in metas(root):
        item = {"meta": d.name, "nombre": nombre_meta(d.name, e), "fase": e.get("fase"), "ciclo": e.get("ciclo"),
                "resultado": e.get("resultado"), "pedido": e.get("pedido"), "cerrado": e.get("cerrado"),
                "cerrado_con": e.get("cerrado_con"), "metodo": e.get("metodo"),
                "abiertos": [f"{h['firma']} ({h['gravedad']})" for h in e.get("hallazgos_vigentes") or []]}
        if e.get("fase") == "cerrado" and e.get("rama"):
            item["integrada"] = integrada(root, e)
            item["deshecha"] = bool(deshecha(root, e))
        lista.append(item)
    cfg = config_proyecto(root)
    print(json.dumps({"metas": lista, "hoja_de_ruta": cfg.get("hoja_de_ruta"), "invariantes": cfg.get("invariantes"),
                      "backlog": cfg.get("backlog") or ("docs/BACKLOG.md" if (root / "docs/BACKLOG.md").exists()
                                                        else None), "rama": git(root, "branch", "--show-current",
                                                                                check=False)},
                     ensure_ascii=False, indent=2))


def cmd_estado(a) -> None:
    root = raiz_principal()
    d, estado = abierta(root)
    if d is None:
        ultimos = list(metas(root))
        print(json.dumps({"abierto": None, "cerrados": [nombre_meta(x.name, e) for x, e in ultimos]},
                         ensure_ascii=False))
        return
    corto = {"nombre": nombre_meta(d.name, estado), "sin_titulo": not estado.get("titulo"),
             "invariantes": config_proyecto(root).get("invariantes")}
    corto.update({k: estado.get(k) for k in ("meta", "fase", "resultado", "rama", "rama_origen", "ciclo",
                                        "puntaje_vigente", "hallazgos_vigentes", "ultimo_integrado")})
    corto["integrar"] = comando_fusion(estado)
    g = d / "guardia.json"
    if g.exists():
        gd = leer_json(g)
        corto["intensidad"] = gd.get("intensidad")
        corto["ejecutores_criticos"] = INTENSIDADES.get(gd.get("intensidad"))
    corto["siguiente"] = decidir(estado, leer_json(g)) if estado["fase"] == "ciclos" and g.exists() else None
    print(json.dumps(corto, ensure_ascii=False))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="ciclo.py", description="Operaciones deterministas de metodo-ciclico.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("nuevo")
    s.add_argument("nombre")
    s.add_argument("--titulo", required=True, help="qué entrega la meta, en pocas palabras")
    s.add_argument("meta", nargs="+")
    s = sub.add_parser("titular")
    s.add_argument("titulo", nargs="+")
    sub.add_parser("congelar")
    s = sub.add_parser("enlazar")
    s.add_argument("copia")
    s = sub.add_parser("medir")
    s.add_argument("copia")
    s.add_argument("id")
    s = sub.add_parser("ranking")
    s.add_argument("n", type=int)
    s = sub.add_parser("revisar")
    s.add_argument("n", type=int)
    s = sub.add_parser("integrar")
    s.add_argument("copia")
    s.add_argument("id")
    s.add_argument("titulo")
    s = sub.add_parser("descartar")
    s.add_argument("copia")
    s.add_argument("id")
    s = sub.add_parser("registrar")
    s.add_argument("n", type=int)
    sub.add_parser("siguiente")
    s = sub.add_parser("cerrar")
    s.add_argument("resultado")
    s.add_argument("motivo", nargs="?", default="")
    sub.add_parser("terminar")
    sub.add_parser("estado")
    s = sub.add_parser("ver")
    s.add_argument("meta", nargs="?")
    s.add_argument("--no-abrir", action="store_true")
    s = sub.add_parser("fusionar")
    s.add_argument("meta", nargs="?")
    s.add_argument("--con-bloqueantes", metavar="MOTIVO")
    sub.add_parser("proyecto")
    s = sub.add_parser("preparar")
    s.add_argument("--hoja-de-ruta", dest="hoja_de_ruta")
    s.add_argument("--invariantes")
    sub.add_parser("actualizar")
    sub.add_parser("metas")
    s = sub.add_parser("opciones")
    s.add_argument("meta", nargs="?")
    s = sub.add_parser("deshacer")
    s.add_argument("meta", nargs="?")
    s.add_argument("--aun-asi", action="store_true")
    if argv is None:
        argv = sys.argv[1:]
    if argv[:1] == ["nuevo"] and "--titulo" not in argv:
        print("Parado: falta --titulo: qué entrega la meta, en pocas palabras (p. ej. --titulo \"El Excel con los "
              "mismos totales que el PDF\")")
        return 3
    a = ap.parse_args(argv)
    try:
        globals()["cmd_" + a.cmd](a)
    except Parado as e:
        print(f"Parado: {e}")
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
