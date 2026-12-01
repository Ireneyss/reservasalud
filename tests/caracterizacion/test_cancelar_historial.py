"""Caracterización de DELETE /citas/{id}, del historial y de /especialidades (Parte E.4)."""

from tests.caracterizacion.conftest import dia_laborable, solicitud


def test_cancelar_con_antelacion_devuelve_204_y_envia_sms(cliente, buzon_sms):
    inicio = dia_laborable(hora=10)
    cita = cliente.post("/citas", json=solicitud(inicio=inicio.isoformat())).json()

    r = cliente.delete(f"/citas/{cita['id']}")

    assert r.status_code == 204
    sms = buzon_sms.mensajes()
    assert len(sms) == 2  # confirmación y cancelación
    assert sms[1]["asunto"] == "Cita cancelada"
    assert sms[1]["texto"] == (
        "ReservaSalud: se ha cancelado su cita de dermatologia del "
        + inicio.strftime("%d/%m/%Y")
        + " a las 10:00. Ref. 1"
    )


def test_cancelar_dos_veces_devuelve_409(cliente):
    cita = cliente.post("/citas", json=solicitud()).json()
    cliente.delete(f"/citas/{cita['id']}")

    r = cliente.delete(f"/citas/{cita['id']}")

    assert r.status_code == 409
    assert r.json() == {"detail": "La cita ya estaba cancelada"}


def test_cancelar_una_cita_inexistente_devuelve_404(cliente):
    r = cliente.delete("/citas/9999")

    assert r.status_code == 404
    assert r.json() == {"detail": "La cita no existe"}


def test_una_cita_cancelada_libera_el_hueco(cliente):
    inicio = dia_laborable(hora=11).isoformat()
    primera = cliente.post("/citas", json=solicitud(inicio=inicio)).json()
    cliente.delete(f"/citas/{primera['id']}")

    r = cliente.post("/citas", json=solicitud(paciente="Paciente Prueba Dos", inicio=inicio))

    assert r.status_code == 201
    # el mismo profesional vuelve a estar libre
    assert r.json()["profesional"] == "Dr. Pablo Santos"


def test_historial_ordenado_por_fecha_y_con_estado(cliente):
    tarde = dia_laborable(dias_vista=9, hora=16)
    pronto = dia_laborable(dias_vista=8, hora=9)
    c1 = cliente.post("/citas", json=solicitud(inicio=tarde.isoformat())).json()
    c2 = cliente.post("/citas", json=solicitud(inicio=pronto.isoformat())).json()
    cliente.delete(f"/citas/{c1['id']}")

    r = cliente.get("/pacientes/+34600111222/citas")

    assert r.status_code == 200
    estados = [(c["id"], c["estado"]) for c in r.json()]
    assert estados == [(c2["id"], "activa"), (c1["id"], "cancelada")]
    assert [c["inicio"] for c in r.json()] == sorted(c["inicio"] for c in r.json())


def test_paciente_sin_citas_recibe_lista_vacia(cliente):
    r = cliente.get("/pacientes/600999999/citas")

    assert r.status_code == 200
    assert r.json() == []


def test_especialidades_devuelve_las_tres_con_su_duracion(cliente):
    r = cliente.get("/especialidades")

    assert r.status_code == 200
    assert r.json() == [
        {"especialidad": "cardiologia", "duracion_min": 45},
        {"especialidad": "dermatologia", "duracion_min": 30},
        {"especialidad": "medicina_general", "duracion_min": 30},
    ]
