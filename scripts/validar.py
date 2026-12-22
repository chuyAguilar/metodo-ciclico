#!/usr/bin/env python3
"""Valida el plugin ciclico de este repo. Solo biblioteca estándar.

Correr desde la raíz:  python3 scripts/validar.py          (todo)
                       python3 scripts/validar.py --rapido (sin `claude plugin validate`)

Comprueba: manifiestos, versiones iguales, frontmatter de los agentes y de la skill, que cada papel que se nombra
exista y que el guardián conozca los mismos papeles, que existan los formatos citados, que ninguna línea pase de
2 000 caracteres, las pruebas unitarias y `claude plugin validate .`. Sale con 0 solo si todo pasa.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PLUGIN = RAIZ / "plugins" / "ciclico"
SKILL = PLUGIN / "skills" / "metodo-ciclico"
fallos: list[str] = []
pasos: list[str] = []


def falla(msg: str) -> None:
    fallos.append(msg)


def frontmatter(p: Path) -> dict:
    t = p.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", t, re.S)
    if not m:
        falla(f"{p.relative_to(RAIZ)}: sin frontmatter")
        return {}
    datos = {}
    for linea in m.group(1).splitlines():
        if ":" in linea and not linea.startswith(" "):
            k, v = linea.split(":", 1)
            datos[k.strip()] = v.strip().strip('"')
    return datos


def main() -> int:
    rapido = "--rapido" in sys.argv
    # 1. manifiestos y versiones
    mk = json.loads((RAIZ / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    pj = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    if [p["name"] for p in mk["plugins"]] != [pj["name"]]:
        falla("marketplace.json no lista el plugin de plugin.json")
    if any("version" in p for p in mk["plugins"]):
        falla("la entrada de marketplace.json no lleva version (vive solo en plugin.json)")
    sys.path.insert(0, str(SKILL / "scripts"))
    sys.path.insert(0, str(PLUGIN / "hooks"))
    import ciclo  # noqa: E402
    import guardia  # noqa: E402
    if ciclo.VERSION != pj["version"]:
        falla(f"ciclo.VERSION {ciclo.VERSION} ≠ plugin.json {pj['version']}")
    pasos.append(f"manifiestos y versión {pj['version']}")

    # 2. agentes
    agentes = {}
    for f in sorted((PLUGIN / "agents").glob("*.md")):
        fm = frontmatter(f)
        for k in ("name", "description", "tools", "model"):
            if not fm.get(k):
                falla(f"agents/{f.name}: falta {k}")
        if fm.get("name") != f.stem:
            falla(f"agents/{f.name}: name «{fm.get('name')}» ≠ nombre de archivo")
        agentes[f.stem] = fm
    if set(guardia.PAPELES) != set(agentes) | {"conductor"}:
        falla(f"guardia.PAPELES ≠ agentes: {sorted(set(guardia.PAPELES) ^ (set(agentes) | {'conductor'}))}")
    solo_lectura = {"estratega", "juez", "relator", "explorador", "critico-correccion", "critico-diseno",
                    "critico-integridad"}
    for a in solo_lectura & set(agentes):
        herramientas = {t.strip() for t in agentes[a]["tools"].split(",")}
        if herramientas & {"Bash", "Edit", "MultiEdit", "NotebookEdit"}:
            falla(f"agents/{a}.md: un papel de solo lectura no lleva {herramientas & {'Bash', 'Edit', 'MultiEdit'}}")
    pasos.append(f"{len(agentes)} agentes con frontmatter")

    # 3. skill y referencias
    sk = frontmatter(SKILL / "SKILL.md")
    if sk.get("name") != "metodo-ciclico":
        falla("la skill no se llama metodo-ciclico")
    skills = sorted(p.parent.name for p in (PLUGIN / "skills").glob("*/SKILL.md"))
    for nombre in skills:
        fm = frontmatter(PLUGIN / "skills" / nombre / "SKILL.md")
        if fm.get("name") != nombre or not fm.get("description"):
            falla(f"skills/{nombre}/SKILL.md: el name no coincide con su carpeta o falta la description")
        cuerpo = (PLUGIN / "skills" / nombre / "SKILL.md").read_text(encoding="utf-8")
        if nombre != "metodo-ciclico" and "../metodo-ciclico/scripts/ciclo.py" not in cuerpo:
            falla(f"skills/{nombre}/SKILL.md no dice dónde está ciclo.py")
        for sub in re.findall(r"`CICLO ([a-z]+)", cuerpo):
            if f'add_parser("{sub}")' not in (SKILL / "scripts" / "ciclo.py").read_text(encoding="utf-8"):
                falla(f"skills/{nombre}/SKILL.md usa CICLO {sub}, que ciclo.py no tiene")
    for plantilla in ("claude-md.md", "invariantes.md"):
        if not (PLUGIN / "skills" / "iniciar-proyecto" / "plantillas" / plantilla).exists():
            falla(f"falta la plantilla iniciar-proyecto/plantillas/{plantilla}")
    cambios = (PLUGIN / "CAMBIOS.md").read_text(encoding="utf-8") if (PLUGIN / "CAMBIOS.md").exists() else ""
    if not re.search(rf"^## {re.escape(ciclo.VERSION)} · ", cambios, re.M):
        falla(f"CAMBIOS.md no tiene la entrada de la versión {ciclo.VERSION}")
    textos = {p: p.read_text(encoding="utf-8") for p in PLUGIN.rglob("*") if p.suffix in (".md", ".json", ".py")}
    for p, t in textos.items():
        for papel in re.findall(r"ciclico:([a-z-]+)", t):
            if papel not in agentes and papel not in skills:
                falla(f"{p.relative_to(RAIZ)}: nombra ciclico:{papel}, que no existe")
        for fmt in re.findall(r"formatos/([a-z-]+\.(?:md|json))", t):
            if not (SKILL / "formatos" / fmt).exists():
                falla(f"{p.relative_to(RAIZ)}: cita formatos/{fmt}, que no existe")
    tabla = re.findall(r"^\| `([a-z-]+)`", textos[SKILL / "SKILL.md"], re.M)
    for papel in agentes:
        if papel not in textos[SKILL / "SKILL.md"]:
            falla(f"SKILL.md no menciona al papel {papel}")
    if not tabla:
        falla("SKILL.md sin la tabla de papeles")
    hj = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    cmd = hj["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
    if "hooks/guardia.py" not in cmd:
        falla("hooks.json no llama a hooks/guardia.py")
    pasos.append(f"{len(skills)} skills, papeles, formatos, plantillas, CAMBIOS.md y hook referenciados")

    # 4. líneas largas
    largas = [f"{p.relative_to(RAIZ)}:{i}" for p in list(textos) + [RAIZ / "README.md", RAIZ / "CLAUDE.md"]
              if p.exists() for i, l in enumerate(p.read_text(encoding="utf-8").splitlines(), 1) if len(l) > 2000]
    if largas:
        falla("líneas de más de 2 000 caracteres: " + ", ".join(largas))
    pasos.append("ninguna línea pasa de 2 000 caracteres" if not largas else "líneas largas")

    # 5. pruebas unitarias
    r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(PLUGIN / "pruebas"), "-p", "test_*.py"],
                       capture_output=True, text=True, timeout=600, cwd=RAIZ)
    resumen = (r.stderr.strip().splitlines() or ["?"])
    ran = next((l for l in resumen if l.startswith("Ran ")), "?")
    if r.returncode:
        falla("pruebas unitarias: " + "\n".join(resumen[-15:]))
    pasos.append(f"pruebas unitarias: {ran} · {'OK' if not r.returncode else 'FALLAN'}")

    # 6. claude plugin validate
    if not rapido:
        if shutil.which("claude"):
            r = subprocess.run(["claude", "plugin", "validate", str(RAIZ)], capture_output=True, text=True, timeout=120)
            salida = (r.stdout + r.stderr).strip()
            if r.returncode:
                falla("claude plugin validate: " + salida[-800:])
            pasos.append("claude plugin validate: " + (salida.splitlines()[-1] if salida else "OK"))
        else:
            pasos.append("claude plugin validate: no se corrió (no hay `claude` en el PATH)")

    for p in pasos:
        print("·", p)
    if fallos:
        print("\nFALLA:")
        for f in fallos:
            print("  -", f)
        return 1
    print("\nVálido.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
