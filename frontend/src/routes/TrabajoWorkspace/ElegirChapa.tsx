import { useState } from "react";
import { useTodosLosFormatos } from "../../hooks/useCatalogo";
import ListaDeFormatos from "../../components/ListaDeFormatos/ListaDeFormatos";
import { chapaDelGrupo } from "./chapaDelGrupo";

/** Elegir una sola chapa del catálogo (A26), para un grupo o para las piezas que se separan (A31). */
export default function ElegirChapa({
  actual,
  textoBoton,
  guardando,
  impedido = false,
  alElegir,
  alCancelar,
}: {
  actual: number | null;
  textoBoton: string;
  guardando: boolean;
  /** Falta algo de afuera de esta lista (por ejemplo, tildar piezas). */
  impedido?: boolean;
  alElegir: (formatoId: number) => void;
  alCancelar?: () => void;
}) {
  const { formatos, materiales, cargando, error: errorCatalogo } = useTodosLosFormatos();
  const [elegida, setElegida] = useState<number | null>(actual);

  return (
    <div>
      {/* Arriba de la lista: el catálogo es largo y abajo no se ve. */}
      <div className="flex flex-wrap items-center gap-3 text-sm mb-3">
        <span>
          Elegida: <strong>{elegida === null ? "ninguna" : chapaDelGrupo(elegida, formatos, materiales)}</strong>
        </span>
        <button
          type="button"
          className="bg-cut text-negro rounded px-3 py-1 disabled:opacity-50"
          disabled={impedido || elegida === null || elegida === actual || guardando}
          onClick={() => elegida !== null && alElegir(elegida)}
        >
          {guardando ? "Guardando…" : textoBoton}
        </button>
        {alCancelar && (
          <button type="button" className="underline" onClick={alCancelar}>
            Cancelar
          </button>
        )}
        {actual !== null && elegida !== null && elegida !== actual && (
          <span className="text-ink/60">Si ya estaba anidado, hay que volver a anidar.</span>
        )}
      </div>
      {cargando && <p className="text-sm mb-3">Cargando materiales y chapas…</p>}
      {!cargando && !errorCatalogo && formatos.length === 0 && (
        <p className="text-sm mb-3">No hay chapas en el catálogo: cargalas en Materiales.</p>
      )}
      {!cargando && formatos.length > 0 && (
        <ListaDeFormatos
          formatos={formatos}
          materiales={materiales}
          tildados={elegida === null ? [] : [elegida]}
          alCambiar={(ids) => setElegida(ids[0] ?? null)}
          deshabilitada={guardando}
          unaSola
        />
      )}
    </div>
  );
}
