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

### Parte C — Diagnóstico: medir el punto de partida

#### C.1 — Primer análisis en SonarQube Cloud (evidencia E4)

Proyecto `Ireneyss_reservasalud`, organización `ireneyss`, análisis automático activado y código nuevo definido como *Previous version*. Valores de la rama `main`:

| Medida (dónde está) | Valor | Qué me dice |
|---|---|---|
| Lines of Code (Overview) | 431 | Es un servicio pequeño: 216 líneas en `src/citas_api`, 125 en `scripts` y 80 en `tests`. |
| Maintainability rating y número de issues (Overview) | A (`sqale_rating` = 1.0) · 25 issues en total | Según Sonar, la mantenibilidad es buena. De los 25 issues, 18 son de fiabilidad y están en los scripts de Bash de `scripts/`, no en el código de la API. |
| Technical Debt (Measures → Maintainability) | 36 min (`sqale_index`) | Arreglar todos los *code smells* costaría poco más de media hora. |
| Technical Debt Ratio (Measures → Maintainability) | 0,3 % (`sqale_debt_ratio`) | Muy por debajo del 5 % que marca el límite de la A. |
| Security issues y Security Hotspots (Overview) | 7 vulnerabilidades · Security rating E · 0 hotspots | Lo grave está en seguridad: la inyección SQL del historial, contraseñas en el código, SMTP sin TLS y el Dockerfile. |
| Duplications (Overview) | 0,0 % | No hay código copiado y pegado. |

El análisis muestra «2 analysis warnings» y *Coverage* sin datos: todavía no hay pipeline que ejecute las pruebas y suba la cobertura.

#### C.2 — Ruff y la complejidad ciclomática

`ruff check src` solo encuentra un problema: B904 en la línea 79 de `servicio_citas.py` (un `raise` dentro de un `except` sin `from err`). Que el linter esté casi limpio no significa que el código sea bueno: Ruff mira reglas locales y no ve que una clase hable con tres sistemas externos.

Complejidad con `--select C901` y umbral 1: `crear_tablas` 3, `reservar` 13, `cancelar` 5 y `historial` 2.

✎ **Mi cálculo de V(G) para `cancelar`, el valor de Ruff para `reservar` y el umbral que propongo**

1. Pregunta: ¿cuántos caminos independientes tiene `cancelar` y cuántas pruebas necesita como mínimo?
2. Datos: el código de `cancelar` tiene 4 `if`: `fila is None` (404), `fila.estado != "activa"` (409, ya cancelada), `fila.inicio < datetime.now()` (409, ya ha pasado) y `fila.inicio - datetime.now() < timedelta(hours=24)` (409, menos de 24 h). No hay `for`, `while` ni `except`; los `raise` y el `with` no son decisiones.
3. Fórmula: V(G) = P + 1.
4. Sustitución: V(G) = 4 + 1 = **5**.
5. Comprobación: coincide con Ruff (`cancelar is too complex (5 > 1)`).
6. Interpretación: `cancelar` necesita al menos 5 pruebas. Sin controlar el reloj solo puedo escribir 3 de forma fiable: la cita que no existe (404), la cancelación correcta y la cita ya cancelada, usando una fecha muy lejana (por ejemplo, en 2030), lo que es un apaño que caducará. Las otras 2 dependen de `datetime.now()`: «ya ha pasado» no se puede preparar por la API, porque `reservar` no deja crear citas en el pasado, y «menos de 24 h» depende de la hora a la que se ejecute la prueba.

Ruff da a `reservar` una V(G) de **13**: 12 decisiones (9 `if` de validación, el `except`, el `for` de profesionales, el `if ocupado == 0` y el `if elegido is None`) más 1.

Para el código nuevo propongo un umbral de **V(G) ≤ 10** por función: es el umbral original de McCabe, el que Ruff usa por defecto y el que recomienda NIST. Con él, `reservar` ya lo incumple, y se puede comprobar de forma automática en el pipeline.

#### C.3 — Hotspots y bus factor (evidencia E5)

| Archivo | Cambios (commits) | Suma de V(G) de sus funciones | Cambios × V(G) |
|---|---|---|---|
| `src/citas_api/servicio_citas.py` | 10 | 1 + 3 + 13 + 5 + 2 = 24 | 240 |
| `src/citas_api/main.py` | 3 | 5 funciones × 1 = 5 | 15 |

`git shortlog` de `servicio_citas.py`: Marta Ruiz 8 commits, Óscar Lema 2.

✎ **¿Qué archivo es el hotspot y por cuánto? ¿Qué porcentaje de sus cambios hizo una sola persona y qué riesgo supone? ¿Cuántos de los 15 mensajes siguen Conventional Commits?**
El hotspot es `servicio_citas.py`: 240 frente a 15, es decir, 16 veces más que `main.py`. Es a la vez el archivo que más cambia y el más complejo. Marta Ruiz hizo 8 de sus 10 cambios, el **80 %**: el bus factor es prácticamente 1. Si ella deja el equipo, nadie conoce a fondo el archivo más delicado, y eso explica el «nadie se atreve a tocarlo» del comentario de cabecera. Solo **4 de los 15** mensajes siguen Conventional Commits (`chore:`, `feat(dominio):`, `docs:` y `fix:`), un 27 %. El resto («hotfix horario hasta 19:30», «wip justificantes», «arreglo cancelar: 24h y SMS»…) no dice qué tipo de cambio es, así que el historial ayuda poco a entender qué se rompió y cuándo.

#### C.4 — Ratio de deuda técnica

✎ **Cálculo completo**

1. Pregunta: ¿qué proporción del coste de escribir citas-api habría que invertir para eliminar su deuda técnica, y qué calificación le corresponde?
2. Datos: L = 431 líneas; D = 36 min; c = 30 min/línea.
3. Fórmula: Ratio = D / (c × L).
4. Sustitución: Ratio = 36 min / (30 min/línea × 431 líneas) = 36 / 12 930 = 0,0028 = **0,28 % ≈ 0,3 %**.
5. Comprobación: coincide, redondeado, con el `sqale_debt_ratio` de la E4 (0,3). Está entre 0 % (sin deuda) y 100 % (tan caro como reescribirlo), muy cerca de 0.
6. Interpretación: como el ratio es menor del 5 %, la calificación de mantenibilidad es **A**.

**¿Refleja la calificación el miedo del equipo a tocar este código?** No. La A solo suma *code smells* locales, y en el C.2 y el C.3 he visto lo que no mide: `reservar` tiene V(G) 13, una sola clase depende de la base de datos, del SMTP y del reloj, el 80 % de los cambios del hotspot son de una persona y hay una inyección SQL. Un código pequeño y mal diseñado puede sacar una A. Por eso el plan de ACS tiene que combinar varias métricas (GQM) en lugar de fiarse solo del ratio.

#### C.5 — La vulnerabilidad del historial

Con la API arrancada, la petición normal `curl -s "localhost:18000/pacientes/600111333/citas"` devuelve solo la cita de ese paciente (Ref. 3). La misma petición con una condición siempre verdadera inyectada en el teléfono devuelve **las 4 citas de todos los pacientes**: el teléfono se concatena dentro del SQL con un f-string (`WHERE telefono = '{tel}'`). Probado solo contra mi API local y con datos ficticios.

He creado un **borrador de aviso de seguridad privado** en GitHub («Inyección SQL en el historial de pacientes», paquete citas-api, versiones `<= 0.9.0`, CWE-89), sin publicarlo y sin pedir CVE. No la he corregido todavía: en la Parte E escribiré primero la prueba que la demuestra en rojo.

✎ **¿Qué severidad le he asignado y por qué? ¿De cuánto tiempo dispongo para corregirla? ¿La detectó SonarQube en C.1, y cómo la clasificó?**
Con CVSS 3.1 (`AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N`) sale **7,5, alta**: se explota por red, es fácil, no requiere usuario ni interacción del paciente y la confidencialidad es total. Pero en el plan la trato como **crítica** por el contexto: son datos de salud, categoría especial del art. 9 del RGPD, la API no tiene autenticación y basta una URL para leer las citas de todos los pacientes; una fuga real obligaría a notificar a la AEPD en 72 horas. Según el plan de ReservaSalud (crítica 48 h, alta 7 días), dispongo de **48 horas** para corregirla. SonarQube sí la detectó en el C.1: la regla `pythonsecurity:S3649`, «SQL Injection via HTTP request in ServicioCitas.historial()», en la línea 179, clasificada como **vulnerabilidad** de seguridad por su análisis de flujo de datos (sigue el parámetro desde la petición HTTP hasta la consulta). Es la que deja la Security rating en E. Ruff, en cambio, no la vio.

## Sesión 2 (Partes D a F)

### Parte D — Plan de ACS v0.1 y ADR-0001

- `docs/quality/PLAN-ACS.md` pasa a la versión 0.1 con las secciones del Lab 2: alcance y línea base de la Parte C, requisitos RC-1 a RC-6, normativa (RGPD, NIS2/CRA y AI Act), RACI, Definition of Done, inicio de la pirámide de pruebas, gates G0 a G6 con sus cinco elementos, plazos de seguridad, métricas, riesgos y revisión. Los nombres de G4 a G6, los plazos (crítica 48 h, alta 7 días, media 30 días) y el SLO de referencia los comprobé con el Tema 3 (págs. 83 y 154 a 156). No copié los umbrales del plan v3.2: cada uno sale de mi línea base.
- `docs/adr/0001-arquitectura-hexagonal.md`: decisión de refactorizar a puertos y adaptadores, con cinco opciones (hexagonal, capas clásicas sin inversión de dependencias, solo pruebas de extremo a extremo, reescribir y no hacer nada) y un indicador para saber si me equivoqué.
- El plan entró por el PR #9, revisado por Liria18 con Conventional Comments (`praise:`, `question:`, `suggestion (non-blocking):` y `nitpick:`). Atendí sus tres observaciones en el commit `b2e6d64`: el umbral de 1 s de RC-3 no tenía línea base y ahora se fijará con la medición de la Parte G; añadí dos métricas DORA para el Lab 5; y aclaré dónde se registra un break-glass. Le respondí en el PR antes de fusionar.
- Qué me bloqueó: al copiar la ADR desde la carpeta de Windows, Git la registró como ejecutable (`mode 100755`); lo corregí con `chmod 644` en el mismo PR.

### Parte E — Pruebas de caracterización

Suite de caracterización: 33 casos en verde (evidencia E6), 32 de comportamiento actual (PR #12) más la prueba de seguridad (PR #13).

- `test_reservar.py`: duración de cardiología, asignación del siguiente profesional, 409 cuando todos están ocupados, normalización del teléfono, texto exacto del SMS, seis entradas no válidas con `pytest.mark.parametrize` (sin SMS) y el solape de cardiología a las 10:00 y a las 10:15.
- `test_horario.py`: partición de equivalencia y valores límite del horario, el sábado y la cita de cardiología de las 19:30.
- `test_cancelar_historial.py`: cancelación con SMS, cancelar dos veces, cita inexistente, hueco liberado, historial ordenado con su estado, paciente sin citas y `/especialidades`.

✎ **Partición de equivalencia de la hora de inicio**

| Clase de equivalencia de la hora de inicio | ¿Válida o no válida? | Representante elegido |
|---|---|---|
| Antes de la apertura | No válida (422, «Fuera del horario de consulta») | 07:00 |
| Dentro del horario, en múltiplos de 15 minutos | Válida (201) | 12:00 |
| Después del último inicio permitido | No válida (422, «Fuera del horario de consulta») | 20:00 |
| Minuto que no es múltiplo de 15 | No válida (422, «Las citas empiezan cada 15 minutos») | 10:10 |
| Sábado o domingo | No válida (422, «La consulta no abre en fin de semana») | el sábado de dentro de dos semanas a las 10:00 |

✎ **Valores límite**

| Límite | Valor justo debajo | Valor en el límite | Valor justo encima |
|---|---|---|---|
| Apertura (08:00), con paso de 15 min | 07:45 → 422 | 08:00 → 201 | 08:15 → 201 |
| Último inicio (19:30), con paso de 15 min | 19:15 → 201 | 19:30 → 201 | 19:45 → 422 |

Los dos límites son inclusivos porque el código rechaza con `inicio.time() < time(8, 0)` y `inicio.time() > time(19, 30)`: 08:00 y 19:30 no cumplen ninguna de las dos condiciones. El orden de las comprobaciones también importa: un 10:10 recibe el mensaje de los 15 minutos y no el del horario, porque esa regla se comprueba antes.

**La pregunta incómoda:** una cita de cardiología a las 19:30 termina a las 20:15, después del cierre, y la API la acepta (201). La fijé tal cual con un comentario en la prueba y abrí el Issue #11.

**El solape:** una cardiología a las 10:00 dura hasta las 10:45, pero otra a las 10:15 se asigna también a la Dra. Lucía Ferrer, porque el servicio solo comprueba si el profesional tiene otra cita que empiece exactamente a la misma hora. En una clínica no es lo esperable: la doctora tendría dos pacientes a la vez. Lo fijé en la prueba con un comentario y abrí el Issue #10. No lo corrijo en este laboratorio: primero se caracteriza y se refactoriza; mezclar refactorizar y corregir rompería ese orden.

**La regla de las 24 horas:** no he escrito su prueba. Para que una cita esté a menos de 24 horas tiene que empezar mañana, pero mañana puede ser sábado o pueden ser ya las 20:00, así que la prueba pasaría o fallaría según el día y la hora en que se ejecute: sería no determinista. Tampoco se puede probar «la cita ya ha pasado», porque `reservar` no deja crear citas en el pasado. Son los dos caminos de `cancelar` que dependen de `datetime.now()`; en la Parte G se podrán probar a cualquier hora inyectando un reloj.

**La inyección SQL, de rojo a verde (PR #13):**

1. Escribí `test_historial_no_es_vulnerable_a_inyeccion_sql`, que reproduce el ataque del C.5 y exige una lista vacía. Con el código original falló: la API devolvió la cita de otro paciente (evidencia E7a, código de salida 1).
2. Corregí `historial()`: la consulta pasa a ser un texto fijo con el parámetro con nombre `:t` y el teléfono viaja aparte (`{"t": tel}`), como en el resto de consultas del archivo.
3. La prueba pasó (E7b) y la suite completa siguió en verde, 33 casos (E6): cambié un comportamiento a propósito, y solo ese.
4. Rellené la tabla «Findings addressed» del PR, y en el aviso de seguridad privado GHSA-j2xh-x236-54f7 indiqué la versión corregida (1.0.0) y lo cerré, sin publicarlo y sin CVE.

**Qué me bloqueó:** `ruff format --check` marca `servicio_citas.py` por líneas antiguas del equipo fundador que no siguen el formato de Ruff (los diccionarios del `INSERT` y los textos de los SMS). No las reformateé en el PR de la corrección para no mezclar un cambio de estilo con un arreglo de seguridad; se resolverá con `pre-commit` en la Parte I. Además, el análisis automático de SonarQube Cloud no analiza los PR, solo `main`, así que el veredicto de G2 en cada PR llegará con el pipeline de la Parte I.


**Verificación independiente en SonarQube Cloud:** tras fusionar la corrección, el análisis automático no se relanzó solo (seguía en el análisis de `e2f8b68`). Lo desactivé y volví a activar en Administration → Analysis Method, y analizó `main` en `cdc5fac`. Resultado: `pythonsecurity:S3649` abiertas 0 y vulnerabilidades 6 (antes 7). La Security rating sigue en E porque las vulnerabilidades más graves que quedan son las contraseñas escritas en el código (`compose.yaml` y la URL por defecto de `servicio_citas.py`), no la inyección. Los dos avisos del análisis (versión de Python y `sonar.tests` sin configurar) se resolverán con `sonar-project.properties` en la Parte I.

### Parte F — Revisión estructural y revisión entre compañeros

**F.1 a F.3.** La revisión estructural del servicio heredado, la revisión hecha por una IA (evidencia E8) y su auditoría (10 comentarios correctos, 4 discutibles y 1 alucinación) están en `docs/revision-estructural.md`.

**F.4 · Revisar el trabajo de mi compañero (Liria18).** Revisé sus dos PR con Conventional Comments:
- **PR #9 (plan de ACS v0.1):** un `praise` (la línea base de §1 y §12 sale de mediciones reales), una `question` (de dónde sale el umbral de 50 ms de RC-3 y si se confirmaría con `scripts/medir_suites.sh`), una `suggestion` (añadir las métricas DORA a §12) y un `nitpick` (dónde y en qué plazo se registra un break-glass). Los atendió todos en un commit y lo aprobé.
- **PR #13 (caracterización):** un `praise` (los valores límite 07:45/08:00/08:15 y 19:15/19:30/19:45), una `question` (por qué la prueba del historial con espacios solo comprobaba `len(...) == 1` y no la respuesta completa), una `suggestion` (que la prueba del 404 al cancelar fijara también que no cambia nada) y un `thought` (fijar el solape de las 10:15 con su Issue en vez de corregirlo). Reforzó las dos pruebas y lo aprobé.

## Sesión 3 (Partes G y H)

### Parte G — Refactorizar a puertos y adaptadores

**Cómo lo hice.** Seguí la forma de Feathers: pasos pequeños, un commit por paso y la caracterización en verde después de cada uno (PR #22, evidencia E9).

| Paso | Commit | Comprobación |
|---|---|---|
| G.2 Dominio: errores, modelos y puertos | `refactor(dominio): …` | `import citas_api.dominio.puertos` |
| G.3 Casos de uso | `refactor(aplicacion): …` | importa |
| G.4 Adaptadores | `refactor(adaptadores): …` | importan |
| G.5 Raíz de composición y nuevo `main.py` | `refactor(api): …` | 33 passed con `servicio_citas.py` todavía en el repositorio |
| G.6 Retirar el servicio heredado | `refactor: retirar ServicioCitas …` | 33 passed sin `servicio_citas.py`, Ruff limpio |

**Qué me bloqueó y cómo lo resolví:** me salté el paso G.4 (ejecuté dos veces el del G.3) y, al llegar al G.5, las 33 pruebas fallaron con `ModuleNotFoundError: No module named 'citas_api.adaptadores'`; el commit se hizo igualmente porque las órdenes no estaban encadenadas. Como la rama no estaba subida, deshice ese commit con `git reset HEAD~1` (sin perder los archivos), hice el G.4 y repetí el G.5. Desde entonces encadeno las órdenes con `&&` para que el commit solo se haga si las pruebas pasan.

✎ **¿Qué tres «flechas rojas» del mapa de la Parte B se han convertido en puertos? ¿Por qué el reloj es un puerto y no una simple llamada a `datetime.now()`?**
Las tres flechas que salían de `ServicioCitas` hacia algo que no era Python puro: la base de datos (`create_engine`) es ahora el puerto `RepositorioCitas`, cumplido por `RepositorioCitasSQL`; el SMTP (`smtplib.SMTP`) es el puerto `Notificador`, cumplido por `NotificadorSMTP`; y el reloj (`datetime.now()`) es el puerto `Reloj`, cumplido por `RelojSistema`. El reloj es un puerto porque «la hora actual» es una dependencia externa igual que la base de datos: cambia cada vez que se ejecuta el código. Si el caso de uso llamara a `datetime.now()` directamente, las reglas que dependen de la hora (no reservar en el pasado, cancelar con 24 horas de antelación) solo se podrían probar el día y la hora adecuados. Con el puerto, la prueba le pasa un `RelojFijo` con el instante que quiere, y la regla de las 24 horas, que en la Parte E no pude probar, ahora se prueba con valores límite: 24 h y 1 min (se permite), 24 h exactas (se permite, porque la regla usa `<`) y 23 h 59 min (se rechaza).

**Pruebas unitarias con dobles (G.7, PR «test: pruebas unitarias con dobles»).** 20 pruebas en `tests/unit/` que no usan Docker: `RepositorioEnMemoria` es un *fake* (un diccionario que se comporta como la base de datos), `NotificadorEspia` es un *spy* (guarda los SMS que se habrían enviado) y `RelojFijo` es un *stub* (devuelve siempre la misma hora). Siguen la escuela clásica o de Detroit: comprueban resultados con un fake con estado, no la secuencia de llamadas; el spy es la excepción, porque el SMS es un efecto hacia fuera. `test_api.py` monta la aplicación con `crear_app(Dependencias(...))` y comprueba que los errores de negocio se traducen a 404, 409 y 422. La evidencia E10b demuestra que pasan con PostgreSQL y Mailpit parados.

✎ **Mis valores medidos, el cálculo completo y la respuesta del paso 6 (G.8, evidencia E10a)**

Medición: cinco ejecuciones de cada suite con `scripts/medir_suites.sh`. Caracterización: 33 pruebas, media 3,035 s, **92,0 ms por prueba**. Unitarias: 20 pruebas, media 0,047 s, **2,3 ms por prueba**.

1. Pregunta: cuando citas-api tenga 400 pruebas, ¿cuánto tardará la suite si todas fueran como las de caracterización y cuánto si el 90 % fueran unitarias?
2. Datos: tc = 92,0 ms; tu = 2,3 ms; N = 400 pruebas; f = 0,9.
3. Fórmulas: T_todas = N × tc; T_pirámide = f × N × tu + (1 − f) × N × tc.
4. Sustitución:
   - T_todas = 400 × 92,0 ms = 36 800 ms = **36,8 s**.
   - T_pirámide = 0,9 × 400 × 2,3 ms + 0,1 × 400 × 92,0 ms = 360 × 2,3 + 40 × 92,0 = 828 ms + 3 680 ms = 4 508 ms ≈ **4,5 s**.
   - Cociente = 36,8 / 4,508 ≈ **8,2**: la pirámide es unas 8 veces más rápida.
5. Comprobación de sentido: el cociente está entre 1 y tc / tu = 92,0 / 2,3 = 40, como debe ser. Si f fuera 0, las dos fórmulas darían 36,8 s; si f fuera 1, la suite tardaría 400 × 2,3 ms = 0,92 s. En 30 ejecuciones diarias, la pirámide ahorraría (36,8 − 4,5) × 30 ≈ 969 s, unos 16 minutos por persona y día.
6. Interpretación y decisión: por tanto, merece la pena que la mayoría de las pruebas nuevas sean unitarias y que la caracterización quede como red de seguridad. En el plan (RC-3) dejé el umbral de tiempo pendiente de esta medición; con ella lo fijo en **≤ 5 ms por prueba unitaria de media y sin Docker**, y la suite actual lo cumple (2,3 ms). Y sí, la prueba de las 24 horas es ahora determinista: usa `RelojFijo`, no la hora real, y en las cinco ejecuciones dio el mismo resultado (20 passed las cinco veces).


### Parte H — La arquitectura como prueba

**Contratos (H.1).** Añadí a `pyproject.toml` los tres contratos de import-linter: las capas `api > adaptadores > aplicacion > dominio`, que el dominio no importe frameworks ni infraestructura (fastapi, starlette, pydantic, sqlalchemy, psycopg, smtplib, httpx) y que los casos de uso no importen tecnología. `lint-imports` termina con `Contracts: 3 kept, 0 broken` (evidencia E11b). La línea `include_external_packages = true` es necesaria: sin ella, import-linter no ve los paquetes externos y se niega a evaluar los contratos «forbidden».

**Prueba de fuego (H.2).** Añadí a propósito `import smtplib` y `from sqlalchemy import text` al principio de `dominio/modelos.py`. `lint-imports` terminó con código 1 y dos contratos rotos (evidencia E11a): el del dominio (`citas_api.dominio.modelos -> smtplib (l.3)` y `-> sqlalchemy (l.4)`) y el de los casos de uso, con la cadena completa: `citas_api.aplicacion.citas -> citas_api.dominio.modelos (l.5)` y `citas_api.dominio.modelos -> smtplib (l.3)`. Después deshice el cambio con `git restore`.

✎ **¿Por qué se rompe también el contrato de los casos de uso si no he tocado `aplicacion/`? ¿Qué me dice eso sobre las dependencias transitivas?**
Porque `aplicacion/citas.py` importa `dominio.modelos` (para `Cita`, `validar_solicitud` y `comprobar_cancelable`), y `modelos` pasó a importar `smtplib` y `sqlalchemy`. Al cargar los casos de uso se cargan también esas dos bibliotecas, aunque `citas.py` no las nombre: la dependencia es transitiva. import-linter lo detecta porque analiza el grafo completo de imports, no solo el archivo, y por eso enseña la cadena `aplicacion.citas -> dominio.modelos -> smtplib`. Me dice que mirar solo los imports de un archivo, como se hace en una revisión de un diff, no basta: un módulo hereda las dependencias de todo lo que importa, y una sola línea en el dominio contamina todas las capas que dependen de él. Por eso la regla tiene que comprobarse sobre el grafo y de forma automática.

**ADR-0002 (H.3).** `docs/adr/0002-arquitectura-como-prueba.md`: por qué convertimos la arquitectura en una prueba, las alternativas (revisión manual, una prueba propia con el módulo `ast` y no hacer nada) y el riesgo que aceptamos: que alguien añada excepciones con `ignore_imports` sin justificarlas. Lo controlamos exigiendo PR con aprobación de un code owner y una ADR para cada excepción.

## Sesión 4 (Partes I y J)

### Parte I — Los gates G0 a G3

**G0 · pre-commit (I.1).** Copié `plantillas/pre-commit-config.yaml` a `.pre-commit-config.yaml` e instalé el hook con `pre-commit install`. Desde entonces cada `git commit` pasa por los diez hooks (espacios, fin de archivo, YAML, TOML, marcas de conflicto, archivos grandes, Ruff, formato, Gitleaks e import-linter); se ve en la salida de todos los commits de esta parte. La primera ejecución tardó unos minutos porque descarga cada herramienta en la versión fijada por SHA.

**G2 · SonarQube Cloud desde el pipeline (I.2).** Desactivé Automatic Analysis (Administration → Analysis Method), generé un token nuevo, `reservasalud-ci`, distinto del de ReportAudit para poder revocarlo sin romper el otro proyecto, y lo guardé con `gh secret set SONAR_TOKEN`, sin que apareciera en pantalla. En `sonar-project.properties` puse la organización `ireneyss` y el proyecto `Ireneyss_reservasalud`.

**G1 · pipeline y regla propia de Semgrep (I.3).** Añadí `.semgrep/reservasalud.yml` (regla `sql-construida-con-cadenas`) y `.github/workflows/calidad.yml`, y abrí el PR #26. Tres jobs en verde y «G1 · SCA (Trivy)» en rojo por las cuatro CVE altas de python-multipart 0.0.17 (evidencia E13a, commit `75e211d`).

**La CVE que bloquea G1 (I.4).** `grep -rn "multipart\|Form(\|UploadFile" src/` no encontró ningún uso; `git log -- requirements.in` mostró que entró en `af6ec61` («wip justificantes»), para una funcionalidad aplazada; y `pip show` no mostró ningún paquete que dependa de ella. La eliminé de `requirements.in`, regeneré el lockfile con `pip-compile --strip-extras`, la desinstalé del entorno y las 53 pruebas siguieron en verde. La decisión está en la ADR-0003. Con ese commit (`ff1686d`) los cuatro checks pasaron a verde (evidencia E13b).

**Dependabot no avisó.** Fui a cerrar el PR de Dependabot y no existía. Al consultar la API (`gh api repos/Ireneyss/reservasalud/dependabot/alerts`), respondió con un 403: «Dependabot alerts are disabled for this repository». Las alertas no estaban activadas, aunque creía haberlo hecho en el Paso A.6. Las activé en Settings → Advanced Security (la API pasó a responder `204` y `"enabled": true`), y el SBOM del grafo de dependencias (`gh api …/dependency-graph/sbom`) ya mostraba python-multipart. Pero hasta fusionar el PR #26 no llegó ninguna alerta ni ningún PR de Dependabot. Por eso no hubo PR que cerrar con el enlace a la ADR-0003. Ahora que la dependencia ya no está en main, ya no avisará de ella.

✎ **¿Qué ventaja tiene Trivy en el pipeline frente a Dependabot, y qué ventaja tiene Dependabot frente a Trivy?**
Trivy en el pipeline actúa en el momento del cambio: analiza el lockfile de cada PR y, si encuentra una CVE alta o crítica con corrección, el check queda en rojo y el PR no puede entrar en main. Es un gate que bloquea, no un aviso. Su configuración está versionada en el repositorio y da el mismo resultado para cualquiera. Además no depende de un interruptor de Settings: en mi caso bloqueó la CVE aunque Dependabot estaba desactivado. Su límite es que solo se ejecuta cuando hay un push o un PR. Si mañana se publica una CVE nueva de una dependencia que hoy está limpia, Trivy no se enterará hasta el siguiente PR, y mientras tanto main tendrá una vulnerabilidad conocida sin que nadie lo sepa. Dependabot cubre justo ese hueco: vigila la rama principal de forma continua contra la base de avisos de GitHub, avisa en cuanto se publica una CVE nueva aunque nadie toque el código, y propone él mismo el PR con la versión corregida. A cambio, no bloquea nada (solo avisa y propone), depende de que esté activado en la configuración del repositorio y no se ve en el historial de Git. Como demuestra lo que me pasó, puede estar apagado sin que nadie se dé cuenta. Por eso se complementan: Trivy impide que entre una vulnerabilidad conocida y Dependabot avisa de las que se descubren después. En ningún caso la herramienta decide: Dependabot habría propuesto actualizar python-multipart y yo decidí eliminarla.

**G3 · CODEOWNERS y la regla definitiva de main (I.5).** `.github/CODEOWNERS` asigna todo el repositorio, y en especial `docs/quality/`, `.github/` y `pyproject.toml`, a @Ireneyss y @Liria18. En el ruleset «main protegida» activé: 1 aprobación, invalidar aprobaciones con commits nuevos, revisión de code owner, aprobación del último push, conversaciones resueltas y los cuatro checks obligatorios con la rama al día, sin nadie en la lista de bypass. Lo comprobé con `gh api repos/Ireneyss/reservasalud/rulesets/…` y descubrí que la casilla «Require branches to be up to date» no se había guardado (`strict_required_status_checks_policy: false`); la marqué de nuevo hasta que salió `true`. Liria aprobó el PR #26 y lo fusioné (`4387ae4`). En su revisión preguntó si añadiré al plan una comprobación periódica de que las alertas de Dependabot siguen activas; lo revisaré al cerrar el plan en la Parte J.

**Pruebas de fuego (I.6).** Cada gate se ha visto fallar:

| Gate | Prueba | Resultado | Evidencia |
|---|---|---|---|
| G0 | Token falso `ghp_…` generado al momento, `git add` y commit | Gitleaks: regla `github-pat`, `leaks found: 1`, secreto `REDACTED`; el commit no se crea (código 1) | E12a |
| G0 | `from sqlalchemy import text` en `dominio/modelos.py` | import-linter rompe dos contratos: el del dominio y, de forma transitiva, el de los casos de uso (código 1) | E12b |
| G1 | `historial()` vuelve a construir el SQL con un f-string (PR #27) | «G1 · SAST (Semgrep)» falla con `sql-construida-con-cadenas` (código 1) | E14a |
| G3 | PR inocuo de una línea, con los cuatro checks en verde, sin aprobación (PR #28) | `gh pr merge`: «the base branch policy prohibits the merge» (código 1); estado `BLOCKED` y `REVIEW_REQUIRED` | E14b, E14c |

Lo que vi además:
- En la E12b tuve que añadir `# noqa: F401` al import. Sin él, el hook `ruff-check --fix` borra el import sin usar antes de que llegue import-linter: el commit fallaría por Ruff y no por la arquitectura, y la prueba no demostraría lo que debe.
- En el PR #27 no falló solo Semgrep. También falló «G1 · Build, estilo, arquitectura y pruebas», porque la prueba de caracterización de la inyección SQL (la de la E7) volvió a detectar el fallo: dos gates independientes, uno estático y otro dinámico, paran el mismo error. SonarQube no llegó a ejecutarse («skipping»), porque depende de que pasen las pruebas (`needs: pruebas`); Trivy pasó, porque el cambio no tocaba dependencias. G0 no lo detecta, porque Semgrep solo corre en G1.

**Qué me bloqueó y cómo lo resolví:**
- Al regenerar el lockfile, `pytest` dio 33 errores de conexión al puerto 15432: no había contenedores. `docker compose start` respondió que no había ninguno que arrancar, así que los creé de nuevo con `docker compose up -d` y salieron 53 passed.
- La E12b la ejecuté dos veces, y en la segunda el import quedó repetido. Me quedé con la primera y descarté la segunda.
- En la E14a pegué todos los bloques a la vez: `gh pr checks --watch` terminó antes de que GitHub registrara los checks, la evidencia capturó los jobs en `pending` y cerré el PR sin ver el resultado. Como cerrar un PR no cancela la ejecución en marcha, descarté esa captura y repetí la evidencia sobre la misma ejecución (`46671551189`) y el PR #27 (por eso su cabecera dice `rama=docs/evidencias-gates`). Desde entonces pego un bloque cada vez y espero unos segundos antes de `gh pr checks --watch`.

### Parte J — Revisión final, Release y entrega

**G2 en rojo en `main` y una vulnerabilidad que quedaba (antes del J.1).** Al consultar SonarQube Cloud para rellenar el §12, quedaba 1 vulnerabilidad (security rating E): `secrets:S6698`, BLOCKER, en `src/citas_api/api/app.py`. La URL por defecto de la base de datos llevaba la contraseña escrita en el código; entró con la refactorización (la raíz de composición de la Parte G). La ejecución del pipeline en `main` tras fusionar el PR #29 había terminado en rojo: falló el job «G2 · SonarQube Cloud (Sonar way)», porque en `main` el quality gate mira todo el código nuevo del periodo y esa vulnerabilidad estaba en él (al corregirla, el mismo job salió en verde). Lo corregí en un PR propio (#30): `DATABASE_URL` se lee solo del entorno (`os.environ["DATABASE_URL"]`), sin valor por defecto. `compose.yaml` y el `conftest.py` de la caracterización ya la definían, así que las 53 pruebas siguieron en verde. Usé el acceso directo y no un `if` con un error propio para no añadir una rama sin cubrir que bajara la cobertura del código nuevo. Tras fusionarlo, la ejecución de `main` salió en verde y el quality gate de `main` quedó en «OK»: 0 vulnerabilidades, security rating A, cobertura 99,3 % y deuda 0,0 %.

**Cerrar el plan (J.1, PR #31).** En §7, G0 a G3 pasan a implantado, con el archivo o el check que los hace cumplir y sus evidencias (E12, E13 y E14). En §8 añadí la comprobación periódica de que Dependabot sigue activo (la pregunta de Liria en el PR #26) y la nota sobre las credenciales de desarrollo de `compose.yaml` y `conftest.py` (su pregunta en el PR #30). En §13, el riesgo de la inyección SQL pasa a baja. Y en §12 rellené la columna v1.0.0 con lo que mide ahora el repositorio:

| Métrica | Línea base v0.9 | v1.0.0 | Cómo lo medí |
|---|---|---|---|
| V(G) máxima | 13 (`reservar`) | 8 (`validar_solicitud`) | `ruff check --select C901` |
| Pruebas | 1 de ejemplo | 33 de caracterización + 20 unitarias | `pytest --collect-only -m …` |
| Contratos de arquitectura | ninguno | 3 de 3 | `lint-imports` |
| Vulnerabilidades · security rating | 7 · E | 0 · A | API de SonarQube Cloud |
| Deuda técnica · cobertura | 0,3 % · sin medir | 0,0 % · 99,3 % | API de SonarQube Cloud |
| Conventional Commits | 4 de 15 | 19 de 19 en `main` desde el inicio del Lab 2 | `git log 245e606..HEAD` |

La versión de `pyproject.toml` pasó a 1.0.0. El verificador terminó con 31 OK y una sola FALTA, la E15, que es la esperada: se guarda después de la Release.

**La Release v1.0.0 (J.2).** `gh release create v1.0.0 --generate-notes` creó la etiqueta sobre `edff684` y redactó las notas con los 20 PR fusionados; como todos siguen Conventional Commits, la lista se entiende sola. `scripts/paquete_evidencias.sh` empaquetó `docs/evidencias/lab2/` (23 archivos, 20 KB) con su suma SHA-256 (`0b46fef5…aae5078f`), y los adjunté con `gh release upload`. GitHub calcula por su cuenta el *digest* de cada adjunto, y el del `.tar.gz` coincide con mi `.sha256`: quien descargue el paquete puede comprobar que es el que subí, la misma idea de integridad de la cadena de suministro del Lab 1. La E15 (`gh release view v1.0.0 --json tagName,url,assets`) muestra la etiqueta y los dos adjuntos; no está dentro del paquete porque se guarda después.

**Lo que me llevo del Lab 2.** Un gate que no he visto fallar es una suposición. Lo comprobé dos veces sin buscarlo: Dependabot, que creía activado desde la Parte A, estaba apagado, y G2 en `main` detectó una contraseña que se había colado en la refactorización sin que nadie la viera.
