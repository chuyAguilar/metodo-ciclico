"""Pruebas del guardián (hooks/guardia.py y el comando de hooks.json) sobre un repo con un ciclo abierto."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PLUGIN = AQUI.parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(PLUGIN / "hooks"))
import guardia  # noqa: E402
from test_ciclo import CALC_BUENA, Repo  # noqa: E402


class Base(Repo):
    congelar = True

    def setUp(self):
        super().setUp()
        self.contrato()
        if self.congelar:
            self.ok("congelar")
        self.meta = self.d.name
        os.environ.pop("CLAUDE_PROJECT_DIR", None)

    def decide(self, herramienta, entrada, papel=None, cwd=None):
        p = {"tool_name": herramienta, "tool_input": entrada, "cwd": str(cwd or self.root)}
        if papel:
            p["agent_type"] = papel if ":" in papel else f"ciclico:{papel}"
        return guardia.decidir(p)

    def niega(self, *a, **k):
        motivo = self.decide(*a, **k)
        self.assertIsNotNone(motivo, f"debió negar: {a}")
        return motivo

    def deja(self, *a, **k):
        motivo = self.decide(*a, **k)
        self.assertIsNone(motivo, f"debió dejar {a}: {motivo}")

    def w(self, ruta):
        return {"file_path": str(ruta), "content": "x"}


class TestCiclos(Base):
    def test_conductor_no_escribe_codigo_ni_veredictos(self):
        self.niega("Write", self.w(self.root / "calc.py"))
        self.niega("Write", self.w(self.d / "veredictos" / "c1.json"))
        self.niega("Write", self.w(self.d / "criticas" / "c1-h1-diseno.md"))
        self.niega("Edit", {"file_path": str(self.d / "estado.json")})
        self.niega("Write", self.w(self.d / "contrato.md"))  # congelado
        self.deja("Write", self.w(self.d / "notas" / "encargo.md"))
        self.deja("Write", self.w(self.root / "docs" / "BACKLOG.md"))

    def test_ejecutor_solo_en_su_copia(self):
        c = self.copia("agent-e")
        self.deja("Write", self.w(c / "calc.py"), "ejecutor", cwd=c)
        self.deja("Write", self.w("calc.py"), "ejecutor", cwd=c)  # relativa a su copia
        self.assertIn("congelados", self.niega("Write", self.w(c / "pruebas/aceptacion/test_a.py"), "ejecutor", cwd=c))
        self.niega("Write", self.w(c / "pruebas/ocultas/test_x.py"), "ejecutor", cwd=c)
        self.niega("Write", self.w(c / f"ciclos/{self.meta}/descartados.md"), "ejecutor", cwd=c)
        self.niega("Write", self.w(self.root / "calc.py"), "ejecutor", cwd=c)
        self.assertIn("isolation", self.niega("Write", self.w(self.root / "calc.py"), "ejecutor"))
        otra = self.copia("agent-otra")
        self.niega("Write", self.w(otra / "calc.py"), "ejecutor", cwd=c)

    def test_cada_papel_su_carpeta(self):
        self.deja("Write", self.w(self.d / "criticas/c1-h1-correccion.md"), "critico-correccion")
        self.niega("Write", self.w(self.root / "calc.py"), "critico-diseno")
        self.deja("Write", self.w(self.d / "veredictos/c1.json"), "juez")
        self.niega("Write", self.w(self.d / "criticas/x.md"), "juez")
        self.deja("Write", self.w(self.d / "hipotesis/c1.md"), "estratega")
        self.deja("Write", self.w(self.d / "bloqueos/1.md"), "investigador")
        self.niega("Write", self.w(self.d / "entrega.md"), "relator")  # aún no es la entrega
        self.niega("Write", self.w(self.root / "pruebas/aceptacion/test_b.py"), "autor-pruebas")  # ya congelado

    def test_ajeno_no_escribe(self):
        self.assertIn("ciclico", self.niega("Write", self.w(self.d / "notas/x.md"), "general-purpose"))
        self.deja("Read", {"file_path": str(self.root / "calc.py")}, "Explore")

    def test_ocultas_y_prohibidos_no_se_leen(self):
        c = self.copia("agent-e")
        oc = self.root / ".ocultas" / self.meta / "test_o.py"
        self.niega("Read", {"file_path": str(oc)}, "ejecutor", cwd=c)
        self.niega("Read", {"file_path": str(oc)})
        self.niega("Grep", {"pattern": "x", "path": str(self.root / ".ocultas")}, "estratega")
        self.niega("Glob", {"pattern": "**/.ocultas/**"}, "ejecutor", cwd=c)
        self.niega("Read", {"file_path": str(self.root / "secretos" / "llave.txt")}, "juez")
        self.niega("Read", {"file_path": "secretos/llave.txt"}, "ejecutor", cwd=c)
        self.deja("Read", {"file_path": str(self.root / "pruebas/aceptacion/test_a.py")}, "ejecutor", cwd=c)

    def test_prohibidos_con_patrones(self):
        g = json.loads((self.d / "guardia.json").read_text())
        g["prohibidos"] = [".env", ".env.*", "!.env.example", "*.sqlite"]
        (self.d / "guardia.json").write_text(json.dumps(g))
        c = self.copia("agent-e")
        self.niega("Read", {"file_path": str(self.root / ".env.local")}, "ejecutor", cwd=c)
        self.niega("Read", {"file_path": "datos/agenda.sqlite"}, "juez")
        self.niega("Write", self.w(c / "datos" / "x.sqlite"), "ejecutor", cwd=c)
        self.deja("Write", self.w(c / ".env.example"), "ejecutor", cwd=c)
        self.niega("Bash", {"command": "cat .env"}, "ejecutor", cwd=c)
        self.niega("Bash", {"command": f"sqlite3 {c}/datos/agenda.sqlite .tables"}, "ejecutor", cwd=c)
        self.deja("Bash", {"command": "cat .env.example && python3 -m unittest"}, "ejecutor", cwd=c)

    def test_no_lee_carpetas_ajenas(self):
        casa = self.root.parent  # la carpeta personal de la prueba: el repo y una carpeta hermana
        otra = casa / "otro-proyecto"
        otra.mkdir()
        (otra / "notas.md").write_text("privado")
        (casa / ".local" / "bin").mkdir(parents=True)
        viejo = os.environ.get("HOME")
        os.environ["HOME"] = str(casa)
        try:
            c = self.copia("agent-e")
            for papel, cwd in ((None, None), ("juez", None), ("ejecutor", c)):
                self.assertIn("fuera del proyecto", self.niega("Read", {"file_path": str(otra / "notas.md")}, papel, cwd=cwd))
                self.niega("Grep", {"pattern": "x", "path": str(otra)}, papel, cwd=cwd)
                self.niega("Glob", {"pattern": f"{otra}/**/*.md"}, papel, cwd=cwd)
                self.niega("Bash", {"command": f"cat {otra}/notas.md"}, papel, cwd=cwd)
                self.niega("Bash", {"command": "ls ~/otro-proyecto"}, papel, cwd=cwd)
                self.niega("Bash", {"command": "cat $HOME/otro-proyecto/notas.md"}, papel, cwd=cwd)
                self.niega("Read", {"file_path": str(casa / ".ssh" / "id_ed25519")}, papel, cwd=cwd)
            self.niega("Bash", {"command": "cat ../otro-proyecto/notas.md"})
            self.niega("Bash", {"command": "cd .. && ls"})
            # lo necesario para trabajar sí
            self.deja("Read", {"file_path": str(self.root / "calc.py")}, "juez")
            self.deja("Read", {"file_path": str(guardia.PLUGIN / "skills" / "metodo-ciclico" / "SKILL.md")})
            self.deja("Bash", {"command": f"{casa}/.local/bin/uv run pytest -q && ls /usr/lib /tmp"}, "ejecutor", cwd=c)
            self.deja("Bash", {"command": "grep -n '/^def /' calc.py; python3 -c 'print(1)' > /dev/null"}, "ejecutor",
                      cwd=c)
            self.deja("Read", {"file_path": "/etc/os-release"}, "juez")
            # lo que el contrato declara
            g = json.loads((self.d / "guardia.json").read_text())
            g["leer_fuera"] = [str(otra)]
            (self.d / "guardia.json").write_text(json.dumps(g))
            self.deja("Read", {"file_path": str(otra / "notas.md")}, "juez")
        finally:
            os.environ["HOME"] = viejo

    def test_sin_carpeta_personal_no_se_cae(self):
        """B20: un gancho sin $HOME ni cuenta en el sistema decide igual: deja el trabajo y niega lo ajeno."""
        viejo, pw = os.environ.pop("HOME", None), guardia.pwd.getpwuid
        guardia.pwd.getpwuid = lambda uid: (_ for _ in ()).throw(KeyError(uid))
        try:
            self.assertIsNone(guardia.casa())
            c = self.copia("agent-h")
            self.deja("Bash", {"command": "python3 - src/a.py <<'E'\nprint(1)\nE"}, "ejecutor", cwd=c)
            self.deja("Bash", {"command": "cat >> DECISIONS.md <<'E'\nx\nE"}, "ejecutor", cwd=c)
            self.deja("Write", self.w(c / "calc.py"), "ejecutor", cwd=c)
            self.deja("Bash", {"command": "ls ~ /usr/lib /tmp"}, "ejecutor", cwd=c)
            self.assertIn("fuera del proyecto", self.niega("Read", {"file_path": "/home/alguien/notas.md"}, "juez"))
        finally:
            guardia.pwd.getpwuid = pw
            if viejo is not None:
                os.environ["HOME"] = viejo

    def test_git_de_solo_lectura(self):
        self.deja("Bash", {"command": "git --no-optional-locks status --short"})
        self.deja("Bash", {"command": "git log --oneline -3 && git diff --stat"})
        self.deja("Bash", {"command": "git branch --show-current"})
        for cmd in ("git commit -m x", "git push", "git reset --hard HEAD~1", "git checkout main",
                    "git merge x", "git branch -D x", "git worktree remove x", "git stash", "cd x && git rebase y"):
            self.niega("Bash", {"command": cmd})

    def test_ciclo_py_por_papel(self):
        self.deja("Bash", {"command": 'python3 "/x/scripts/ciclo.py" integrar /a c1-h1 "t"'})
        self.deja("Bash", {"command": "python3 /x/ciclo.py medir /a c1-h1"}, "verificador")
        self.niega("Bash", {"command": "python3 /x/ciclo.py integrar /a c1-h1 t"}, "verificador")
        c = self.copia("agent-e")
        self.deja("Bash", {"command": "python3 /x/ciclo.py enlazar ."}, "ejecutor", cwd=c)
        self.niega("Bash", {"command": "python3 /x/ciclo.py descartar . c1-h1"}, "ejecutor", cwd=c)
        self.niega("Bash", {"command": "python3 /x/ciclo.py registrar 1"}, "juez")

    def test_shell_no_escribe_lo_vedado(self):
        self.niega("Bash", {"command": f"echo x > ciclos/{self.meta}/veredictos/c1.json"})
        self.niega("Bash", {"command": "cat .ocultas/x/test.py"})
        self.deja("Bash", {"command": "cat ciclos/x/estado.json ciclos/x/guardia.json"})
        self.niega("Bash", {"command": "echo {} > ciclos/x/estado.json"})
        self.niega("Bash", {"command": f"cd ciclos/{self.meta}/candidatos && cat > informe.md"})
        self.niega("Bash", {"command": "ls secretos/"}, "ejecutor")
        c = self.copia("agent-e")
        self.niega("Bash", {"command": "sed -i s/6/0/ pruebas/aceptacion/test_a.py"}, "ejecutor", cwd=c)
        self.niega("Bash", {"command": f"cat {self.root}/calc.py"}, "ejecutor", cwd=c)
        self.niega("Bash", {"command": f"cp x.py {self.d}/hipotesis/c1.md"}, "ejecutor", cwd=c)
        self.deja("Bash", {"command": f"cd {c} && python3 -m unittest 2>&1 | tail -5"}, "ejecutor", cwd=c)
        self.niega("Bash", {"command": "echo hola > nota.txt"}, "verificador")
        self.deja("Bash", {"command": "python3 -m unittest pruebas.aceptacion.test_a 2>&1"}, "verificador")

    def test_falsos_positivos_de_la_corrida_a(self):
        c = self.copia("agent-e")
        self.deja("Bash", {"command": "sed -i '/^X = /d' calc.py && timeout 60 python3 -m unittest discover -s "
                                      "pruebas/aceptacion"}, "ejecutor", cwd=c)
        self.deja("Bash", {"command": "which ciclo.py soffice python3"}, "autor-pruebas")
        self.deja("Bash", {"command": "git archive HEAD | tar -t | head"}, "autor-pruebas")
        self.deja("Write", self.w("/tmp/ap-ref/calc.py"), "autor-pruebas")
        self.deja("Write", self.w("/tmp/borrador.txt"), "ejecutor", cwd=c)
        self.niega("Write", self.w(Path.home() / "no-existe-ciclico" / "x.py"), "ejecutor", cwd=c)
        self.deja("Bash", {"command": "d=$(mktemp -d); cd $d && printf 'a,1' > a.csv"}, "analista")
        self.niega("Bash", {"command": "printf 'a' > nota.txt"}, "analista")
        self.deja("Bash", {"command": "git check-ignore -v .claude/worktrees"}, "autor-pruebas")
        self.deja("Bash", {"command": f"git apply {self.d}/intentos/c1-h2.patch && git status --short"}, "ejecutor",
                  cwd=c)
        self.niega("Bash", {"command": "git apply --index x.patch"}, "ejecutor", cwd=c)
        self.niega("Bash", {"command": "git apply x.patch"}, "estratega")

    def test_lanzamientos(self):
        self.niega("Agent", {"subagent_type": "ciclico:ejecutor", "prompt": "x"})
        self.deja("Agent", {"subagent_type": "ciclico:ejecutor", "prompt": "x", "isolation": "worktree"})
        self.deja("Agent", {"subagent_type": "ciclico:juez", "prompt": "x"})
        self.niega("Agent", {"subagent_type": "ciclico:juez", "prompt": "x"}, "estratega")

    def test_sin_ciclo_abierto_no_dice_nada(self):
        self.ok("cerrar", "agotado")
        (self.d / "entrega.md").write_text("\n".join(__import__("ciclo").SECCIONES_ENTREGA) + "\n" + self.integrar())
        self.ok("terminar")
        self.deja("Write", self.w(self.root / "calc.py"))
        self.deja("Bash", {"command": "git commit -m x"})


class TestContrato(Base):
    congelar = False

    def test_contrato_lo_escriben_analista_y_autor_pruebas(self):
        self.deja("Write", self.w(self.d / "contrato.md"), "analista")
        self.deja("Write", self.w(self.d / "guardia.json"), "analista")
        self.niega("Write", self.w(self.root / "calc.py"), "analista")
        self.deja("Write", self.w(self.root / "pruebas/aceptacion/test_b.py"), "autor-pruebas")
        self.deja("Write", self.w(self.root / ".ocultas" / self.meta / "test_p.py"), "autor-pruebas")
        self.deja("Read", {"file_path": str(self.root / ".ocultas" / self.meta / "test_o.py")}, "autor-pruebas")
        self.niega("Write", self.w(self.root / "calc.py"), "autor-pruebas")
        self.niega("Write", self.w(self.root / "calc.py"), "ejecutor")


class TestSinCiclos(unittest.TestCase):
    def test_repo_sin_ciclos(self):
        p = {"tool_name": "Write", "tool_input": {"file_path": "/tmp/x"}, "cwd": str(PLUGIN)}
        self.assertIsNone(guardia.decidir(p))


class TestComandoDelHook(Base):
    """El comando literal de hooks.json, por la shell, como lo corre Claude Code."""

    def correr(self, payload, entorno):
        cmd = json.loads((PLUGIN / "hooks" / "hooks.json").read_text())["hooks"]["PreToolUse"][0]["hooks"][0]
        env = dict(os.environ, CLAUDE_PLUGIN_ROOT=str(PLUGIN), **entorno)
        r = subprocess.run([shutil.which("bash") or "bash", "-c", cmd["command"]], input=json.dumps(payload), capture_output=True,
                           text=True, env=env, timeout=30)
        return r.returncode, r.stdout

    def test_niega_por_la_shell(self):
        rc, out = self.correr({"tool_name": "Write", "tool_input": self.w(self.root / "calc.py"), "cwd": str(self.root)},
                              {"CLAUDE_PROJECT_DIR": str(self.root)})
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_sin_ciclos_ni_arranca_python(self):
        rc, out = self.correr({"tool_name": "Write"}, {"CLAUDE_PROJECT_DIR": str(PLUGIN)})
        self.assertEqual((rc, out), (0, ""))

    def test_falla_cerrado_si_no_hay_python(self):
        rc, out = self.correr({"tool_name": "Write"}, {"CLAUDE_PROJECT_DIR": str(self.root), "PATH": "/nada"})
        self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecision"], "deny")


if __name__ == "__main__":
    unittest.main()
