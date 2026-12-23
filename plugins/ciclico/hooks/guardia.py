#!/usr/bin/env python3
"""El guardián de metodo-ciclico: hook PreToolUse del plugin. Solo biblioteca estándar.

Actúa solo en un repo con un ciclo abierto (`ciclos/<meta>/estado.json` con fase distinta de «cerrado»); en
cualquier otro caso no dice nada y la herramienta sigue. Sabe quién llama por `agent_type` («ciclico:ejecutor»…;
sin él, es la sesión principal: el conductor) y dónde está por `cwd` (la copia de .claude/worktrees/ del subagente).

Lo que niega, con el motivo en la respuesta:
- Escribir (Edit, MultiEdit, Write, NotebookEdit) fuera de lo que su papel escribe (tabla ESCRIBE). El ejecutor
  escribe solo dentro de su propia copia y nunca lo congelado, lo prohibido, lo fuera de alcance ni el estado del
  ciclo. `estado.json` no lo escribe nadie con herramientas: solo `ciclo.py`. Un agente ajeno al método no escribe.
- Leer (Read, Grep, Glob) lo prohibido y las pruebas ocultas (salvo `autor-pruebas` mientras las escribe).
- En Bash: git que no sea de lectura (los commits, merges y resets los hace `ciclo.py`), subcomandos de `ciclo.py`
  que no son del papel, nombrar lo prohibido, las ocultas o el estado, y escribir sobre lo congelado.
- Lanzar `ciclico:ejecutor` sin `isolation: "worktree"`.

Falla cerrado: con un ciclo abierto, cualquier error niega. Lo que no ve (y está en el BACKLOG del repo): lo que un
programa escribe por dentro (`python guion.py`), rutas armadas en variables de shell y PowerShell en detalle.
"""
from __future__ import annotations

import json
import os
import pwd
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills" / "metodo-ciclico" / "scripts"))
import ciclo  # noqa: E402

ESCRITURA = ("Edit", "MultiEdit", "Write", "NotebookEdit")
LECTURA = ("Read", "Grep", "Glob", "NotebookRead")
COMANDOS = ("Bash", "PowerShell")
LANZAR = ("Agent", "Task")
PAPELES = ("conductor", "analista", "autor-pruebas", "explorador", "estratega", "ejecutor", "verificador",
           "critico-correccion", "critico-diseno", "critico-integridad", "juez", "investigador", "relator")
GIT_LECTURA = {"archive", "check-ignore", "status", "log", "diff", "show", "rev-parse", "ls-files", "ls-tree", "blame", "grep", "describe",
               "shortlog", "cat-file", "merge-base", "rev-list", "name-rev", "for-each-ref", "help", "version"}
CICLO_POR_PAPEL = {"conductor": None, "verificador": {"medir", "estado", "ranking"}, "ejecutor": {"enlazar", "estado"}}
ESCRIBE_PROGRAMAS = re.compile(r"(^|[\s;&|(])(rm|mv|cp|touch|mkdir|rmdir|tee|truncate|ln|chmod|chown|install|dd|"
                               r"remove-item|move-item|copy-item|new-item|set-content|add-content|out-file)\b", re.I)
REDIRECCION = re.compile(r"(?<![0-9&])>>?(?!\s*&)(?!\s*/dev/null)")
SED_I = re.compile(r"\b(sed|perl)\b[^|;&]*\s-i")
INVOCA_CICLO = re.compile(r"(?:^|[\s;&|(])(?:python3?|py)(?:\s+-\S+)*\s+[\"']?[^\s\"']*ciclo\.py[\"']?\s+([a-z]+)")
TEMPORALES = tuple(sorted({p.rstrip("/") for p in (tempfile.gettempdir(), os.environ.get("TMPDIR", ""), "/tmp") if p}))


def es_temporal(a: Path) -> bool:
    return any(str(a) == t or str(a).startswith(t + "/") for t in TEMPORALES)


def niega(motivo: str) -> None:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                             "permissionDecisionReason": f"metodo-ciclico: {motivo}"}},
                     ensure_ascii=False))


def papel_de(payload: dict) -> str:
    t = payload.get("agent_type")
    if not t:
        return "conductor"
    nombre = str(t)
    if nombre.startswith("ciclico:") and nombre.split(":", 1)[1] in PAPELES:
        return nombre.split(":", 1)[1]
    return "ajeno"


def casa() -> Path | None:
    """La carpeta personal: $HOME, si no la cuenta del sistema; None si no hay forma de saberla (B20: un gancho sin
    $HOME no debe tumbar la decisión, que el guardián convierte en negar todo)."""
    if os.environ.get("HOME"):
        return Path(os.environ["HOME"])
    try:
        return Path(pwd.getpwuid(os.getuid()).pw_dir)
    except (KeyError, OSError):
        return None


def expandir(p: str) -> Path:
    """`~` y `~/x` con casa(); sin casa conocida se dejan tal cual (y no existen como ruta)."""
    c = casa()
    if c is not None and (p == "~" or p.startswith("~/")):
        return c / p[2:]
    return Path(p)


def ruta_absoluta(p: str, cwd: Path) -> Path:
    q = expandir(p.replace("\\", "/"))
    return (q if q.is_absolute() else cwd / q).resolve()


def relativa(a: Path, raiz: Path):
    try:
        return a.relative_to(raiz).as_posix()
    except ValueError:
        return None


def copia_de(cwd: Path, root: Path):
    """La copia de .claude/worktrees/ que contiene `cwd`, o None."""
    base = (root / ".claude" / "worktrees").resolve()
    r = relativa(cwd, base)
    if not r or r == ".":
        return None
    return base / r.split("/")[0]


PLUGIN = Path(__file__).resolve().parents[1]
# Dentro de la carpeta personal solo se leen las de herramientas instaladas (intérpretes, cachés de paquetes).
SISTEMA = ("/usr", "/etc", "/opt", "/tmp", "/var", "/bin", "/sbin", "/lib", "/lib64", "/proc", "/sys", "/dev", "/run",
           "/nix", "/snap")
HERRAMIENTAS = (".local", ".cache", ".cargo", ".rustup", ".npm", ".nvm", ".pyenv", ".bun", ".deno", ".volta",
                ".sdkman", ".gradle", ".m2", "go", ".conda", "miniconda3", "anaconda3", ".gitconfig", ".config/git")


def dentro(a: Path, base) -> bool:
    b = str(expandir(str(base)).resolve()) if base else ""
    return bool(b) and (str(a) == b or str(a).startswith(b.rstrip("/") + "/"))


def ajena(a: Path, root: Path, guardia: dict) -> bool:
    """¿`a` está fuera de lo que un papel puede leer? El repo, el plugin, lo del sistema y lo temporal se leen; en la
    carpeta personal, solo las herramientas y lo que el contrato declare en «leer_fuera»."""
    if dentro(a, root) or dentro(a, PLUGIN) or dentro(a, os.environ.get("CLAUDE_PLUGIN_ROOT")):
        return False
    c = casa()
    if c is None:  # sin carpeta personal conocida: solo el sistema y lo temporal quedan fuera de la regla
        return not any(dentro(a, s) for s in SISTEMA + (tempfile.gettempdir(),))
    c = c.resolve()
    if not dentro(a, c):
        return False  # /usr, /etc, /opt, /tmp…: el sistema y lo temporal
    if any(dentro(a, c / h) for h in HERRAMIENTAS):
        return False
    return not any(dentro(a, x) for x in guardia.get("leer_fuera") or [])


def motivo_ajena(a: Path) -> str:
    return (f"{a} está fuera del proyecto: en un ciclo se lee solo el repo, la skill, lo temporal y las herramientas "
            "instaladas (si hace falta otra carpeta, el analista la declara en guardia.json «leer_fuera»)")


def reglas(guardia: dict, meta: str) -> dict:
    return ciclo.vedados(guardia, meta)


def escribe(papel: str, meta: str, fase: str, guardia: dict) -> list:
    """Lo que cada papel puede escribir, relativo a la raíz principal (el ejecutor va aparte)."""
    b = f"ciclos/{meta}/"
    if fase == "entrega":
        return {"relator": [b + "entrega.md"], "conductor": ["docs/BACKLOG.md"]}.get(papel, [])
    tabla = {
        # el conductor no escribe hipótesis, críticas, veredictos ni marcadores: los escribe cada papel o ciclo.py
        "conductor": [b + "contrato.md", b + "guardia.json", b + "notas/", "docs/BACKLOG.md"],
        "explorador": [b + "mapa/"],
        "estratega": [b + "hipotesis/"],
        "verificador": [b + "candidatos/"],
        "critico-correccion": [b + "criticas/"],
        "critico-diseno": [b + "criticas/"],
        "critico-integridad": [b + "criticas/"],
        "juez": [b + "veredictos/"],
        "investigador": [b + "bloqueos/"],
    }
    if fase == "contrato":
        tabla["analista"] = [b + "contrato.md", b + "guardia.json", b + "mapa/"]
        tabla["autor-pruebas"] = list(guardia.get("congelados") or []) + [f".ocultas/{meta}/"]
    return tabla.get(papel, [])


def decidir_escritura(papel, destino: Path, cwd: Path, root: Path, meta, fase, guardia) -> str | None:
    r = reglas(guardia, meta)
    if papel == "ejecutor":
        if fase != "ciclos":
            return "el ejecutor solo trabaja en la fase de ciclos"
        copia = copia_de(cwd, root)
        if copia is None:
            return "el ejecutor escribe solo en su propia copia (lánzalo con isolation: \"worktree\")"
        rr = relativa(destino, copia.resolve())
        if rr is None:
            if es_temporal(destino) and relativa(destino, root) is None:
                return None
            return f"el ejecutor escribe solo dentro de su copia {copia.name} (o en la carpeta temporal)"
        for clase in ("congelados", "prohibidos", "fuera_de_alcance", "estado_del_ciclo"):
            if ciclo.coincide(rr, r[clase]):
                return f"{rr} está en {clase.replace('_', ' ')} del contrato"
        return None
    rel = relativa(destino, root)
    if rel is None:
        if papel == "conductor" or es_temporal(destino):
            return None  # lo temporal del sistema no es del repo: borradores, implementaciones de referencia
        return "fuera del repo solo se escribe en la carpeta temporal del sistema"
    if ciclo.coincide(rel, [f"ciclos/{meta}/estado.json"]):
        return "estado.json solo lo escribe ciclo.py"
    if ciclo.coincide(rel, r["prohibidos"]):
        return f"{rel} es prohibido en el contrato"
    if fase != "contrato" and ciclo.coincide(rel, r["congelados"]):
        return f"{rel} está congelado desde el commit base"
    if papel == "ajeno":
        return "durante un ciclo solo escriben los papeles del método (ciclico:*)"
    if ciclo.coincide(rel, [".ocultas/"]) and not (papel == "autor-pruebas" and fase == "contrato"):
        return "las pruebas ocultas solo las escribe autor-pruebas en el contrato"
    if not ciclo.coincide(rel, escribe(papel, meta, fase, guardia)):
        return f"{papel} no escribe {rel} en la fase {fase}"
    return None


def decidir_lectura(papel, rutas, cwd, root, meta, fase, guardia) -> str | None:
    r = reglas(guardia, meta)
    for p in rutas:
        a = ruta_absoluta(p, cwd)
        if ajena(a, root, guardia):
            return motivo_ajena(a)
        for raiz in filter(None, (root, copia_de(cwd, root))):
            rel = relativa(a, raiz.resolve())
            if rel is None:
                continue
            if ciclo.coincide(rel, r["prohibidos"]):
                return f"{rel} es prohibido en el contrato: no se lee"
            if ciclo.coincide(rel, [".ocultas/"]) and not (papel == "autor-pruebas" and fase == "contrato"):
                return "las pruebas ocultas no se leen hasta la entrega"
    return None


def trozos(comando: str) -> list[str]:
    return [t for t in re.split(r"\s*(?:&&|\|\||;|\||\n)\s*", comando) if t.strip()]


def decidir_comando(papel, comando: str, cwd, root, meta, fase, guardia) -> str | None:
    r = reglas(guardia, meta)
    bajo = comando.replace("\\", "/")
    c = casa()
    expandido = re.sub(r"\$\{?HOME\}?", str(c), bajo) if c is not None else bajo
    for token in re.split(r"[\s'\"=<>|;&()`:,]+", expandido):
        if token.startswith(("/", "~")) or token == ".." or token.startswith("../") or "/../" in token:
            fijo = re.split(r"[*?\[{$]", token, maxsplit=1)[0]
            if fijo and ajena(ruta_absoluta(fijo, cwd), root, guardia):
                return motivo_ajena(ruta_absoluta(fijo, cwd))
    for token in re.split(r"[\s'\"=<>|;&()`]+", bajo):
        if not token:
            continue
        a = ruta_absoluta(token, cwd) if token.startswith(("/", "~")) else None
        relativas = [token]
        if a is not None:
            relativas += [x for x in (relativa(a, root), relativa(a, copia_de(cwd, root) or root)) if x]
        if any(ciclo.coincide(x, r["prohibidos"]) for x in relativas):
            return f"el comando nombra {token}, prohibido en el contrato"
    if ".ocultas" in bajo and not (papel == "autor-pruebas" and fase == "contrato"):
        return "el comando nombra las pruebas ocultas"
    usa_temporal = "mktemp" in bajo or "$TMPDIR" in bajo or any(t in bajo for t in TEMPORALES)
    en_ciclos = False
    for t in trozos(bajo):
        m = re.match(r"^\s*(?:\w+=\S+\s+)*git\s+(?:-C\s+\S+\s+|--no-optional-locks\s+|-c\s+\S+\s+)*(\S+)(.*)$", t)
        if m:
            verbo, resto = m.group(1), m.group(2)
            if verbo == "branch" and not re.search(r"\s-(d|D|m|M|c|C|f)\b|--delete|--move|--copy|--force", resto):
                pass
            elif verbo in ("worktree", "stash") and re.match(r"\s*list\b", resto):
                pass
            elif verbo == "apply" and papel == "ejecutor" and copia_de(cwd, root) is not None \
                    and not re.search(r"--index|--cached", resto):
                pass  # partir de un intento descartado: solo toca su copia, y medir ve si tocó lo vedado
            elif verbo not in GIT_LECTURA:
                return f"git {verbo}: en un ciclo git es de solo lectura; commits e integración los hace ciclo.py"
        m = INVOCA_CICLO.search(t)
        if m:
            permitidos = CICLO_POR_PAPEL.get(papel, {"estado"})
            if permitidos is not None and m.group(1) not in permitidos:
                return f"ciclo.py {m.group(1)} no es del papel {papel}"
            continue
        if re.match(r"^\s*(cd|pushd)\s", t):
            en_ciclos = "ciclos/" in t
            continue
        # cada tramo se juzga por sí mismo: «escribe» y «la ruta» tienen que estar en el mismo tramo
        if not (ESCRIBE_PROGRAMAS.search(t) or REDIRECCION.search(t) or SED_I.search(t)):
            continue
        if re.search(r"estado\.json|guardia\.json", t):
            return "estado.json y guardia.json los cambia solo ciclo.py (leerlos sí se puede)"
        if fase != "contrato":
            for p in r["congelados"]:
                if p.rstrip("/") in t:
                    return f"el comando escribiría sobre {p}, congelado"
        if "ciclos/" in t or en_ciclos:
            return ("en ciclos/ se escribe con la herramienta de cada papel o con ciclo.py, no desde la shell: un informe, "
                    "una crítica o la entrega van con Write, y para leer un JSON usa Read")
        if papel in ("analista", "verificador", "investigador", "ajeno") and not usa_temporal:
            return f"{papel} no escribe archivos desde la shell (salvo en una carpeta temporal: mktemp)"
    if papel == "ejecutor":
        copia = copia_de(cwd, root)
        if copia is None:
            return "el ejecutor trabaja solo dentro de su copia"
        raiz = str(root)
        for m in re.finditer(re.escape(raiz) + r"(/[^\s'\"]*)?", bajo):
            ruta = m.group(0)
            r_rel = relativa(Path(ruta), root) or ""
            if ruta.startswith(str(copia)) or r_rel.startswith(f"ciclos/{meta}/"):
                continue  # su copia, o el material del ciclo (hipótesis, intentos), que escribir ya está negado
            return "el ejecutor no usa rutas del repo principal desde la shell (léelas con Read)"
    return None


def decidir_lanzamiento(papel, entrada: dict) -> str | None:
    if papel != "conductor":
        return "solo el conductor lanza agentes"
    tipo = str(entrada.get("subagent_type") or "")
    if tipo == "ciclico:ejecutor" and entrada.get("isolation") != "worktree":
        return "ciclico:ejecutor se lanza siempre con isolation: \"worktree\""
    return None


def decidir(payload: dict) -> str | None:
    """None = no hay nada que decir; un texto = se niega con ese motivo."""
    cwd = Path(payload.get("cwd") or os.getcwd()).resolve()
    proyecto = os.environ.get("CLAUDE_PROJECT_DIR")
    if not (cwd / "ciclos").is_dir() and not (proyecto and (Path(proyecto) / "ciclos").is_dir()):
        return None
    try:
        root = ciclo.raiz_principal(cwd)
    except ciclo.Parado:
        return None
    try:
        d, estado = ciclo.abierta(root)
    except ciclo.Parado as e:
        return str(e)
    if d is None:
        return None
    meta, fase = d.name, estado.get("fase")
    g = d / "guardia.json"
    guardia = ciclo.leer_json(g) if g.exists() else {}
    papel = papel_de(payload)
    herramienta = payload.get("tool_name") or ""
    entrada = payload.get("tool_input") or {}
    if herramienta in ESCRITURA:
        destino = entrada.get("file_path") or entrada.get("notebook_path") or entrada.get("path")
        if not destino:
            return "escritura sin ruta"
        return decidir_escritura(papel, ruta_absoluta(destino, cwd), cwd, root, meta, fase, guardia)
    if herramienta in LECTURA:
        rutas = [entrada.get(k) for k in ("file_path", "path", "notebook_path") if entrada.get(k)]
        patron = " ".join(str(entrada.get(k) or "") for k in ("pattern", "glob"))
        if ".ocultas" in patron and not (papel == "autor-pruebas" and fase == "contrato"):
            return "las pruebas ocultas no se leen hasta la entrega"
        for pat in (str(entrada.get(k) or "") for k in ("pattern", "glob")):
            if pat.startswith(("/", "~")):
                fijo = re.split(r"[*?\[{]", pat, maxsplit=1)[0]
                if ajena(ruta_absoluta(fijo or "/", cwd), root, guardia):
                    return motivo_ajena(ruta_absoluta(fijo, cwd))
        return decidir_lectura(papel, rutas, cwd, root, meta, fase, guardia)
    if herramienta in COMANDOS:
        return decidir_comando(papel, str(entrada.get("command") or ""), cwd, root, meta, fase, guardia)
    if herramienta in LANZAR:
        return decidir_lanzamiento(papel, entrada)
    return None


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        niega("el guardián recibió una entrada ilegible")
        return 0
    try:
        motivo = decidir(payload)
    except Exception as e:  # falla cerrado: solo llega aquí con ciclos/ presente
        motivo = f"el guardián falló ({type(e).__name__}: {e}); se niega por seguridad"
    if motivo:
        niega(motivo)
    return 0


if __name__ == "__main__":
    sys.exit(main())
