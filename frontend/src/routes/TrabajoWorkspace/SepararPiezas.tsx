import { useState } from "react";
import type { Pieza } from "../../api/piezasYgrupos";
import { useElegirChapa } from "../../hooks/useGrupos";
import ConDisenioAlCostado from "../../components/Disenio/ConDisenioAlCostado";
import PiezaNombrada from "../../components/PiezaNombrada";
import Mensaje from "../../components/Mensaje/Mensaje";
import { falla, type QueMostrar } from "../../components/Mensaje/contenido";
import ElegirChapa from "./ElegirChapa";
import { mostrarMedidas } from "./importes";
import { tildar } from "./seleccion";

/** Las piezas que van en otro material: se tildan, con el diseño al costado, y se les elige la chapa (A31). */
export default function SepararPiezas({
  trabajoId,
  piezas,
  alTerminar,
}: {
  trabajoId: number;
  /** Las que se cortan. */
  piezas: Pieza[];
  alTerminar: () => void;
}) {
  const separar = useElegirChapa(trabajoId);
  const [tildadas, setTildadas] = useState<Set<number>>(new Set());
  const [ancla, setAncla] = useState<number | null>(null);
  const [error, setError] = useState<QueMostrar | null>(null);
  const ids = piezas.map((p) => p.id);
  const todas = tildadas.size === piezas.length;

  async function alElegir(formatoId: number) {
    setError(null);
    try {
      await separar.mutateAsync({ formatoId, piezaIds: [...tildadas] });
      alTerminar();
    } catch (e) {
      setError(falla(e, "No se pudieron separar las piezas."));
    }
  }

  return (
    <div className="border border-line rounded p-4 mb-4">
      <div className="flex justify-between items-center gap-4 mb-2">
        <h3 className="font-medium">Separar piezas en otro material</h3>
        <button type="button" className="text-sm underline" onClick={alTerminar}>
          Cancelar
        </button>
      </div>
      <p className="text-sm text-ink/70 mb-3">
        1. Tildá las que van aparte (shift-click para un rango). 2. Elegí su chapa. Lo que ya estaba anidado hay que
        volver a anidarlo.
      </p>
      {error && <Mensaje variante="error" que={error} trabajoId={trabajoId} />}
      <ConDisenioAlCostado trabajoId={trabajoId}>
        <p className={`text-sm mb-2 ${todas ? "text-conflict" : "text-ink/60"}`}>
          {todas
            ? "Están todas tildadas: para eso usá «Cambiar chapa»."
            : `${tildadas.size} de ${piezas.length} tildadas`}
        </p>
        <ul className="text-sm border border-line rounded divide-y divide-line max-h-80 overflow-y-auto mb-4">
          {piezas.map((pieza) => (
            <li key={pieza.id}>
              <label className="flex items-center gap-2 py-1 px-2 cursor-pointer hover:bg-line/30">
                <input
                  type="checkbox"
                  checked={tildadas.has(pieza.id)}
                  onChange={(e) => {
                    const conShift = (e.nativeEvent as MouseEvent).shiftKey;
                    const tildada = e.target.checked;
                    setTildadas((previas) => tildar(previas, ids, ancla, pieza.id, tildada, conShift));
                    setAncla(pieza.id);
                  }}
                />
                <PiezaNombrada pieza={pieza} trabajoId={trabajoId} />
                <span className="font-mono text-ink/60">{mostrarMedidas(pieza.ancho_mm, pieza.alto_mm)}</span>
              </label>
            </li>
          ))}
        </ul>
        <ElegirChapa
          actual={null}
          textoBoton={`Separar ${tildadas.size || ""} en esta chapa`}
          guardando={separar.isPending}
          impedido={tildadas.size === 0 || todas}
          alElegir={(formatoId) => void alElegir(formatoId)}
        />
      </ConDisenioAlCostado>
    </div>
  );
}
