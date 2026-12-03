# A31 — Sacar la pestaña Grupos

**Estado:** en `main` desde el 2026-12-03 (PR #44, CI en verde); instalador rearmado el mismo día, sin llevar a las computadoras. El diseño al costado se ve solo al separar piezas.

## 1. Qué se quiere y por qué

El cliente quiere eliminar el paso de Grupos: crear un grupo, tildar piezas, moverlas
y elegirle la chapa. Casi todos sus trabajos van en una sola chapa; a veces hay dos
materiales. Lo normal tiene que ser **elegir la chapa y anidar**; separar piezas es la
excepción.

**No se busca:** cambiar el anidado, Chapas, el DXF ni el PDF; sacar los grupos de la
base; asignar materiales solo (por color o capa del dibujo).

## 2. Maneras de hacerlo

| Manera | A favor | En contra |
|---|---|---|
| **1. Todo en Anidado (elegida)** | Saca el paso también con dos materiales | Más pantalla nueva |
| 2. La chapa se elige en Piezas | Usa la lista que ya está | Carga Piezas y separa la chapa de sus ajustes de corte |
| 3. Grupos escondido tras un enlace | Cambio mínimo | Con dos materiales vuelve el paso que no se quiere |

## 3. Cómo queda

El recorrido es **Piezas → Anidado → Chapas**.

**Trabajo sin chapa elegida** — Anidado muestra:

    Elegí la chapa para las 42 piezas
    [ lista de chapas del catálogo, una sola ]   [ Usar esta chapa ]

**Con chapa** — el panel de siempre (Anidar, opciones, ajustes de corte, historial), más:

    Chapa: Chapa negra cal. 22 — 1220 × 2440     [ Cambiar chapa ]
    ¿Parte va en otro material?                  [ Separar piezas ]

**Separar piezas:** se abre ahí mismo la lista de piezas del trabajo, con el diseño al
costado, selección con shift como la de hoy; se tildan, se elige la chapa y aparece un
segundo panel. No se puede tildar todas (para eso está «Cambiar chapa»). Si el anidado
anterior queda viejo, se dice antes de confirmar.

**Volver a juntar:** cada panel que no es el primero tiene «Volver a juntar»: sus piezas
vuelven al primero y el panel se borra con sus anidados (pide confirmación).

**Piezas sin chapa** (se volvió a cargar el dibujo, se restauró una descartada): Anidado
avisa «3 piezas no tienen chapa» con un botón para sumarlas al primer panel. No se suman
solas.

**Inicio:** la tarjeta pasa de tres pasos a dos (Piezas y Anidado). «Falta armar los
grupos» pasa a «Falta elegir la chapa» y lleva a Anidado.

## 4. Decisiones técnicas (propuestas por mí)

- **El grupo sigue existiendo en la base**, lo arma el servidor. Sin migración.
- Un pedido nuevo al servidor hace en un solo paso: crear el grupo con su chapa y
  asignarle las piezas (todas las que no tienen, o las tildadas). Así no queda a medias.
  Se rechaza si hay un anidado en curso en algún grupo tocado.
- El grupo se llama como el material de la chapa; cambia con ella si el nombre era el
  automático. Los grupos ya creados a mano conservan su nombre.
- Se borran la pestaña Grupos y su «↶ Deshacer»; la dirección `/grupos` lleva a Anidado.
- Los mensajes que dicen «pestaña Grupos» pasan a decir «Anidado».
- Trabajos ya cargados: sus grupos aparecen como paneles. Uno sin chapa muestra
  «Elegir chapa»; uno sin piezas se puede quitar.
- Se actualiza la guía del usuario.

## 5. Queda fuera

Rearmar el instalador y actualizar las 4 computadoras: cuando Enzo lo pida.
