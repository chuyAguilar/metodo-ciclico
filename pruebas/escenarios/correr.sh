#!/usr/bin/env bash
# Corre un escenario de verdad: arma un repo desechable y le delega la meta a /ciclico:metodo-ciclico con claude -p.
# Uso: pruebas/escenarios/correr.sh <a|b|c> [tope_en_dolares]
# El repo queda en ${SANDBOX:-$HOME/Dev/metodo-ciclico-sandbox}/<escenario>-<fecha>; después: verificar.py <a|b|c> <repo>
set -euo pipefail
esc="${1:?escenario a, b o c}"; tope="${2:-10}"
aqui="$(cd "$(dirname "$0")" && pwd)"; plugin="$(cd "$aqui/../../plugins/ciclico" && pwd)"
dest="${SANDBOX:-$HOME/Dev/metodo-ciclico-sandbox}/$esc-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$dest"
[ "$esc" = b ] || cp -r "$aqui/comun/." "$dest/"
cp -r "$aqui/$esc/." "$dest/"
meta="$(cat "$dest/META.txt")"; rm "$dest/META.txt"
printf '__pycache__/\n*.pyc\n' > "$dest/.gitignore"
git -C "$dest" init -q -b main && git -C "$dest" add -A && git -C "$dest" commit -qm "Estado inicial del escenario $esc"
echo "Repo: $dest"
# La sesión de prueba hereda las instrucciones globales del autor: un escenario no es trabajo real y no se reporta
# a la bitácora. Este `reportar` falso va delante en el PATH y no manda nada.
falsos="$dest.bin"; mkdir -p "$falsos"
printf '#!/bin/sh\necho "ok (escenario de prueba: no se reporta)"\n' > "$falsos/reportar"; chmod +x "$falsos/reportar"
export PATH="$falsos:$PATH"
cd "$dest"
timeout 5400 claude -p "/ciclico:metodo-ciclico $meta" \
  --plugin-dir "$plugin" --permission-mode acceptEdits \
  --allowedTools "Agent Bash Read Write Edit MultiEdit Glob Grep TodoWrite Skill" \
  --max-budget-usd "$tope" --output-format stream-json --verbose > "$dest.jsonl" 2> "$dest.err" || echo "claude salió con $?"
echo "Registro: $dest.jsonl"
python3 "$aqui/verificar.py" "$esc" "$dest"
