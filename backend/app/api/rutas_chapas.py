"""Elegir la chapa y separar piezas sin armar grupos a mano
(A31, `docs/historico/A31-sin-pestana-de-grupos/`).

El grupo de corte sigue en la base; acá se arma y se desarma solo. Cada pedido
guarda una única vez, así no queda una parte de las piezas movida y otra no.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..modelos.trabajo import GrupoDeCorte, Pieza, Trabajo
from .anidado_en_curso import rechazar_si_hay_anidado_en_curso
from .dependencias import obtener_sesion
from .esquemas_trabajos import ElegirChapa, GrupoDeCorteLeer
from .rutas_catalogo import _formato_o_404
from .rutas_trabajos import _grupo_o_404, _trabajo_o_404, nombre_automatico

router = APIRouter(tags=["trabajos"])


def _rechazar(mensaje: str) -> HTTPException:
    return HTTPException(status.HTTP_400_BAD_REQUEST, mensaje)


def _en_orden(trabajo: Trabajo) -> list[GrupoDeCorte]:
    return sorted(trabajo.grupos, key=lambda g: (g.orden, g.id))


def _a_cortar(trabajo: Trabajo) -> list[Pieza]:
    return [p for p in trabajo.piezas if not p.descartada]


def _las_pedidas(trabajo: Trabajo, pieza_ids: list[int] | None) -> list[Pieza]:
    """Las piezas que van a la chapa nueva. Sin `pieza_ids`, las que se cortan y no tienen."""
    a_cortar = {p.id: p for p in _a_cortar(trabajo)}
    if pieza_ids is None:
        sueltas = [p for p in a_cortar.values() if p.grupo_id is None]
        if not sueltas:
            raise _rechazar("No hay piezas sin chapa: volvé a cargar la pestaña.")
        return sueltas
    pedidas = set(pieza_ids)
    if not pedidas:
        raise _rechazar("Tildá al menos una pieza.")
    if not pedidas <= a_cortar.keys():
        raise _rechazar("Alguna de las piezas ya no se corta en este trabajo: volvé a cargar la pestaña.")
    if trabajo.grupos and pedidas == a_cortar.keys():
        raise _rechazar("Para llevar todas las piezas a otra chapa, usá «Cambiar chapa».")
    return [a_cortar[pieza_id] for pieza_id in pedidas]


@router.post(
    "/trabajos/{trabajo_id}/chapa", response_model=GrupoDeCorteLeer, status_code=status.HTTP_201_CREATED
)
def elegir_chapa(trabajo_id: int, datos: ElegirChapa, sesion: Session = Depends(obtener_sesion)) -> GrupoDeCorte:
    trabajo = _trabajo_o_404(sesion, trabajo_id)
    formato = _formato_o_404(sesion, datos.formato_id)
    piezas = _las_pedidas(trabajo, datos.pieza_ids)
    de_donde_salen = {p.grupo_id for p in piezas} - {None}
    if de_donde_salen:
        rechazar_si_hay_anidado_en_curso(sesion, GrupoDeCorte.id.in_(de_donde_salen), "separar piezas")
    grupo = GrupoDeCorte(
        nombre=nombre_automatico(formato),
        formato_id=formato.id,
        orden=max((g.orden for g in trabajo.grupos), default=-1) + 1,
    )
    trabajo.grupos.append(grupo)
    for pieza in piezas:
        pieza.grupo = grupo
    sesion.commit()
    return grupo


@router.post("/grupos/{grupo_id}/sumar-sin-chapa", response_model=GrupoDeCorteLeer)
def sumar_sin_chapa(grupo_id: int, sesion: Session = Depends(obtener_sesion)) -> GrupoDeCorte:
    grupo = _grupo_o_404(sesion, grupo_id)
    rechazar_si_hay_anidado_en_curso(sesion, GrupoDeCorte.id == grupo_id, "sumarle piezas")
    for pieza in _las_pedidas(grupo.trabajo, None):
        pieza.grupo = grupo
    sesion.commit()
    return grupo


@router.post("/grupos/{grupo_id}/juntar", response_model=GrupoDeCorteLeer)
def juntar(grupo_id: int, sesion: Session = Depends(obtener_sesion)) -> GrupoDeCorte:
    """Las piezas vuelven al primer grupo y este se borra, con sus anidados."""
    grupo = _grupo_o_404(sesion, grupo_id)
    primero = _en_orden(grupo.trabajo)[0]
    if primero.id == grupo.id:
        raise _rechazar("Esta es la chapa principal: las otras se juntan con ella.")
    rechazar_si_hay_anidado_en_curso(
        sesion, GrupoDeCorte.id.in_([grupo.id, primero.id]), "volver a juntar las piezas"
    )
    for pieza in list(grupo.piezas):
        pieza.grupo = primero
    sesion.delete(grupo)
    sesion.commit()
    return primero
