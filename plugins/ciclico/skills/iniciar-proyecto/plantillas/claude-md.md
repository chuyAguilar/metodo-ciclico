<!-- ciclico -->
## Cómo se trabaja: método cíclico

- **Una meta a la vez**, lanzada con `/ciclico:metodo-ciclico <meta>`. La hoja de ruta es `{{HOJA_DE_RUTA}}`; `/ciclico:retomar` dice cuánto va y cuál es la siguiente meta.
- **Las invariantes** (lo que nunca se rompe ni se integra) están en `{{INVARIANTES}}`. El analista las copia al contrato y los críticos las usan para marcar un bloqueante como sensible.
- Cada meta trabaja en su rama `ciclico/NNN-nombre`, con sus propios commits. Nadie hace commits a mano durante una meta. Integrarla a la rama de origen lo decide el autor al cerrar, con la pregunta que arma el método; nunca con `git merge` a mano.
- Todo lo de cada meta queda en `ciclos/NNN-nombre/` y lo escribe el plugin: no se edita a mano. Lo pendiente va a `{{BACKLOG}}`, con número y título.
- Versión del método y sus plantillas: `.claude/ciclico.json`. Para actualizar: `/ciclico:actualizar-metodo` y después `/ciclico:actualizar-proyecto`.
