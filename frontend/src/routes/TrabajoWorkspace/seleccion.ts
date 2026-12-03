/** Cómo queda lo tildado después de un clic. Con shift, el mismo estado va a
 * todo el rango entre el ancla y la pieza, en el orden en que están listadas
 * (`ids`), que puede no ser el de los números. */
export function tildar(
  previas: Set<number>,
  ids: number[],
  ancla: number | null,
  id: number,
  tildada: boolean,
  conShift: boolean,
): Set<number> {
  const nuevas = new Set(previas);
  const desde = conShift && ancla !== null ? ids.indexOf(ancla) : -1;
  const hasta = ids.indexOf(id);
  const rango =
    desde !== -1 && hasta !== -1 ? ids.slice(Math.min(desde, hasta), Math.max(desde, hasta) + 1) : [id];
  for (const cada of rango) {
    if (tildada) nuevas.add(cada);
    else nuevas.delete(cada);
  }
  return nuevas;
}
