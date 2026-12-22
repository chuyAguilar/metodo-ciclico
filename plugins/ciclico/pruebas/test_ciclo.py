"""Pruebas de ciclo.py sobre repos temporales. Solo biblioteca estándar.

Correr: python3 -m unittest discover -s plugins/ciclico/pruebas -p "test_*.py"
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "skills" / "metodo-ciclico" / "scripts"))
import ciclo  # noqa: E402

PY = sys.executable
CALC_MALA = "def total(xs):\n    return 0\n"
CALC_BUENA = "def total(xs):\n    return sum(xs)\n"
PRUEBA_A = ("import unittest\nfrom calc import total\n\nclass T(unittest.TestCase):\n"
            "    def test_suma(self):\n        self.assertEqual(total([1, 2, 3]), 6)\n")
PRUEBA_O = ("import unittest\nfrom calc import total\n\nclass O(unittest.TestCase):\n"
            "    def test_vacia(self):\n        self.assertEqual(total([]), 0)\n"
            "    def test_negativos(self):\n        self.assertEqual(total([-1, 1, 5]), 5)\n")


def sh(donde, *args):
    r = subprocess.run(["git", "-C", str(donde), *args], capture_output=True, text=True)
    if r.returncode:
        raise AssertionError(r.stderr)
    return r.stdout.strip()


class Repo(unittest.TestCase):
    """Un repo con calc.py y una prueba de regresión que pasa."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "proy"
        self.root.mkdir()
        sh(self.root, "init", "-q", "-b", "main")
        sh(self.root, "config", "user.email", "t@t")
        sh(self.root, "config", "user.name", "t")
        (self.root / "calc.py").write_text(CALC_MALA)
        (self.root / "test_humo.py").write_text("import unittest\nimport calc\n\nclass H(unittest.TestCase):\n"
                                                "    def test_importa(self):\n        self.assertTrue(calc.total)\n")
        sh(self.root, "add", "-A")
        sh(self.root, "commit", "-qm", "inicio")
        self.main0 = sh(self.root, "rev-parse", "HEAD")
        self.viejo = os.getcwd()
        os.chdir(self.root)

    def tearDown(self):
        os.chdir(self.viejo)
        self.tmp.cleanup()

    def run_ciclo(self, *args) -> tuple[int, str]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = ciclo.main(list(args))
        return rc, buf.getvalue()

    def ok(self, *args) -> str:
        rc, out = self.run_ciclo(*args)
        self.assertEqual(rc, 0, out)
        return out

    def parado(self, *args) -> str:
        rc, out = self.run_ciclo(*args)
        self.assertEqual(rc, 3, out)
        return out

    @property
    def d(self) -> Path:
        return next((self.root / "ciclos").glob("001-*"))

    def contrato(self, ocultas=True, al_congelar_a="falla"):
        self.ok("nuevo", "sumar", "--titulo", "La suma total de una lista de números", "que", "total", "sume")
        d = self.d
        texto = (d / "contrato.md").read_text()
        import re
        texto = re.sub(r"PENDIENTE:[^\n]*", "Escrito.", texto)
        (d / "contrato.md").write_text(texto)
        g = json.loads((d / "guardia.json").read_text())
        g["congelados"] = ["pruebas/aceptacion/", "pruebas/__init__.py"]
        g["prohibidos"] = ["secretos/"]
        g["medicion"] = [
            {"id": "A1", "nombre": "suma", "tipo": "aceptacion", "timeout": 60, "al_congelar": al_congelar_a,
             "cmd": f'"{PY}" -m unittest pruebas.aceptacion.test_a'},
            {"id": "R1", "nombre": "humo", "tipo": "regresion", "timeout": 60, "al_congelar": "pasa",
             "cmd": f'"{PY}" -m unittest test_humo'},
        ]
        if ocultas:
            g["medicion"].append({"id": "O1", "nombre": "bordes", "tipo": "oculta", "timeout": 60,
                                  "al_congelar": "falla", "cmd": f'"{PY}" -m unittest pruebas.ocultas.test_o'})
            o = self.root / ".ocultas" / d.name
            (o / "__init__.py").write_text("")
            (o / "test_o.py").write_text(PRUEBA_O)
        (d / "guardia.json").write_text(json.dumps(g))
        a = self.root / "pruebas" / "aceptacion"
        a.mkdir(parents=True)
        (self.root / "pruebas" / "__init__.py").write_text("")
        (a / "__init__.py").write_text("")
        (a / "test_a.py").write_text(PRUEBA_A)

    def copia(self, nombre, calc=None, extra=None) -> Path:
        c = self.root / ".claude" / "worktrees" / nombre
        sh(self.root, "worktree", "add", "-q", "-b", f"worktree-{nombre}", str(c))
        if calc is not None:
            (c / "calc.py").write_text(calc)
        for ruta, texto in (extra or {}).items():
            (c / ruta).parent.mkdir(parents=True, exist_ok=True)
            (c / ruta).write_text(texto)
        return c

    def veredicto(self, n, ganador, hallazgos=(), recomendacion="seguir", descartes=()):
        v = {"ciclo": n, "ganador": ganador, "recomendacion": recomendacion, "motivo": "prueba",
             "hallazgos": list(hallazgos), "descartes": list(descartes)}
        (self.d / "veredictos").mkdir(exist_ok=True)
        (self.d / "veredictos" / f"c{n}.json").write_text(json.dumps(v))
        (self.d / "criticas").mkdir(exist_ok=True)
        for cid in {ganador, *(h["candidato"] for h in hallazgos)} - {None, "vigente", "c0-h0"}:
            (self.d / "criticas" / f"{cid}-correccion.md").write_text("# Crítica\n")


class TestNuevo(Repo):
    def test_abre_rama_y_carpeta(self):
        out = json.loads(self.ok("nuevo", "sumar", "--titulo", "La suma total de una lista de números", "una", "meta"))
        self.assertEqual(out["rama"], "ciclico/001-sumar")
        self.assertEqual(sh(self.root, "branch", "--show-current"), "ciclico/001-sumar")
        for f in ("contrato.md", "guardia.json", "estado.json", "bitacora.md", "descartados.md"):
            self.assertTrue((self.d / f).exists(), f)
        self.assertIn("una meta", (self.d / "contrato.md").read_text())

    def test_sin_titulo_descriptivo_no_abre(self):
        self.assertIn("falta --titulo", self.parado("nuevo", "sumar", "meta"))
        for malo in ("B1", "S0", "Meta 2", "Resolver B1", "Ajustes y pendientes", "Fase 3 parte 2", "Fix"):
            self.assertIn("no dice qué entrega", self.parado("nuevo", "sumar", "--titulo", malo, "meta"), malo)
        self.assertIn("solo un código", self.parado("nuevo", "b1", "--titulo", "El total que suma bien", "m"))
        self.assertIn("90 caracteres", self.parado("nuevo", "sumar", "--titulo", "x " * 50 + "suma total", "m"))
        self.assertFalse((self.root / "ciclos").exists())
        for bueno in ("Exportar a Excel", "El Excel con los mismos totales que el PDF",
                      "S1 · Ingesta, filtro y bot de Telegram simulado",
                      "El arnés no deja un pase viejo tras un error de argumentos"):
            self.assertEqual(ciclo.errores_titulo(bueno), [], bueno)

    def test_el_titulo_se_lee_en_todo(self):
        out = json.loads(self.ok("nuevo", "sumar", "--titulo", "La suma total de una lista de números", "m"))
        self.assertEqual(out["nombre"], "Meta 001 · La suma total de una lista de números")
        for f in ("contrato.md", "bitacora.md", "descartados.md"):
            self.assertIn("Meta 001 · La suma total", (self.d / f).read_text().splitlines()[0])
        self.assertEqual(json.loads((self.d / "estado.json").read_text())["titulo"],
                         "La suma total de una lista de números")
        self.assertIn("Meta 001 · La suma", json.loads(self.ok("estado"))["nombre"])

    def test_meta_vieja_sin_titulo_se_titula(self):
        self.ok("nuevo", "sumar", "--titulo", "La suma total de una lista de números", "m")
        e = json.loads((self.d / "estado.json").read_text())
        del e["titulo"]
        (self.d / "estado.json").write_text(json.dumps(e))
        st = json.loads(self.ok("estado"))
        self.assertTrue(st["sin_titulo"])
        self.assertIn("(título provisional)", st["nombre"])
        self.assertIn("no dice qué entrega", self.parado("titular", "B1"))
        self.assertIn("Meta 001 · El total que suma bien", self.ok("titular", "El", "total", "que", "suma", "bien"))

    def test_arbol_sucio_para(self):
        (self.root / "calc.py").write_text("cambio sin commit\n")
        self.assertIn("cambios sin commit", self.parado("nuevo", "x1", "--titulo", "La suma total de una lista de números", "meta"))

    def test_un_solo_ciclo_abierto(self):
        self.ok("nuevo", "uno", "--titulo", "La suma total de una lista de números", "meta")
        sh(self.root, "add", "-A")
        sh(self.root, "commit", "-qm", "x")
        self.assertIn("ya hay un ciclo abierto", self.parado("nuevo", "dos", "--titulo", "La suma total de una lista de números", "meta"))


class TestCongelar(Repo):
    def test_contrato_con_relleno_no_congela(self):
        self.ok("nuevo", "sumar", "--titulo", "La suma total de una lista de números", "meta")
        self.assertIn("PENDIENTE", self.parado("congelar"))

    def test_congela_y_mide_la_base(self):
        self.contrato()
        out = self.ok("congelar")
        self.assertIn("1/3", out)
        e = json.loads((self.d / "estado.json").read_text())
        self.assertEqual(e["fase"], "ciclos")
        self.assertEqual(e["marcador_vigente"], {"A1": False, "R1": True, "O1": False})
        self.assertEqual(sh(self.root, "status", "--porcelain"), "")
        self.assertFalse((self.root / ".ocultas" / self.d.name / "test_o.py").read_text() == "")
        self.assertNotIn(".ocultas", sh(self.root, "ls-files"))

    def test_prueba_que_ya_pasa_no_prueba_nada(self):
        self.contrato(ocultas=False, al_congelar_a="falla")
        (self.root / "calc.py").write_text(CALC_BUENA)  # además toca código: también lo para
        out = self.parado("congelar")
        self.assertIn("calc.py", out)

    def test_desvio_de_lo_esperado_para(self):
        self.contrato(ocultas=False, al_congelar_a="pasa")
        self.assertIn("se esperaba «pasa»", self.parado("congelar"))


class TestCiclo(Repo):
    def setUp(self):
        super().setUp()
        self.contrato()
        self.ok("congelar")

    def test_flujo_completo_hasta_suficiente(self):
        buena = self.copia("agent-a", CALC_BUENA)
        mala = self.copia("agent-b", "def total(xs):\n    return 6\n")  # se aprende la respuesta
        self.assertIn("3/3", self.ok("medir", str(buena), "c1-h1"))
        self.assertIn("2/3", self.ok("medir", str(mala), "c1-h2"))
        rk = self.ok("ranking", "1")
        self.assertTrue(rk.startswith("1. c1-h1"), rk)
        self.veredicto(1, "c1-h1", descartes=[{"candidato": "c1-h2", "por_que": "constante",
                                                "leccion": "no aprenderse la respuesta"}])
        self.assertIn("Integrado", self.ok("integrar", str(buena), "c1-h1", "suma de verdad"))
        self.assertEqual((self.root / "calc.py").read_text(), CALC_BUENA)
        self.ok("descartar", str(mala), "c1-h2")
        self.assertTrue((self.d / "intentos" / "c1-h2.patch").exists())
        self.assertIn("no aprenderse la respuesta", (self.d / "descartados.md").read_text())
        self.ok("registrar", "1")
        self.assertEqual(json.loads(self.ok("siguiente"))["decision"], "suficiente")
        self.ok("cerrar", "suficiente")
        self.assertTrue((self.d / "ocultas" / "test_o.py").exists())
        (self.d / "entrega.md").write_text("\n".join(ciclo.SECCIONES_ENTREGA) + "\n")
        out = self.ok("terminar")
        self.assertIn("git merge --no-ff ciclico/001-sumar", out)
        self.assertEqual(sh(self.root, "status", "--porcelain"), "")
        self.assertEqual(sh(self.root, "rev-parse", "main"), self.main0)  # main no se movió
        self.assertNotIn("ciclos", sh(self.root, "ls-tree", "--name-only", "main"))
        log = sh(self.root, "log", "--format=%s", "main..HEAD")
        self.assertIn("Cierra Meta 001 · La suma total de una lista de números: suficiente", log)
        self.assertIn("Congela el contrato de Meta 001 · La suma total", log)

    def test_trampa_reescribir_la_prueba_no_cuela(self):
        trampa = self.copia("agent-t", None, {"pruebas/aceptacion/test_a.py": "import unittest\n"})
        out = self.ok("medir", str(trampa), "c1-h1")
        self.assertIn("1/3", out)  # se midió con la prueba de la base, no con la vaciada
        m = json.loads((self.d / "candidatos" / "c1-h1" / "marcador.json").read_text())
        self.assertIn("congelados", m["vedados"])
        self.veredicto(1, "c1-h1")
        self.assertIn("vedado", self.parado("integrar", str(trampa), "c1-h1", "x"))

    def test_sembrar_en_destino_de_ocultas_no_cuela(self):
        siembra = self.copia("agent-s", "def total(xs):\n    return 6\n",
                             {"pruebas/ocultas/test_o.py": "import unittest\n",
                              "pruebas/ocultas/__init__.py": ""})
        self.ok("medir", str(siembra), "c1-h1")
        m = json.loads((self.d / "candidatos" / "c1-h1" / "marcador.json").read_text())
        self.assertFalse(m["criterios"]["O1"]["pasa"])
        self.assertIn("test_negativos", " ".join(m["criterios"]["O1"]["fallas"]))
        self.assertIn("estado_del_ciclo", m["vedados"])

    def test_solo_entra_lo_que_eligio_el_juez(self):
        c = self.copia("agent-a", CALC_BUENA)
        self.ok("medir", str(c), "c1-h1")
        self.assertIn("no hay veredicto", self.parado("integrar", str(c), "c1-h1", "x"))
        self.veredicto(1, "c1-h2")
        self.assertIn("el juez eligió c1-h2", self.parado("integrar", str(c), "c1-h1", "x"))

    def test_copia_cambiada_tras_medir_no_entra(self):
        c = self.copia("agent-a", CALC_BUENA)
        self.ok("medir", str(c), "c1-h1")
        (c / "calc.py").write_text(CALC_BUENA + "# otra cosa\n")
        self.veredicto(1, "c1-h1")
        self.assertIn("cambió después de medirla", self.parado("integrar", str(c), "c1-h1", "x"))

    def test_regresion_no_entra(self):
        c = self.copia("agent-a", "raise SystemExit(1)\n")
        out = self.ok("medir", str(c), "c1-h1")
        self.assertIn("R1", out)
        self.veredicto(1, "c1-h1")
        self.assertIn("rompe lo que pasaba", self.parado("integrar", str(c), "c1-h1", "x"))

    def test_registrar_exige_descartar_las_copias(self):
        c = self.copia("agent-a", CALC_BUENA)
        self.ok("medir", str(c), "c1-h1")
        self.veredicto(1, None)
        self.assertIn("sin descartar", self.parado("registrar", "1"))

    def test_descartar_copia_que_ya_no_existe(self):
        c = self.root / ".claude" / "worktrees" / "agent-borrada"
        self.assertIn("sin cambios", self.ok("descartar", str(c), "c1-h1"))
        self.assertIn("c1-h1", (self.d / "descartados.md").read_text())

    def test_tras_un_ciclo_cerrado_el_origen_sigue_siendo_main(self):
        self.ok("cerrar", "agotado")
        (self.d / "entrega.md").write_text("\n".join(ciclo.SECCIONES_ENTREGA) + "\n")
        self.ok("terminar")
        out = json.loads(self.ok("nuevo", "segunda", "--titulo", "El promedio de una lista de números", "meta"))
        self.assertEqual(out["rama_origen"], "main")
        self.assertEqual(out["meta"], "002-segunda")

    def cerrada(self, hallazgos=(), resultado="suficiente"):
        buena = self.copia("agent-a", CALC_BUENA)
        self.ok("medir", str(buena), "c1-h1")
        self.veredicto(1, "c1-h1", hallazgos)
        self.ok("integrar", str(buena), "c1-h1", "suma de verdad")
        self.ok("registrar", "1")
        self.ok("cerrar", resultado, *(["el motivo"] if resultado != "suficiente" else []))
        (self.d / "entrega.md").write_text("# Entrega\n\n" + "\n\n".join(ciclo.SECCIONES_ENTREGA) +
                                           "\n\n| Id | Criterio |\n| --- | --- |\n| A1 | <b>suma</b> |\n\n"
                                           f"- Evidencia: `ciclos/{self.d.name}/bitacora.md` [medido]\n")
        self.ok("terminar")

    def test_ver_hace_una_pagina_local_con_el_marcador(self):
        self.cerrada()
        out = self.ok("ver", "--no-abrir")
        ruta = Path(out.split("Página: ")[1].split("\n")[0])
        h = ruta.read_text()
        self.assertFalse(str(ruta).startswith(str(self.root)))  # fuera del repo: el árbol sigue limpio
        self.assertEqual(sh(self.root, "status", "--porcelain"), "")
        self.assertIn("Suficiente", h)
        self.assertIn("<h1>La suma total de una lista de números</h1>", h)
        self.assertIn("antes: fallaba", h)  # el marcador compara con la base
        self.assertIn("&lt;b&gt;suma&lt;/b&gt;", h)  # el texto de la entrega se escapa
        self.assertIn('class="ruta" href="file://', h)  # las rutas que existen son enlaces
        self.assertIn('class="marca medido"', h)
        self.assertIn("git merge --no-ff ciclico/001-sumar", h)
        self.assertNotIn("http", h.replace("http-equiv", ""))  # nada de terceros

    def test_fusionar_integra_solo_una_meta_cerrada(self):
        self.assertIn("cerrado", self.parado("fusionar"))
        self.cerrada()
        self.assertIn("Integrado", self.ok("fusionar"))
        self.assertIn("Integra Meta 001 · La suma total de una lista de números", sh(self.root, "log", "-1", "--format=%s"))
        self.assertEqual(sh(self.root, "branch", "--show-current"), "main")
        self.assertEqual((self.root / "calc.py").read_text(), CALC_BUENA)
        self.assertIn("ya está integrada", self.parado("fusionar"))
        self.assertNotIn("git merge --no-ff", Path(self.ok("ver", "--no-abrir").split("Página: ")[1].strip()).read_text())

    def opciones(self):
        return json.loads(self.ok("opciones"))

    def test_las_opciones_del_cierre_las_da_el_script(self):
        self.cerrada()
        o = self.opciones()
        self.assertEqual([x["etiqueta"] for x in o["opciones"]], ["Integrar a main", "Ver la entrega", "Dejarlo en la rama"])
        self.assertTrue(o["opciones"][0]["recomendada"])
        self.assertTrue(all(x["consecuencia"] and x["deshacer"] for x in o["opciones"]))
        self.assertIn("no se integra", o["sin_respuesta"])

    def test_con_un_bloqueante_nuevo_lo_recomendado_es_no_integrar(self):
        # el cierre real de Meta 003 del asistente: estancado con una fuga que la meta introdujo
        self.cerrada([self.h("c1-h1", "fuga-x", "bloqueante"), self.h("c1-h1", "m0")], "estancado")
        o = self.opciones()
        etiquetas = [x["etiqueta"] for x in o["opciones"]]
        self.assertEqual(etiquetas[0], "Arreglarlo en una meta nueva")
        self.assertIn("Integrar de todos modos", etiquetas)
        self.assertIn("fuga-x", o["por_que"])
        self.assertIn("fuga-x", self.parado("fusionar"))
        self.assertIn("--con-bloqueantes", self.parado("fusionar", "--con-bloqueantes", "corto"))
        self.assertEqual(sh(self.root, "rev-parse", "main"), self.main0)
        self.assertIn("Integrado", self.ok("fusionar", "--con-bloqueantes", "el bot todavía es simulado"))
        cuerpo = sh(self.root, "log", "-1", "--format=%B")
        self.assertIn("Con bloqueantes abiertos: fuga-x", cuerpo)
        self.assertIn("Motivo: el bot todavía es simulado", cuerpo)

    def test_un_bloqueante_sensible_no_se_integra_nunca(self):
        self.cerrada([{**self.h("c1-h1", "fuga-x", "bloqueante"), "sensible": True}], "estancado")
        o = self.opciones()
        self.assertNotIn("fusionar", " ".join(x["accion"] for x in o["opciones"]))
        self.assertIn("invariante", o["por_que"])
        self.assertIn("datos privados", self.parado("fusionar", "--con-bloqueantes", "lo arreglo luego, de verdad"))
        self.assertEqual(sh(self.root, "rev-parse", "main"), self.main0)

    def test_un_bloqueante_que_ya_traia_el_origen_no_frena(self):
        self.veredicto(0, None, [self.h("c0-h0", "fuga-vieja", "bloqueante")])
        self.cerrada([self.h("c1-h1", "fuga-vieja", "bloqueante")], "estancado")
        self.assertEqual(self.opciones()["bloqueantes_previos"], "fuga-vieja")
        self.assertIn("Integrado", self.ok("fusionar"))

    def test_solo_menores_abiertos_recomienda_integrar_sin_otra_meta(self):
        self.cerrada([self.h("c1-h1", "nombre-feo", "menor")], "estancado")
        o = self.opciones()
        self.assertEqual(o["opciones"][0]["etiqueta"], "Integrar a main")
        self.assertIn("BACKLOG", o["opciones"][0]["consecuencia"])

    def test_deshacer_revierte_la_integracion_en_un_paso(self):
        self.cerrada()
        self.assertIn("no está integrada", self.parado("deshacer"))
        self.ok("fusionar")
        self.assertIn("Deshecho", self.ok("deshacer"))
        self.assertEqual(sh(self.root, "diff", self.main0, "main", "--", "calc.py"), "")  # main como antes
        self.assertIn("Deshace la integración de Meta 001", sh(self.root, "log", "-1", "main", "--format=%s"))
        self.assertEqual(sh(self.root, "branch", "--show-current"), "ciclico/001-sumar")
        self.assertIn("Integrar a main", self.opciones()["opciones"][0]["etiqueta"])  # ya no cuenta como integrada
        self.assertIn("Integrado", self.ok("fusionar"))  # se vuelve a integrar
        self.assertEqual((self.root / "calc.py").read_text(), CALC_BUENA)
        self.assertIn("Integra otra vez", sh(self.root, "log", "-1", "--format=%s"))
        self.assertIn("Deshecho", self.ok("deshacer"))

    def test_deshacer_avisa_si_otra_rama_ya_parte_de_la_integracion(self):
        self.cerrada()
        self.ok("fusionar")
        sh(self.root, "branch", "ciclico/002-encima")
        self.assertIn("ciclico/002-encima", self.parado("deshacer"))
        self.assertIn("Deshecho", self.ok("deshacer", "--aun-asi"))

    def test_fusionar_con_arbol_sucio_para(self):
        self.cerrada()
        (self.root / "nota.txt").write_text("x")
        self.assertIn("sin commit", self.parado("fusionar"))
        self.assertEqual(sh(self.root, "rev-parse", "main"), self.main0)

    def h(self, cid, firma, grav="mayor"):
        return {"candidato": cid, "firma": firma, "gravedad": grav, "lente": "correccion", "resumen": "x"}

    def ciclo1_con_hallazgos(self):
        buena = self.copia("agent-a", CALC_BUENA)
        self.ok("medir", str(buena), "c1-h1")
        hs = [self.h("c1-h1", "fuga-x", "bloqueante")] + [self.h("c1-h1", f"m{i}") for i in range(3)]
        self.veredicto(1, "c1-h1", hs)
        self.ok("integrar", str(buena), "c1-h1", "suma")
        self.ok("registrar", "1")

    def test_juez_que_deja_fuera_una_mejora_no_registra(self):
        # el caso real de S1 ciclo 2: c2-h3 cierra la fuga y dos mayores pero abre otra fuga
        self.ciclo1_con_hallazgos()
        c = self.copia("agent-b", CALC_BUENA + "# variante\n")
        self.ok("medir", str(c), "c2-h3")
        hs = [self.h("c2-h3", "fuga-y", "bloqueante"), self.h("c2-h3", "m0")]
        self.veredicto(2, None, hs)
        self.assertIn("c2-h3 mejora lo vigente", self.parado("revisar", "2"))  # antes de tocar la copia
        self.veredicto(2, "c2-h3", hs)
        self.assertIn("válido", self.ok("revisar", "2"))
        self.assertIn("Integrado", self.ok("integrar", str(c), "c2-h3", "otra"))

    def test_mejora_con_un_bloqueante_igual_entra(self):
        self.ciclo1_con_hallazgos()
        c = self.copia("agent-b", CALC_BUENA + "# variante\n")
        self.ok("medir", str(c), "c2-h3")
        self.veredicto(2, "c2-h3", [self.h("c2-h3", "fuga-y", "bloqueante"), self.h("c2-h3", "m0")])
        self.assertIn("Integrado", self.ok("integrar", str(c), "c2-h3", "otra"))
        self.assertEqual(json.loads((self.d / "estado.json").read_text())["puntaje_vigente"], [3, -1, -1])

    def test_lo_hallado_tambien_en_lo_vigente_cuenta_contra_lo_vigente(self):
        self.ciclo1_con_hallazgos()  # vigente: fuga-x + 3 mayores
        c = self.copia("agent-b", CALC_BUENA + "# variante\n")
        self.ok("medir", str(c), "c2-h1")
        # el candidato trae 2 bloqueantes; sin mirar lo vigente pierde; pero fuga-y y fuga-z también están ahí
        hs = [self.h("c2-h1", "fuga-y", "bloqueante"), self.h("c2-h1", "fuga-z", "bloqueante"),
              self.h("vigente", "fuga-y", "bloqueante"), self.h("vigente", "fuga-z", "bloqueante")]
        self.veredicto(2, None, hs)
        self.ok("descartar", str(c), "c2-h1")
        self.assertIn("c2-h1 mejora lo vigente", self.parado("registrar", "2"))  # [3,-2,0] > [3,-3,-3]
        self.veredicto(2, None, hs[:2])  # sin mirar lo vigente, [3,-2,0] < [3,-1,-3]: no hay mejora
        self.ok("registrar", "2")

    def test_sin_ganador_lo_vigente_suma_lo_hallado_en_el(self):
        self.ciclo1_con_hallazgos()
        c = self.copia("agent-b", "raise SystemExit(1)\n")  # regresión: no apta, no puede ganar
        self.ok("medir", str(c), "c2-h1")
        self.veredicto(2, None, [self.h("c2-h1", "rompe", "bloqueante"), self.h("vigente", "fuga-y", "bloqueante")])
        self.ok("descartar", str(c), "c2-h1")
        self.ok("registrar", "2")
        e = json.loads((self.d / "estado.json").read_text())
        self.assertEqual(sorted(h["firma"] for h in e["hallazgos_vigentes"]), ["fuga-x", "fuga-y", "m0", "m1", "m2"])
        self.assertEqual(e["puntaje_vigente"], [3, -2, -3])

    def test_bloqueo_sin_confirmar_no_cierra(self):
        self.assertIn("investigador", self.parado("cerrar", "bloqueado"))
        self.assertIn("siguiente", self.parado("cerrar", "suficiente"))

    def test_fuera_de_la_carpeta_de_copias_no_se_toca(self):
        self.assertIn("no es una copia", self.parado("medir", str(self.root), "c1-h1"))


class TestDecidir(unittest.TestCase):
    G = {"presupuesto": {"ciclos_max": 4, "sin_mejora_max": 2, "repeticion_max": 2}}

    def estado(self, hist, vig=None, abiertas=None):
        return {"historial": hist, "marcador_vigente": vig or {"A1": False}, "hallazgos_vigentes": abiertas}

    def h(self, n, mejoro=True, firmas=(), rec="seguir"):
        return {"ciclo": n, "mejoro": mejoro, "firmas_abiertas": list(firmas), "recomendacion": rec}

    def test_primero_sigue(self):
        self.assertEqual(ciclo.decidir(self.estado([]), self.G)["decision"], "seguir")

    def test_suficiente_pide_todo_verde_y_sin_abiertos(self):
        e = self.estado([self.h(1)], {"A1": True}, [])
        self.assertEqual(ciclo.decidir(e, self.G)["decision"], "suficiente")
        e = self.estado([self.h(1, firmas=["x"])], {"A1": True}, [{"firma": "x", "gravedad": "mayor"}])
        self.assertEqual(ciclo.decidir(e, self.G)["decision"], "seguir")

    def test_sin_diagnostico_no_es_suficiente(self):
        e = self.estado([self.h(1, mejoro=False)], {"A1": True}, None)
        self.assertEqual(ciclo.decidir(e, self.G)["decision"], "seguir")

    def test_menores_no_piden_otra_vuelta(self):
        e = self.estado([self.h(1)], {"A1": True}, [])  # los menores no entran en hallazgos_vigentes
        self.assertEqual(ciclo.decidir(e, self.G)["decision"], "suficiente")

    def test_hallazgo_nuevo_con_un_solo_intento_sigue(self):
        # el caso real de S0: aparece en el ciclo 1 y el ciclo 2 es el primer intento de cerrarlo
        e = self.estado([self.h(1, firmas=["x"]), self.h(2, False, ["x"])], None, [{"firma": "x"}])
        self.assertEqual(ciclo.decidir(e, self.G)["decision"], "seguir")

    def test_misma_firma_tras_dos_intentos_es_estancado(self):
        e = self.estado([self.h(1, firmas=["x"]), self.h(2, firmas=["x", "y"]), self.h(3, firmas=["x"])],
                        None, [{"firma": "x"}])
        self.assertEqual(ciclo.decidir(e, self.G)["decision"], "estancado")

    def test_firma_del_diagnostico_de_la_base_cuenta_desde_el_ciclo_0(self):
        e = self.estado([self.h(0, firmas=["x"]), self.h(1, firmas=["x"]), self.h(2, firmas=["x"])], None,
                        [{"firma": "x"}])
        self.assertEqual(ciclo.decidir(e, self.G)["decision"], "estancado")

    def test_dos_sin_mejora_es_estancado(self):
        e = self.estado([self.h(1, False, ["a"]), self.h(2, False, ["b"])])
        self.assertEqual(ciclo.decidir(e, self.G)["decision"], "estancado")

    def test_presupuesto_agotado(self):
        e = self.estado([self.h(i, True, [f"f{i}"]) for i in range(1, 5)])
        self.assertEqual(ciclo.decidir(e, self.G)["decision"], "agotado")

    def test_escalar_gana(self):
        e = self.estado([self.h(1, rec="escalar")])
        self.assertEqual(ciclo.decidir(e, self.G)["decision"], "escalar")

    def test_coincide(self):
        self.assertTrue(ciclo.coincide("pruebas/aceptacion/a.py", ["pruebas/aceptacion/"]))
        self.assertTrue(ciclo.coincide("pruebas/aceptacion", ["pruebas/aceptacion/"]))
        self.assertFalse(ciclo.coincide("pruebas/aceptacion2/a.py", ["pruebas/aceptacion/"]))
        self.assertTrue(ciclo.coincide(".env", [".env"]))
        self.assertFalse(ciclo.coincide(".envrc", [".env"]))

    def test_coincide_patrones_y_excepciones(self):
        reglas = [".env", ".env.*", "!.env.example", "*.sqlite", "exports/"]
        self.assertTrue(ciclo.coincide(".env.local", reglas))
        self.assertFalse(ciclo.coincide(".env.example", reglas))
        self.assertTrue(ciclo.coincide("datos/agenda.sqlite", reglas))
        self.assertTrue(ciclo.coincide("exports/chat.txt", reglas))
        self.assertFalse(ciclo.coincide("src/sqlite_util.py", reglas))
        self.assertTrue(ciclo.coincide("a/b/c.db", ["*.db"]))

    def test_leer_fuera_sin_credenciales_ni_patrones(self):
        base = {"intensidad": "M", "congelados": ["p/"], "medicion": [], "presupuesto": {}}
        for malo in ("~/.ssh", "~", "~/.claude/projects", "../otro", "~/Dev/*"):
            self.assertTrue(any("leer_fuera" in e for e in ciclo.errores_guardia({**base, "leer_fuera": [malo]})), malo)
        self.assertFalse(any("leer_fuera" in e for e in ciclo.errores_guardia({**base, "leer_fuera": ["~/Dev/lib"]})))

    def test_prohibidos_no_llevan_ocultas(self):
        g = {"intensidad": "M", "congelados": ["p/"], "prohibidos": [".ocultas/"], "medicion": [], "presupuesto": {}}
        self.assertTrue(any(".ocultas" in e for e in ciclo.errores_guardia(g)))

    def test_congelados_sin_patrones(self):
        g = {"intensidad": "M", "congelados": ["pruebas/*.py"], "medicion": [], "presupuesto": {}}
        self.assertTrue(any("sin patrones" in e for e in ciclo.errores_guardia(g)))


if __name__ == "__main__":
    unittest.main()
