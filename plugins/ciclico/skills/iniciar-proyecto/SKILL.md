---
name: iniciar-proyecto
description: Deja un repo listo para trabajar con el método cíclico en una sola pasada con el «autorizado» del autor — declara su hoja de ruta y sus invariantes en .claude/ciclico.json, agrega el bloque del método a CLAUDE.md, crea docs/BACKLOG.md y revisa que los permisos protejan los secretos sin bloquear lo que una meta necesita. Úsala cuando el autor escriba /ciclico:iniciar-proyecto o pida «prepara el proyecto para el método cíclico».
disable-model-invocation: true
---

# iniciar-proyecto · el repo listo para correr metas

El método funciona en cualquier repo con git; esto evita los tropiezos que sí se vieron en uso real: no saber cuánto falta para el objetivo, invariantes que nadie le pasa a los críticos y un permiso que impide crear `.env.example`.

## Reglas

- **Una sola pasada, con autorización.** Primero lees y propones; escribes solo después de que el autor diga «autorizado» (o elija «Aplicar» en la pregunta).
- **No pisas lo del proyecto.** Si ya hay `CLAUDE.md`, invariantes o BACKLOG, se agregan o se declaran, no se reemplazan. Un permiso del proyecto que choca no se borra sin preguntar.
- **No con una meta abierta.** Si `CICLO proyecto` da `meta_abierta`, dilo y para: se prepara al cerrarla.
- **Número con título** para metas, entradas del BACKLOG e invariantes.

`CICLO` es `python3 "<carpeta de esta skill>/../metodo-ciclico/scripts/ciclo.py"` (la carpeta es `${CLAUDE_SKILL_DIR}`); las plantillas están en `<carpeta de esta skill>/plantillas/`.

## 1. Lo que se lee (sin escribir nada)

1. `git --no-optional-locks status --short`. Con cambios sin commit, dilo y para: lo tuyo tiene que quedar en su propio commit.
2. `CICLO proyecto`: cada pieza con `ok`, `falta`, `choca` o `desactualizada`, y candidatos para la hoja de ruta y las invariantes. Si `config` ya está `ok`, el proyecto ya está preparado: di que use `/ciclico:actualizar-proyecto` y para.
3. El `README` y el `CLAUDE.md` del proyecto, para entender qué es y qué reglas ya tiene.

## 2. La propuesta

Una pregunta con `AskUserQuestion` por cada decisión que no puedas sacar de los archivos (máximo tres, en un solo mensaje, la recomendada primero):
- **Hoja de ruta:** el candidato que encontraste · «No tiene; la escribo después» (`retomar` no podrá decir cuánto falta).
- **Invariantes:** el candidato · «Crearlas desde la plantilla» (las llenas con lo que el `CLAUDE.md` y el README ya prohíben: secretos, datos privados, decisiones cerradas; cada una citando de dónde sale) · «No tiene».
- **Permisos** (solo si `permisos` dice `choca` o `falta`): «Ajustarlos (recomendada)», con el cambio exacto · «Dejarlos así», con su consecuencia (p. ej. ningún agente podrá crear `.env.example`).

Luego, en máximo 12 líneas, lo que vas a escribir, archivo por archivo, y pregunta «¿Lo aplico?»: «Aplicar (recomendada)» · «No».

## 3. Lo que se escribe (solo lo autorizado)

1. **Las invariantes**, si se eligió crearlas: `docs/INVARIANTES.md` desde `plantillas/invariantes.md`, sin dejar ningún `{{`.
2. `CICLO preparar --hoja-de-ruta <ruta> --invariantes <ruta>` (omite la que no exista): escribe `.claude/ciclico.json` y crea el BACKLOG si falta.
3. **`CLAUDE.md`:** agrega al final el bloque de `plantillas/claude-md.md` con los marcadores llenos (si no hay `CLAUDE.md`, créalo con un título y ese bloque). Si el proyecto ya dice algo de cómo se desarrolla, deja lo suyo y quita del bloque solo lo que repita.
4. **Permisos**, si se autorizó: en `.claude/settings.json`, una regla de lectura que tape `.env.*` y deje `.env.example` no existe (los `deny` no aceptan excepciones), así que se cambia por la lista de lo secreto: `Read(.env)`, `Read(.env.local)`, `Read(.env.*.local)`, `Read(.env.production)`, `Read(.env.development)`. Agrega las que falten de `NEGADAS` sin quitar ninguna otra regla.
5. `CICLO proyecto` otra vez: todo lo autorizado tiene que dar `ok`. Si no, dilo.
6. Un commit solo con esos archivos: `git add <los archivos> && git commit -m "Prepara el proyecto para el método cíclico"`.

## 4. Al terminar

Cinco líneas: qué quedó (cada pieza y su archivo), lo que el autor decidió dejar fuera y su consecuencia, y el siguiente paso: `/ciclico:retomar` para ver la hoja de ruta, o `/ciclico:metodo-ciclico <meta>` para la primera meta.
