"""Caracterización del horario (Parte E.3): partición de equivalencia y valores límite."""

from datetime import timedelta

import pytest

from tests.caracterizacion.conftest import dia_laborable, solicitud

FUERA = "Fuera del horario de consulta"
CADA_15 = "Las citas empiezan cada 15 minutos"


@pytest.mark.parametrize(
    ("hora", "minuto", "estado", "detalle"),
    [
        # Partición de equivalencia: un representante por clase
        (7, 0, 422, FUERA),  # antes de la apertura
        (12, 0, 201, None),  # dentro del horario, múltiplo de 15
        (20, 0, 422, FUERA),  # después del último inicio permitido
        (10, 10, 422, CADA_15),  # minuto que no es múltiplo de 15
        # Valores límite de la apertura (08:00), con paso de 15 min
        (7, 45, 422, FUERA),
        (8, 0, 201, None),
        (8, 15, 201, None),
        # Valores límite del último inicio (19:30), con paso de 15 min
        (19, 15, 201, None),
        (19, 30, 201, None),
        (19, 45, 422, FUERA),
    ],
    ids=[
        "EP antes 07:00",
        "EP dentro 12:00",
        "EP despues 20:00",
        "EP minuto 10:10",
        "BVA 07:45",
        "BVA 08:00",
        "BVA 08:15",
        "BVA 19:15",
        "BVA 19:30",
        "BVA 19:45",
    ],
)
def test_hora_de_inicio(cliente, hora, minuto, estado, detalle):
    inicio = dia_laborable(hora=hora, minuto=minuto)

    r = cliente.post("/citas", json=solicitud(inicio=inicio.isoformat()))

    assert r.status_code == estado
    if detalle is not None:
        assert r.json() == {"detail": detalle}


def test_sabado_devuelve_422(cliente, buzon_sms):
    d = dia_laborable(dias_vista=14)
    sabado = d + timedelta(days=5 - d.weekday())

    r = cliente.post("/citas", json=solicitud(inicio=sabado.isoformat()))

    assert r.status_code == 422
    assert r.json() == {"detail": "La consulta no abre en fin de semana"}
    assert buzon_sms.mensajes() == []


def test_cardiologia_a_las_19_30_termina_despues_del_cierre(cliente):
    # PREGUNTA INCÓMODA, fijada tal cual: 19:30 es un inicio válido, pero cardiología
    # dura 45 minutos y la cita termina a las 20:15, después del cierre. La API la acepta.
    inicio = dia_laborable(hora=19, minuto=30)

    cita = solicitud(especialidad="cardiologia", inicio=inicio.isoformat())

    r = cliente.post("/citas", json=cita)

    assert r.status_code == 201
    assert r.json()["fin"] == inicio.replace(hour=20, minute=15).isoformat()
