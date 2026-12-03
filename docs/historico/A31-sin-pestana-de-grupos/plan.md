# A31 — Sacar la pestaña Grupos: plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:subagent-driven-development o superpowers:executing-plans, tarea por tarea. Enzo valida cada paso antes de seguir al siguiente.

**Goal:** Que el recorrido sea Piezas → Anidado → Chapas: la chapa se elige en Anidado y separar piezas en otro material es la excepción.

**Architecture:** `GrupoDeCorte` sigue en la base, sin migración. Tres pedidos nuevos del servidor arman y desarman los grupos en una sola transacción; Anidado los usa y la pestaña Grupos se borra.

**Tech Stack:** FastAPI + SQLAlchemy (pytest); React + TanStack Query (vitest).

**Spec:** `docs/historico/A31-sin-pestana-de-grupos/diseno.md`

## Global Constraints

- Rama `feat/sin-pestana-de-grupos`; commits solo con el ok de Enzo, sin `Co-Authored-By`.
- Sin migración de base. Textos en castellano rioplatense.
- Pruebas: desde `backend/`, `python -m pytest --basetemp=local/pytest-tmp` con `CARTELERIA_DATOS` en D:; desde `frontend/`, `npm test` y `npm run build`.
- No tocar la base real ni un servidor que Enzo tenga levantado.

## Review Focus

- Pedido con una pieza de otro trabajo o descartada: 400 y no cambia nada (tarea 1).
- Separar **todas** las piezas que se cortan: 400 (tarea 1).
- Anidado en curso en un grupo tocado: 409 y no se mueve ninguna (tarea 1).
- Trabajo viejo con grupo sin chapa o sin piezas: panel usable, con «Elegir chapa» / «Quitar» (tarea 3).
- Dirección vieja `/trabajos/N/grupos`: lleva a Anidado (tarea 4).

---

### Task 1: El servidor arma y desarma los grupos

**Files:** Create `backend/app/api/rutas_chapas.py`, `backend/tests/api/test_rutas_chapas.py`; Modify `backend/app/api/app.py` (`_ROUTERS`), `rutas_trabajos.py` (`actualizar_grupo`, orden de `listar_grupos` por `orden, id`), `esquemas_trabajos.py`.

**Interfaces — Produces:**
- `POST /trabajos/{trabajo_id}/chapa` `{formato_id: int, pieza_ids?: list[int]}` → 201 `GrupoDeCorteLeer`. Sin `pieza_ids`: todas las que se cortan y no tienen grupo. Con `pieza_ids`: esas, vengan de donde vengan. Grupo nuevo con `orden` = máximo + 1.
- `POST /grupos/{grupo_id}/sumar-sin-chapa` → `GrupoDeCorteLeer`.
- `POST /grupos/{grupo_id}/juntar` → `GrupoDeCorteLeer` (el primero): mueve las piezas al primer grupo y borra este.
- `nombre_automatico(formato: Formato) -> str`: `"{material.nombre} {material.espesor}".strip()[:120]`.

- [ ] Pruebas que fallan (fixture `cliente` como en `test_rutas_trabajos.py`):
  - `test_elegir_la_chapa_crea_el_grupo_con_todas`: nombre `"Chapa negra cal. 20"`, todas las no descartadas con ese `grupo_id`, la descartada sigue en `None`.
  - `test_separar_mueve_solo_las_pedidas`.
  - `test_separar_todas_se_rechaza` (400), `test_pieza_ajena_descartada_o_lista_vacia_se_rechaza` (400), `test_sin_nada_para_asignar_se_rechaza` (400); en los tres, grupos y piezas iguales que antes.
  - `test_no_se_toca_un_grupo_que_esta_anidando` (409, para las tres rutas).
  - `test_sumar_las_que_no_tienen_chapa`.
  - `test_juntar_devuelve_las_piezas_al_primero_y_borra_el_grupo`; `test_el_primero_no_se_junta` (400).
  - `test_cambiar_la_chapa_renombra_solo_el_nombre_automatico`: un grupo «Frente» conserva su nombre.
- [ ] Correrlas y verlas fallar.
- [ ] Implementar; usar `rechazar_si_hay_anidado_en_curso` antes de mover, y un solo `commit` por pedido.
- [ ] Toda la batería del servidor en verde.
- [ ] Commit: `feat(grupos): el servidor arma los grupos al elegir la chapa`

### Task 2: Inicio y mensajes sin «Grupos»

**Files:** Modify `backend/app/pasos.py`, `api/rutas_inicio.py`, `api/esquemas_inicio.py`, `anidado_que_cuenta.py:64`, `api/rutas_nesting.py:154`; `frontend/src/api/inicio.ts`, `components/Tarjeta/TarjetaTrabajo.tsx`, `formato.ts`; tests `test_pasos.py`, `test_rutas_inicio.py`, `formato.test.ts`.

**Interfaces — Produces:** `Pasos(piezas, anidado, frase, destino)` sin `grupos`; `Destino = "piezas" | "anidado" | "chapas"`; `pasos: Record<"piezas" | "anidado", EstadoPaso>`.

- [ ] Pruebas primero: sin grupos → frase `"Falta elegir la chapa"`, destino `"anidado"`; con 3 sin grupo → `"3 piezas no tienen chapa"` (1: `"1 pieza no tiene chapa"`), destino `"anidado"`, aunque lo demás esté anidado. Adaptar las existentes. Borrado de trabajo: el texto ya no dice «sus grupos».
- [ ] Correr y ver fallar; implementar.
- [ ] Mensajes: `"Este grupo no tiene chapa: elegila en la pestaña Anidado."` y `"El grupo «{nombre}» todavía no tiene chapa: elegila en la pestaña Anidado."`
- [ ] Baterías en verde. Commit: `feat(inicio): dos pasos, y falta elegir la chapa`

### Task 3: Anidado elige la chapa y separa piezas

**Files:** Create en `frontend/src/routes/TrabajoWorkspace/`: `ElegirChapa.tsx`, `SepararPiezas.tsx`, `seleccion.ts`, `seleccion.test.ts`; Modify `AnidadoTab.tsx`, `api/piezasYgrupos.ts`, `hooks/useGrupos.ts`.

**Interfaces — Consumes:** las rutas de la tarea 1. **Produces:**
- `useElegirChapa(trabajoId)` (`{formatoId, piezaIds?}`), `useSumarSinChapa(trabajoId)`, `useJuntar(trabajoId)`, `useQuitarGrupo(trabajoId)`; todas refrescan `grupos` y `piezas`.
- `<ElegirChapa actual={number|null} textoBoton guardando alElegir(formatoId) alCancelar? />`: la `ListaDeFormatos unaSola` de hoy en `GruposTab`.
- `<SepararPiezas trabajoId alTerminar />`: lista con `PiezaNombrada`, medidas, shift-click y `ElegirChapa`.
- `tildar(previas: Set<number>, ids: number[], ancla: number|null, id: number, tildada: boolean, conShift: boolean): Set<number>` (la lógica de `alTildarPieza`).

- [ ] `seleccion.test.ts`: rango hacia abajo y hacia arriba, destildar en rango, shift sin ancla tilda una sola. Ver fallar; implementar.
- [ ] `AnidadoTab` va envuelto en `ConDisenioAlCostado`.
  - Sin grupos y con piezas: «Elegí la chapa para las N piezas» + «Usar esta chapa». Sin piezas: «Primero cargá el dibujo en Piezas».
  - Cada panel: «Chapa: …», «Cambiar chapa» (PATCH de hoy), «Quitar» si no tiene piezas, «Volver a juntar» si no es el primero (con `confirm`).
  - Debajo: «¿Parte va en otro material? Separar piezas»; no se puede confirmar con todas tildadas; si algún grupo tocado tiene anidado, avisa que hay que volver a anidar.
  - Piezas sin grupo con grupos existentes: «N piezas no tienen chapa» + «Sumarlas a {nombre del primero}».
- [ ] `npm test` y `npm run build` en verde. Commit: `feat(anidado): elegir la chapa y separar piezas`

### Task 4: Sacar la pestaña Grupos

**Files:** Delete `GruposTab.tsx`, `movimientosDeGrupo.ts` y su prueba; Modify `App.tsx` (`grupos` → `<Navigate to="../anidado" replace />`), `WorkspaceLayout.tsx`, `ResumenAnidado.tsx:47-49` (sacar el enlace «Cambiar la chapa»; texto `"Elegí la chapa arriba"`), `PiezasTab.tsx:302,336` (los textos que nombran Grupos), `hooks/useGrupos.ts` y `api/piezasYgrupos.ts` (borrar `useCrearGrupo`, `useAsignarPiezaAGrupo`, `crearGrupo`, `asignarPiezaAGrupo`).

- [ ] Hacer los cambios; buscar «Grupos» en `frontend/src` y que no quede ningún texto a la vista.
- [ ] `npm test` y `npm run build` en verde. Commit: `feat(trabajo): se saca la pestaña Grupos`

### Task 5: Recorrido real y documentos

**Files:** Modify `docs/guias/GUIA-DEL-USUARIO.html` (líneas ~235, 289, 347, 423, 461), `README.md`, `docs/BITACORA` o equivalente vigente.

- [ ] Recorrido en una copia aislada (`CARTELERIA_DATOS` en D:, puertos libres): cargar dibujo → elegir chapa → anidar → separar → anidar los dos → Chapas, DXF y PDF → volver a juntar; recargar el dibujo y sumar las sueltas; abrir un trabajo con grupos hechos antes.
- [ ] Actualizar la guía y el estado. Commit: `docs: A31, sin pestaña Grupos`
