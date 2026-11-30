# Bitácora del Lab 2 · ReservaSalud

Una entrada por sesión: qué hice, qué medí, qué me bloqueó y cómo lo resolví.
Las cifras que pide la guía se copian aquí; el anexo de evidencias las referencia.

## Sesión 1 (Partes 0 a C)

### Parte 0 — Preparar el equipo

Salida de las comprobaciones (evidencia E1):

~~~
Python 3.12.3
git version 2.43.0
Docker version 29.9.3, build 5457199
Docker Compose version v5.7.0
GNU Make 4.3
oralab-26ai   container-registry.oracle.com/database/free:latest   Up (healthy)
~~~

Docker no está instalado dentro de Ubuntu: uso el Docker Desktop de Windows con la integración WSL activada. Lo comprobé con `docker info --format '{{.OperatingSystem}}'` (responde «Docker Desktop») y viendo que Ubuntu sigue viendo el contenedor oralab-26ai de Bases de Datos. Si hubiera instalado Docker Engine en Ubuntu, ese motor ocultaría el de Docker Desktop y perdería el contenedor de Oracle.

✎ **¿Qué versión de Docker Compose tengo y por qué la guía pide la 2.x o posterior?**
Tengo la v5.7.0. La guía exige la 2.x o superior porque la v1 era el antiguo `docker-compose` (con guion), un programa aparte escrito en Python que ya está retirado. Desde la v2, Compose es un plugin de Docker (`docker compose`, con espacio) y admite opciones que usa este proyecto, como `--wait` en `make servicios`, que espera a que PostgreSQL esté «healthy» antes de seguir, y las condiciones `depends_on: condition: service_healthy` del `compose.yaml`.

### Parte A — ReservaSalud en GitHub

- Repositorio público: https://github.com/Ireneyss/reservasalud, con sus 15 commits y la etiqueta `lab2-inicio`.
- Cada cambio ha entrado por Issue → rama → PR → *Squash and merge*: plantilla de PR (#2), Dependabot (#4) y declaración de IA con las primeras evidencias (#5).
- Ruleset `main protegida` activo: sin borrado, sin force push y PR obligatorio (todavía con 0 aprobaciones, como *soft gate*).
- E2: el push directo a `main` lo rechaza GitHub con `GH013: Repository rule violations found … Changes must be made through a pull request` y código de salida 1. E2b: la API devuelve el ruleset con `"enforcement":"active"`.
- Dependabot activado con los cuatro interruptores (Dependency graph, alerts, security updates y grouped security updates). No he mirado todavía la pestaña Security, como pide la guía.

✎ **¿Qué diferencia hay, en la nota, entre copiar una función de una IA y dejar que un agente haga mis commits? ¿Por qué la política los distingue?**
Copiar una función de una IA no me cuesta nada si la ejecuto en mi entorno y la entiendo: puntúa con normalidad. Dejar que un agente haga los commits tiene un descuento fijo del 35 % de la nota o 3 puntos, lo que sea mayor, aunque entienda el trabajo. La diferencia es que copiar código es algo normal en la profesión (se reutiliza de la documentación, de foros o de asistentes) y lo que importa es saber ejecutarlo y explicarlo, mientras que el commit es la prueba de autoría: cada commit es una decisión mía con su evidencia. Si lo hace un agente, ya no se puede demostrar que el trabajo es mío. Además, toda la nota pasa por el control de autoría, así que delegar sin entender hunde la nota aunque no deje rastro.

### Parte B — Ponerlo en marcha

`make entorno` creó `.venv` con las dependencias y `make arrancar` levantó tres contenedores: `postgres` (healthy), `mailpit` (healthy) y `citas-api`.

**Qué me bloqueó y cómo lo resolví:** la guía dice que la API está en `localhost:8000` y Mailpit en `localhost:8025`, pero el `compose.yaml` publica los puertos estándar más 10000 para no chocar con Oracle ni con otros laboratorios: API en http://localhost:18000/docs, Mailpit en http://localhost:18025 y PostgreSQL en el 15432. Lo vi en la columna PORTS de `docker compose ps` y en el propio `compose.yaml`. Además, `gh repo view --web` no abrió el navegador (`xdg-open … not found`) porque Ubuntu en WSL no tiene un navegador configurado; abrí la URL a mano.

Reservas de prueba (datos ficticios):

- Cardiología el 09/12/2026 a las 10:00 → Dra. Lucía Ferrer, de 10:00 a 10:45 (Ref. 1). Al repetirla a la misma hora se asignó al Dr. Andrés Molina (Ref. 2), porque la primera ya estaba ocupada.
- Dermatología el 09/12/2026 a las 10:00 → Dr. Pablo Santos, de 10:00 a 10:30 (Ref. 3). El historial de 600111333 la devuelve.
- E3: cardiología el 10/12/2026 a las 11:00 → Dra. Lucía Ferrer, fin 11:45 (Ref. 4), con su historial y el SMS leído de la API de Mailpit (`/api/v1/messages`).
- Cada reserva genera un «SMS» en Mailpit dirigido a `<teléfono>@sms.reservasalud.test`.

✎ **Reglas de negocio de `reservar` y `cancelar` (en el orden en que las comprueba el código)**

`reservar` (POST /citas, 201 si todo va bien):

| # | Regla | HTTP | Mensaje |
|---|---|---|---|
| 0 | Falta un campo del JSON (lo valida Pydantic antes del servicio) | 422 | `Field required` |
| 1 | Especialidad: cardiologia, dermatologia o medicina_general | 422 | Especialidad desconocida |
| 2 | Paciente y teléfono no vacíos | 422 | Faltan datos del paciente |
| 3 | Teléfono sin espacios, `+` opcional, solo dígitos y al menos 9 | 422 | Teléfono no válido |
| 4 | Fecha ISO válida | 422 | Fecha no válida |
| 5 | No se reserva en el pasado | 422 | No se puede reservar en el pasado |
| 6 | Solo de lunes a viernes | 422 | La consulta no abre en fin de semana |
| 7 | Inicio en minuto múltiplo de 15 y segundo 0 | 422 | Las citas empiezan cada 15 minutos |
| 8 | Inicio entre 08:00 y 19:30, ambas incluidas | 422 | Fuera del horario de consulta |
| 9 | Duración: cardiología 45 min, el resto 30 | — | (calcula el fin) |
| 10 | Se asigna el primer profesional libre de la especialidad a esa hora | 409 | No hay profesionales libres |
| 11 | Al reservar se envía el SMS «Cita confirmada» | — | — |

`cancelar` (DELETE /citas/{id}, 204 si todo va bien):

| # | Regla | HTTP | Mensaje |
|---|---|---|---|
| 1 | La cita existe | 404 | La cita no existe |
| 2 | No estaba ya cancelada | 409 | La cita ya estaba cancelada |
| 3 | No ha pasado | 409 | La cita ya ha pasado |
| 4 | Se cancela con al menos 24 h de antelación | 409 | Solo se puede cancelar con 24 horas de antelación |
| 5 | Al cancelar se envía el SMS «Cita cancelada» | — | — |

Lo comprobé provocando los rechazos con `curl`: especialidad inventada, teléfono corto, fecha pasada, sábado, minuto 10, 07:45 y 19:45 (422 con su mensaje) y cancelar la cita 9999 (404).

Cosas que parecen errores y que **no** corrijo ahora (las fijarán las pruebas de caracterización y se corregirán aparte, con su Issue):

1. Solapes: un profesional se considera libre si no tiene otra cita que empiece exactamente a la misma hora (`inicio = :i`). Una cardiología a las 10:00 dura hasta las 10:45, pero se acepta otra a las 10:15 con la misma doctora.
2. Se puede reservar cardiología a las 19:30, que termina a las 20:15, después del cierre.
3. `historial()` construye el SQL con un f-string (`WHERE telefono = '{tel}'`): inyección SQL, como la del Lab 1.

### Mapa de componentes al reservar una cita (B.4)

~~~
navegador / curl ──HTTP──▶ main.py ──▶ ServicioCitas ──🔴 SQL (create_engine)──▶ PostgreSQL
                                            │
                                            ├──🔴 SMTP (smtplib.SMTP)──▶ Mailpit (pasarela de SMS)
                                            │
                                            └──🔴 datetime.now()──▶ reloj del sistema
~~~

En rojo (🔴), las flechas que salen de `ServicioCitas` hacia algo que no es Python puro.

✎ **¿Cuántas flechas rojas me han salido? ¿Qué significa eso para probar `reservar` sin arrancar Docker?**
Me han salido 3: la base de datos, el servidor SMTP y el reloj. Significa que hoy no puedo probar `reservar` sin Docker: la clase crea ella misma el `create_engine` y el `smtplib.SMTP`, y lee la hora con `datetime.now()`, así que no puedo darle una base de datos en memoria, un SMS falso ni una hora fija. Cada prueba necesita PostgreSQL y Mailpit arrancados, es más lenta y depende del día en que se ejecute. Es el síntoma del Tema 4 (§4.8.1): una clase que crea sus propias dependencias no se puede probar aislada. En la Parte G cada flecha roja se convertirá en un puerto con su adaptador, y en las pruebas usaré dobles.

## Sesión 2 (Partes D a F)

## Sesión 3 (Partes G y H)

## Sesión 4 (Partes I y J)
