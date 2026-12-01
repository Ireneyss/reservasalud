"""Caracterización de POST /citas (Parte E.2): fija lo que citas-api hace HOY."""

import pytest

from tests.caracterizacion.conftest import dia_laborable, solicitud


def test_cardiologia_dura_45_minutos(cliente):
    inicio = dia_laborable(hora=9)

    cita = solicitud(especialidad="cardiologia", inicio=inicio.isoformat())

    r = cliente.post("/citas", json=cita)

    assert r.status_code == 201
    assert r.json()["fin"] == inicio.replace(minute=45).isoformat()
    assert r.json()["profesional"] == "Dra. Lucía Ferrer"


def test_hora_ocupada_asigna_el_siguiente_profesional(cliente):
    inicio = dia_laborable(hora=10).isoformat()

    r1 = cliente.post("/citas", json=solicitud(inicio=inicio))
    r2 = cliente.post("/citas", json=solicitud(paciente="Paciente Prueba Dos", inicio=inicio))

    assert (r1.status_code, r2.status_code) == (201, 201)
    assert r1.json()["profesional"] == "Dr. Pablo Santos"
    assert r2.json()["profesional"] == "Dra. Elena Vidal"


def test_todos_los_profesionales_ocupados_devuelve_409_sin_sms(cliente, buzon_sms):
    inicio = dia_laborable(hora=11).isoformat()
    cliente.post("/citas", json=solicitud(inicio=inicio))
    cliente.post("/citas", json=solicitud(paciente="Paciente Prueba Dos", inicio=inicio))

    r = cliente.post("/citas", json=solicitud(paciente="Paciente Prueba Tres", inicio=inicio))

    assert r.status_code == 409
    assert r.json() == {"detail": "No hay profesionales libres"}
    assert len(buzon_sms.mensajes()) == 2  # solo los SMS de las dos primeras reservas


def test_telefono_con_espacios_se_normaliza(cliente, buzon_sms):
    r = cliente.post("/citas", json=solicitud(telefono="600 111 333"))

    assert r.status_code == 201
    assert buzon_sms.mensajes()[0]["para"] == "600111333@sms.reservasalud.test"


def test_texto_exacto_del_sms_de_confirmacion(cliente, buzon_sms):
    inicio = dia_laborable(hora=12, minuto=15)

    cliente.post("/citas", json=solicitud(inicio=inicio.isoformat()))

    sms = buzon_sms.mensajes()
    assert len(sms) == 1
    assert sms[0]["asunto"] == "Cita confirmada"
    assert sms[0]["texto"] == (
        "ReservaSalud: cita de dermatologia el "
        + inicio.strftime("%d/%m/%Y")
        + " a las 12:15 con Dr. Pablo Santos. Ref. 1"
    )


@pytest.mark.parametrize(
    ("cambios", "detalle"),
    [
        ({"especialidad": "traumatologia"}, "Especialidad desconocida"),
        ({"paciente": ""}, "Faltan datos del paciente"),
        ({"telefono": "6001"}, "Teléfono no válido"),
        ({"telefono": "600-111-222"}, "Teléfono no válido"),
        ({"inicio": "mañana a las diez"}, "Fecha no válida"),
        ({"inicio": "2020-01-13T10:00:00"}, "No se puede reservar en el pasado"),
    ],
    ids=[
        "especialidad desconocida",
        "paciente vacio",
        "telefono corto",
        "telefono con guiones",
        "fecha ilegible",
        "fecha pasada",
    ],
)
def test_datos_no_validos_devuelven_422_sin_sms(cliente, buzon_sms, cambios, detalle):
    r = cliente.post("/citas", json=solicitud(**cambios))

    assert r.status_code == 422
    assert r.json() == {"detail": detalle}
    assert buzon_sms.mensajes() == []


def test_cardiologia_a_las_10_00_y_a_las_10_15_van_a_la_misma_profesional(cliente):
    # COMPORTAMIENTO SOSPECHOSO, fijado tal cual (ver Issue «Solape de citas de cardiología»):
    # la cita de las 10:00 dura hasta las 10:45, pero el servicio solo comprueba si el
    # profesional tiene otra cita que EMPIECE a la misma hora. Por eso la de las 10:15 se
    # asigna también a la Dra. Lucía Ferrer y la doctora queda con dos pacientes a la vez.
    # No se corrige en este laboratorio: primero se caracteriza y se refactoriza.
    r1 = cliente.post(
        "/citas",
        json=solicitud(especialidad="cardiologia", inicio=dia_laborable(hora=10).isoformat()),
    )
    r2 = cliente.post(
        "/citas",
        json=solicitud(
            paciente="Paciente Prueba Dos",
            especialidad="cardiologia",
            inicio=dia_laborable(hora=10, minuto=15).isoformat(),
        ),
    )

    assert (r1.status_code, r2.status_code) == (201, 201)
    assert r1.json()["profesional"] == "Dra. Lucía Ferrer"
    assert r2.json()["profesional"] == "Dra. Lucía Ferrer"
