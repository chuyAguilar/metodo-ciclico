"""La entrega de un ciclo como página HTML local, para leerla en el navegador y no en la terminal.

Solo biblioteca estándar. Entiende el Markdown que escriben los papeles (títulos, párrafos, listas, tablas,
bloques de código, citas, **negritas**, *cursivas*, `código` y [enlaces](url)). Las rutas del repo escritas
como `código` se vuelven enlaces al archivo. Nada sale de la máquina: sin fuentes ni scripts de terceros.
"""
from __future__ import annotations

import html
import re
from pathlib import Path

MARCAS = {"[medido]": "medido", "[revisado]": "revisado", "[sin validar]": "sin-validar"}
RESULTADOS = {"suficiente": "Suficiente", "estancado": "Estancado", "agotado": "Agotado", "bloqueado": "Bloqueado"}
QUE_SIGNIFICA = {
    "suficiente": "Pasan todos los criterios y no quedan hallazgos bloqueantes ni mayores.",
    "estancado": "Dejó de mejorar: un hallazgo sobrevivió varios intentos o no hubo mejora integrada.",
    "agotado": "Se usaron los ciclos del presupuesto antes de llegar a suficiente.",
    "bloqueado": "Hay algo que no se puede resolver sin una decisión tuya.",
}


def _codigo(codigo: str, root: Path | None) -> str:
    ruta = (root / codigo.split("::")[0].rstrip("/")) if root and "/" in codigo and " " not in codigo else None
    if ruta is not None and ruta.exists():
        return (f'<a class="ruta" href="{html.escape(ruta.resolve().as_uri())}"><code>'
                f"{html.escape(codigo)}</code></a>")
    return f"<code>{html.escape(codigo)}</code>"


def _inline(texto: str, root: Path | None) -> str:
    guardados: list[str] = []

    def guardar(m):
        guardados.append(_codigo(m.group(1), root))
        return f"\x00{len(guardados) - 1}\x00"

    t = re.sub(r"`([^`]+)`", guardar, texto)
    t = html.escape(t, quote=False)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+|file://[^)\s]+)\)", r'<a href="\2">\1</a>', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", t)
    for marca, clase in MARCAS.items():
        t = t.replace(marca, f'<span class="marca {clase}">{marca[1:-1]}</span>')
    return re.sub(r"\x00(\d+)\x00", lambda m: guardados[int(m.group(1))], t)


def _celdas(linea: str) -> list[str]:
    return [c.strip() for c in linea.strip().strip("|").split("|")]


def markdown(texto: str, root: Path | None = None) -> str:
    """El subconjunto de Markdown de las entregas, a HTML. Lo que no reconoce sale como párrafo, escapado."""
    lineas = texto.splitlines()
    out: list[str] = []
    i = 0
    while i < len(lineas):
        ln = lineas[i]
        if not ln.strip():
            i += 1
            continue
        if ln.lstrip().startswith("```"):
            j = i + 1
            while j < len(lineas) and not lineas[j].lstrip().startswith("```"):
                j += 1
            out.append("<pre><code>" + html.escape("\n".join(lineas[i + 1:j])) + "</code></pre>")
            i = j + 1
            continue
        m = re.match(r"^(#{1,4})\s+(.*)$", ln)
        if m:
            n = max(2, len(m.group(1)))  # el único h1 es el de la página
            out.append(f"<h{n}>{_inline(m.group(2), root)}</h{n}>")
            i += 1
            continue
        if ln.lstrip().startswith("|") and i + 1 < len(lineas) and re.match(r"^\s*\|?\s*:?-{2,}", lineas[i + 1]):
            cab = _celdas(ln)
            filas = []
            j = i + 2
            while j < len(lineas) and lineas[j].lstrip().startswith("|"):
                filas.append(_celdas(lineas[j]))
                j += 1
            t = ['<div class="tabla" tabindex="0"><table><thead><tr>']
            t += [f'<th scope="col">{_inline(c, root)}</th>' for c in cab]
            t.append("</tr></thead><tbody>")
            for f in filas:
                t.append("<tr>" + "".join(f"<td>{_inline(c, root)}</td>" for c in f) + "</tr>")
            t.append("</tbody></table></div>")
            out.append("".join(t))
            i = j
            continue
        if ln.lstrip().startswith(">"):
            j = i
            cita = []
            while j < len(lineas) and lineas[j].lstrip().startswith(">"):
                cita.append(lineas[j].lstrip()[1:].strip())
                j += 1
            out.append(f"<blockquote><p>{_inline(' '.join(cita), root)}</p></blockquote>")
            i = j
            continue
        if re.match(r"^\s*([-*]|\d+\.)\s+", ln):
            j, html_lista = _lista(lineas, i, root)
            out.append(html_lista)
            i = j
            continue
        j = i
        parrafo = []
        while j < len(lineas) and lineas[j].strip() and not re.match(
                r"^\s*(#{1,4}\s|```|\||>|[-*]\s|\d+\.\s)", lineas[j]):
            parrafo.append(lineas[j].strip())
            j += 1
        if not parrafo:  # una línea que no encaja en nada: sale tal cual
            parrafo, j = [ln.strip()], i + 1
        out.append(f"<p>{_inline(' '.join(parrafo), root)}</p>")
        i = j
    return "\n".join(out)


def _lista(lineas: list[str], i: int, root) -> tuple[int, str]:
    sangria = len(lineas[i]) - len(lineas[i].lstrip())
    ordenada = bool(re.match(r"^\s*\d+\.\s", lineas[i]))
    etiqueta = "ol" if ordenada else "ul"
    items: list[str] = []
    while i < len(lineas):
        ln = lineas[i]
        if not ln.strip():
            if i + 1 < len(lineas) and re.match(r"^\s*([-*]|\d+\.)\s+", lineas[i + 1]) and \
                    len(lineas[i + 1]) - len(lineas[i + 1].lstrip()) >= sangria:
                i += 1
                continue
            break
        s = len(ln) - len(ln.lstrip())
        m = re.match(r"^\s*([-*]|\d+\.)\s+(.*)$", ln)
        if m and s == sangria:
            items.append(_inline(m.group(2), root))
            i += 1
        elif m and s > sangria and items:
            i, sub = _lista(lineas, i, root)
            items[-1] += sub
        elif s > sangria and items:  # continuación del punto anterior
            items[-1] += " " + _inline(ln.strip(), root)
            i += 1
        else:
            break
    return i, f"<{etiqueta}>" + "".join(f"<li>{x}</li>" for x in items) + f"</{etiqueta}>"


def marcador(estado: dict, base: dict | None) -> str:
    """Cada criterio, en la base y al final: lo primero que se mira para decidir."""
    final = estado.get("marcador_vigente") or {}
    if not final:
        return ""
    base = base or {}
    celdas = []
    for k, ok in final.items():
        antes = base.get(k)
        txt_antes = "—" if antes is None else ("pasaba" if antes else "fallaba")
        estado_txt = "pasa" if ok else "falla"
        celdas.append(f'<li class="{"pasa" if ok else "falla"}"><span class="id">{html.escape(k)}</span>'
                      f'<span class="ahora">{estado_txt}</span><span class="antes">antes: {txt_antes}</span></li>')
    n = sum(1 for v in final.values() if v)
    return (f'<section class="marcador" aria-labelledby="t-marcador"><h2 id="t-marcador">Criterios: '
            f'{n} de {len(final)} pasan</h2><ul>{"".join(celdas)}</ul></section>')


CSS = """
:root{--papel:#EDF0F3;--hoja:#FBFCFD;--tinta:#18202B;--tenue:#56616F;--regla:#CDD4DC;--acento:#2F5D8A;
--pasa:#1D6B4F;--pasa-f:#E2F1EA;--falla:#A33A26;--falla-f:#F8E5E1;--alerta:#8A5A00;--alerta-f:#F6EBD3;
--lila:#6E3A8A;--lila-f:#EFE4F4;color-scheme:light dark}
@media (prefers-color-scheme:dark){:root{--papel:#11161C;--hoja:#192029;--tinta:#E4E9EE;--tenue:#9AA6B3;
--regla:#2C3642;--acento:#8DB6E0;--pasa:#7CCFA9;--pasa-f:#173327;--falla:#F0A08F;--falla-f:#3A1F1A;
--alerta:#E8C178;--alerta-f:#33290F;--lila:#D3A8EA;--lila-f:#2D1F37}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--papel);color:var(--tinta);font:16px/1.6 system-ui,-apple-system,"Segoe UI",
Roboto,"Noto Sans",sans-serif}
main{max-width:56rem;margin:0 auto;padding:clamp(1rem,4vw,3rem) clamp(1rem,4vw,2.5rem) 4rem}
.cabeza{display:grid;gap:.75rem;border-bottom:2px solid var(--tinta);padding-bottom:1.25rem;margin-bottom:1.5rem}
.eyebrow{font:600 .8rem/1.2 ui-monospace,"JetBrains Mono","Cascadia Mono",Menlo,monospace;letter-spacing:.04em;
color:var(--tenue);margin:0;overflow-wrap:anywhere}
h1{font:700 clamp(1.6rem,4.5vw,2.4rem)/1.15 ui-serif,"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;
margin:0;overflow-wrap:anywhere}
.sello{justify-self:start;display:inline-flex;align-items:baseline;gap:.6rem;flex-wrap:wrap;padding:.45rem .9rem;
border:2px solid currentColor;border-radius:.4rem;font-weight:700}
.sello small{font-weight:400;color:var(--tinta)}
.r-suficiente{color:var(--pasa);background:var(--pasa-f)}.r-estancado,.r-agotado{color:var(--alerta);
background:var(--alerta-f)}.r-bloqueado{color:var(--lila);background:var(--lila-f)}
.motivo{margin:0;max-width:72ch}
.abiertos h2{font-size:1rem;margin:.5rem 0 .4rem}.abiertos ul{list-style:none;margin:0;padding:0;display:grid;gap:.5rem}
.abiertos li{padding:.6rem .8rem;background:var(--hoja);border:1px solid var(--regla);border-radius:.4rem}
.abiertos li p{margin:.35rem 0 0;font-size:.92rem;color:var(--tenue);max-width:80ch}
.grav{display:inline-block;font-weight:700;font-size:.78rem;text-transform:uppercase;letter-spacing:.04em;
padding:.05rem .45rem;border-radius:.25rem;border:1px solid currentColor}
.g-bloqueante{color:var(--falla)}.g-mayor{color:var(--alerta)}
.marcador h2{margin-top:0}
.marcador ul{list-style:none;margin:0;padding:0;display:grid;gap:.5rem;
grid-template-columns:repeat(auto-fill,minmax(7.5rem,1fr))}
.marcador li{display:grid;padding:.55rem .7rem;border-radius:.4rem;border:1px solid var(--regla);
background:var(--hoja);border-left-width:5px}
.marcador li.pasa{border-left-color:var(--pasa)}.marcador li.falla{border-left-color:var(--falla);
background:var(--falla-f)}
.marcador .id{font-weight:700;font-size:1.05rem;line-height:1.3}
.marcador .ahora{font-weight:600}.pasa .ahora{color:var(--pasa)}.falla .ahora{color:var(--falla)}
.marcador .antes{font-size:.8rem;color:var(--tenue)}
.accion{margin:1.75rem 0;padding:1rem 1.1rem;background:var(--hoja);border:1px solid var(--regla);
border-radius:.5rem}
.accion h2{margin:0 0 .5rem;font-size:1.05rem}
.comando{display:flex;gap:.5rem;align-items:stretch;flex-wrap:wrap}
.comando code{flex:1 1 18rem;display:block;padding:.6rem .75rem;overflow-x:auto;white-space:pre}
button{font:600 .95rem/1 system-ui,sans-serif;min-height:44px;padding:0 1rem;border-radius:.4rem;cursor:pointer;
border:1px solid var(--acento);background:var(--acento);color:var(--hoja)}
button:hover{filter:brightness(1.1)}button:active{transform:translateY(1px)}
:focus-visible{outline:3px solid var(--acento);outline-offset:2px}
.aviso{min-height:1.4em;margin:.4rem 0 0;color:var(--tenue);font-size:.9rem}
article h2{font:700 1.35rem/1.25 ui-serif,"Iowan Old Style",Palatino,Georgia,serif;margin:2.25rem 0 .6rem;
padding-top:.75rem;border-top:1px solid var(--regla)}
article h3{font-size:1.08rem;margin:1.5rem 0 .4rem}article h4,article h5{font-size:1rem;margin:1.2rem 0 .3rem}
article p,article li{max-width:72ch}article li{margin:.2rem 0}
code{font:.88em/1.5 ui-monospace,"JetBrains Mono","Cascadia Mono",Menlo,monospace;background:var(--hoja);
border:1px solid var(--regla);border-radius:.25rem;padding:.05em .3em;overflow-wrap:anywhere}
pre{background:var(--hoja);border:1px solid var(--regla);border-radius:.4rem;padding:.8rem 1rem;overflow-x:auto}
pre code{border:0;padding:0;background:none;overflow-wrap:normal}
a{color:var(--acento);text-underline-offset:.15em}a.ruta code{border-color:currentColor}
.tabla{overflow-x:auto;margin:1rem 0;border:1px solid var(--regla);border-radius:.4rem;background:var(--hoja)}
table{border-collapse:collapse;width:100%;font-size:.94rem}
th,td{text-align:left;vertical-align:top;padding:.5rem .7rem;border-bottom:1px solid var(--regla)}
th{font-weight:700;background:var(--papel);white-space:nowrap}tr:last-child td{border-bottom:0}
blockquote{margin:1rem 0;padding:.2rem 1rem;border-left:4px solid var(--regla);color:var(--tenue)}
.marca{display:inline-block;font:600 .72rem/1.5 ui-monospace,Menlo,monospace;padding:0 .4em;border-radius:.25rem;
vertical-align:.1em;border:1px solid currentColor}
.marca.medido{color:var(--pasa)}.marca.revisado{color:var(--acento)}.marca.sin-validar{color:var(--alerta)}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
@media print{button,.aviso{display:none}body{background:#fff}}
"""

JS = """
document.querySelectorAll('[data-copiar]').forEach(function(b){b.addEventListener('click',function(){
var t=document.getElementById(b.dataset.copiar).textContent,a=document.getElementById('aviso');
function hecho(m){a.textContent=m;}
if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(t).then(function(){
hecho('Comando copiado. Pégalo en la terminal del repo.');},function(){hecho('No se pudo copiar: selecciónalo a mano.');});}
else{var r=document.createRange();r.selectNodeContents(document.getElementById(b.dataset.copiar));
var s=getSelection();s.removeAllRanges();s.addRange(r);
hecho(document.execCommand('copy')?'Comando copiado. Pégalo en la terminal del repo.':'Queda seleccionado: cópialo con Ctrl+C.');}
});});
"""


def _por_que(estado: dict) -> str:
    partes = []
    if estado.get("cerrado_con"):
        partes.append(f'<p class="motivo"><strong>Por qué:</strong> {html.escape(estado["cerrado_con"])}</p>')
    abiertos = estado.get("hallazgos_vigentes") or []
    if abiertos:
        items = "".join(f'<li><span class="grav g-{html.escape(h.get("gravedad", ""))}">{html.escape(h.get("gravedad", ""))}'
                        f'</span> <code>{html.escape(h.get("firma", ""))}</code>'
                        f'<p>{html.escape(h.get("resumen", ""))}</p></li>' for h in abiertos)
        partes.append(f'<div class="abiertos"><h2>Queda abierto ({len(abiertos)})</h2><ul>{items}</ul></div>')
    return "".join(partes)


def pagina(meta: str, estado: dict, entrega: str, root: Path | None, comando: str, base: dict | None = None,
           nombre: str | None = None) -> str:
    resultado = estado.get("resultado") or estado.get("fase") or "abierto"
    titulo = RESULTADOS.get(resultado, resultado.capitalize())
    cuerpo = entrega
    m = re.match(r"^#\s+.*\n", cuerpo)  # el título de la entrega ya lo dice la cabecera
    if m:
        cuerpo = cuerpo[m.end():]
    num, _, titulo_meta = (nombre or meta).partition(" · ")
    if not titulo_meta:
        num, titulo_meta = "", nombre or meta
    datos = " · ".join(x for x in (num, f"rama {estado.get('rama') or '?'}", f"origen {estado.get('rama_origen') or '?'}",
                                   estado.get("cerrado") or estado.get("abierto") or "") if x)
    accion = ""
    if comando:
        accion = ('<section class="accion" aria-labelledby="t-accion"><h2 id="t-accion">Para integrarlo</h2>'
                  '<p>Lo decides tú. Desde la sesión del conductor, elige «Integrar»; o córrelo en la terminal del repo:'
                  f'</p><div class="comando"><code id="cmd">{html.escape(comando)}</code>'
                  '<button type="button" data-copiar="cmd">Copiar comando</button></div>'
                  '<p class="aviso" id="aviso" role="status" aria-live="polite"></p></section>')
    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(titulo_meta)} · {html.escape(titulo)}</title><style>{CSS}</style></head>
<body><main>
<header class="cabeza"><p class="eyebrow">metodo-ciclico · {html.escape(datos)}</p>
<h1>{html.escape(titulo_meta)}</h1>
<p class="sello r-{html.escape(resultado)}">{html.escape(titulo)}<small>{html.escape(QUE_SIGNIFICA.get(resultado, ""))}</small></p>
{_por_que(estado)}
</header>
{marcador(estado, base)}
{accion}
<article>
{markdown(cuerpo, root)}
</article>
</main><script>{JS}</script></body></html>
"""


def escribir(destino: Path, meta: str, estado: dict, entrega: str, root: Path | None, comando: str,
             base: dict | None = None, nombre: str | None = None) -> Path:
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(pagina(meta, estado, entrega, root, comando, base, nombre), encoding="utf-8")
    return destino
