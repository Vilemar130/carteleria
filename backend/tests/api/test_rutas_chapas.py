"""Elegir la chapa y separar piezas sin armar grupos a mano (A31, `docs/historico/A31-sin-pestana-de-grupos/`)."""
from __future__ import annotations

from decimal import Decimal

import pytest
from sqlalchemy.orm import Session

from app.modelos.trabajo import EjecucionNesting, Pieza

from .test_rutas_trabajos import _crear_trabajo, cliente  # noqa: F401 — `cliente` es la fixture


def _formato(cliente, nombre="Chapa negra", espesor="cal. 20") -> int:
    material = cliente.post("/materiales", json={"nombre": nombre, "espesor": espesor}).json()
    return cliente.post(
        f"/materiales/{material['id']}/formatos", json={"ancho_mm": "1220", "alto_mm": "2440"}
    ).json()["id"]


def _piezas(cliente, trabajo_id: int, cuantas: int, *, descartada=False) -> list[int]:
    with Session(cliente.motor) as sesion:
        nuevas = [
            Pieza(
                trabajo_id=trabajo_id, id_origen=f"P{i}", ancho_mm=Decimal(100), alto_mm=Decimal(100),
                contorno_mm=[[0, 0], [100, 0], [100, 100], [0, 100]], descartada=descartada,
            )
            for i in range(cuantas)
        ]
        sesion.add_all(nuevas)
        sesion.commit()
        return [p.id for p in nuevas]


def _grupos(cliente, trabajo_id: int) -> list[dict]:
    return cliente.get(f"/trabajos/{trabajo_id}/grupos").json()


def _grupo_de(cliente, trabajo_id: int) -> dict[int, int | None]:
    return {p["id"]: p["grupo_id"] for p in cliente.get(f"/trabajos/{trabajo_id}/piezas").json()}


def _elegir(cliente, trabajo_id: int, formato_id: int, pieza_ids=None):
    cuerpo = {"formato_id": formato_id}
    if pieza_ids is not None:
        cuerpo["pieza_ids"] = pieza_ids
    return cliente.post(f"/trabajos/{trabajo_id}/chapa", json=cuerpo)


def _anidando(cliente, grupo_id: int) -> None:
    with Session(cliente.motor) as sesion:
        sesion.add(EjecucionNesting(grupo_id=grupo_id, motor="rectpack", estado="corriendo"))
        sesion.commit()


@pytest.fixture
def trabajo(cliente):
    """Un trabajo con tres piezas que se cortan y una chapa en el catálogo: (id, piezas, formato)."""
    trabajo_id = _crear_trabajo(cliente)["id"]
    return trabajo_id, _piezas(cliente, trabajo_id, 3), _formato(cliente)


def test_elegir_la_chapa_crea_el_grupo_con_todas(cliente, trabajo):
    trabajo_id, piezas, formato = trabajo
    descartada = _piezas(cliente, trabajo_id, 1, descartada=True)[0]

    respuesta = _elegir(cliente, trabajo_id, formato)

    assert respuesta.status_code == 201, respuesta.text
    grupo = respuesta.json()
    assert (grupo["nombre"], grupo["formato_id"]) == ("Chapa negra cal. 20", formato)
    assert _grupo_de(cliente, trabajo_id) == {**{p: grupo["id"] for p in piezas}, descartada: None}


def test_separar_mueve_solo_las_pedidas(cliente, trabajo):
    trabajo_id, piezas, formato = trabajo
    primero = _elegir(cliente, trabajo_id, formato).json()["id"]

    segundo = _elegir(cliente, trabajo_id, _formato(cliente, "Acrílico", "3 mm"), [piezas[2]]).json()

    assert segundo["orden"] > _grupos(cliente, trabajo_id)[0]["orden"]
    assert _grupo_de(cliente, trabajo_id) == {piezas[0]: primero, piezas[1]: primero, piezas[2]: segundo["id"]}


@pytest.mark.parametrize("caso", ["todas", "ajena", "descartada", "ninguna", "inexistente"])
def test_un_pedido_que_no_sirve_no_cambia_nada(cliente, trabajo, caso):
    trabajo_id, piezas, formato = trabajo
    _elegir(cliente, trabajo_id, formato)
    ajena = _piezas(cliente, _crear_trabajo(cliente, "Otro")["id"], 1)[0]
    descartada = _piezas(cliente, trabajo_id, 1, descartada=True)[0]
    pedidas = {
        "todas": piezas,
        "ajena": [piezas[0], ajena],
        "descartada": [piezas[0], descartada],
        "ninguna": [],
        "inexistente": [999999],
    }[caso]
    antes = (_grupos(cliente, trabajo_id), _grupo_de(cliente, trabajo_id))

    assert _elegir(cliente, trabajo_id, formato, pedidas).status_code == 400
    assert (_grupos(cliente, trabajo_id), _grupo_de(cliente, trabajo_id)) == antes


def test_sin_nada_para_asignar_se_rechaza(cliente, trabajo):
    trabajo_id, _, formato = trabajo
    _elegir(cliente, trabajo_id, formato)

    assert _elegir(cliente, trabajo_id, formato).status_code == 400
    assert len(_grupos(cliente, trabajo_id)) == 1


def test_no_se_separa_de_un_grupo_que_esta_anidando(cliente, trabajo):
    trabajo_id, piezas, formato = trabajo
    primero = _elegir(cliente, trabajo_id, formato).json()["id"]
    _anidando(cliente, primero)

    assert _elegir(cliente, trabajo_id, formato, [piezas[0]]).status_code == 409
    assert _grupo_de(cliente, trabajo_id) == {p: primero for p in piezas}


def test_sumar_las_que_no_tienen_chapa(cliente, trabajo):
    trabajo_id, piezas, formato = trabajo
    primero = _elegir(cliente, trabajo_id, formato).json()["id"]
    nuevas = _piezas(cliente, trabajo_id, 2)

    respuesta = cliente.post(f"/grupos/{primero}/sumar-sin-chapa")

    assert respuesta.status_code == 200, respuesta.text
    assert _grupo_de(cliente, trabajo_id) == {p: primero for p in piezas + nuevas}


def test_no_se_suma_a_un_grupo_que_esta_anidando(cliente, trabajo):
    trabajo_id, _, formato = trabajo
    primero = _elegir(cliente, trabajo_id, formato).json()["id"]
    nueva = _piezas(cliente, trabajo_id, 1)[0]
    _anidando(cliente, primero)

    assert cliente.post(f"/grupos/{primero}/sumar-sin-chapa").status_code == 409
    assert _grupo_de(cliente, trabajo_id)[nueva] is None


def test_juntar_devuelve_las_piezas_al_primero_y_borra_el_grupo(cliente, trabajo):
    trabajo_id, piezas, formato = trabajo
    primero = _elegir(cliente, trabajo_id, formato).json()["id"]
    segundo = _elegir(cliente, trabajo_id, formato, [piezas[0]]).json()["id"]

    respuesta = cliente.post(f"/grupos/{segundo}/juntar")

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["id"] == primero
    assert [g["id"] for g in _grupos(cliente, trabajo_id)] == [primero]
    assert _grupo_de(cliente, trabajo_id) == {p: primero for p in piezas}


def test_el_primero_no_se_junta(cliente, trabajo):
    trabajo_id, _, formato = trabajo
    primero = _elegir(cliente, trabajo_id, formato).json()["id"]

    assert cliente.post(f"/grupos/{primero}/juntar").status_code == 400
    assert len(_grupos(cliente, trabajo_id)) == 1


@pytest.mark.parametrize("cual", [0, 1])
def test_no_se_junta_si_alguno_de_los_dos_esta_anidando(cliente, trabajo, cual):
    trabajo_id, piezas, formato = trabajo
    ids = [
        _elegir(cliente, trabajo_id, formato).json()["id"],
        _elegir(cliente, trabajo_id, formato, [piezas[0]]).json()["id"],
    ]
    _anidando(cliente, ids[cual])

    assert cliente.post(f"/grupos/{ids[1]}/juntar").status_code == 409
    assert len(_grupos(cliente, trabajo_id)) == 2


def test_cambiar_la_chapa_renombra_solo_el_nombre_automatico(cliente, trabajo):
    trabajo_id, _, formato = trabajo
    otro = _formato(cliente, "Acrílico", "3 mm")
    automatico = _elegir(cliente, trabajo_id, formato).json()["id"]
    a_mano = cliente.post(f"/trabajos/{trabajo_id}/grupos", json={"nombre": "Frente", "formato_id": formato}).json()["id"]

    assert cliente.patch(f"/grupos/{automatico}", json={"formato_id": otro}).json()["nombre"] == "Acrílico 3 mm"
    assert cliente.patch(f"/grupos/{a_mano}", json={"formato_id": otro}).json()["nombre"] == "Frente"
