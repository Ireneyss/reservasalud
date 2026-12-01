He leído la política de uso de IA de la asignatura.

# Declaración de uso de IA · Lab 2 · E050

## Entrada 1

- **Herramienta:** Claude (claude.ai)
- **Prompt (literal, copiado tal cual):** «el profesor dice que no descarguemos docker en ubuntu. Esta es la siguiente practica que debemos hacer» (adjuntando reservasalud-lab2.zip) y después «este es el enunciado del lab2» (adjuntando el PDF del enunciado)
- **Código recibido (el fragmento, o la ruta del archivo donde está):** `which docker`, `docker info --format '{{.OperatingSystem}}'` y `dpkg -l | grep -E "docker-ce|docker.io|containerd" || echo "OK: no hay Docker instalado dentro de Ubuntu"`
- **Dónde lo usé (parte, archivo o pregunta):** Parte 0, Paso 0.2 (comprobaciones iniciales del equipo)
- **Propósito (para qué lo necesitaba):** este es el enunciado del Lab 2; vamos a realizar las comprobaciones iniciales antes de empezar a trabajar en el laboratorio. En concreto, asegurarme de que Ubuntu usa el Docker Desktop de Windows y no un Docker Engine instalado dentro de Ubuntu, que ocultaría el contenedor oralab-26ai de Bases de Datos.
- **Qué hace (con mis palabras):** `which docker` dice qué programa se ejecuta al escribir docker. `docker info` pregunta al motor de Docker en qué sistema corre: si responde «Docker Desktop», Ubuntu está hablando con el de Windows. `dpkg -l | grep …` busca paquetes de Docker instalados en Ubuntu; si no encuentra ninguno, muestra el mensaje OK.
- **Evidencia de ejecución:** salida de la Parte 0 en la bitácora (hello-world, Docker Compose v5.7.0 y oralab-26ai en estado healthy) y evidencia E1.


## Entrada 2

- **Herramienta:** Claude (claude.ai)
- **Prompt (literal, copiado tal cual):** «voy a hacer la parte c mañana, acabo de terminar la b, dime como apago»
- **Código recibido (el fragmento, o la ruta del archivo donde está):** para apagar: `docker compose stop`, `deactivate` y, opcional en PowerShell, `wsl --shutdown`; para retomar: `source .venv/bin/activate`, `docker compose start`, `docker compose ps` y `git switch docs/diagnostico 2>/dev/null || git switch -c docs/diagnostico`
- **Dónde lo usé (parte, archivo o pregunta):** entre la Parte B y la Parte C (fin de la sesión del 30/11 y comienzo de la del 01/12)
- **Propósito (para qué lo necesitaba):** parar el entorno al terminar la Parte B sin perder las citas de prueba, que necesitaba en el Paso C.5, y retomar al día siguiente en la misma rama.
- **Qué hace (con mis palabras):** `docker compose stop` para los tres contenedores sin borrarlos, así que la base de datos conserva las citas; en cambio `make parar` hace `docker compose down --volumes` y las borraría. `deactivate` sale del entorno virtual y `wsl --shutdown` apaga Ubuntu para liberar memoria. Al día siguiente, `docker compose start` arranca los mismos contenedores, `docker compose ps` comprueba que están en marcha y `git switch … || git switch -c …` cambia a la rama docs/diagnostico si existe o la crea si no.
- **Evidencia de ejecución:** salida de `docker compose ps` del 01/12, con los contenedores creados «13 hours ago» (los mismos del día anterior), y la prueba del Paso C.5, que devolvió las 4 citas creadas el 30/11.


## Entrada 3

- **Herramienta:** Claude (claude.ai)
- **Prompt (literal, copiado tal cual):** no hubo un prompt específico para las pruebas: Claude me las propuso en la misma conversación del Lab 2 a partir del enunciado de los Pasos E.2 a E.5.
- **Código recibido (el fragmento, o la ruta del archivo donde está):** `tests/caracterizacion/test_reservar.py`, `tests/caracterizacion/test_horario.py`, `tests/caracterizacion/test_cancelar_historial.py` y `tests/caracterizacion/test_seguridad.py` (esta última es la del enunciado); y el script de `python3` que cambia en `historial()` la línea `f" WHERE telefono = '{tel}' ORDER BY inicio"` por `" WHERE telefono = :t ORDER BY inicio"` con `{"t": tel}`.
- **Dónde lo usé (parte, archivo o pregunta):** Parte E, Pasos E.2 a E.5 (PR #12 y PR #13).
- **Propósito (para qué lo necesitaba):** fijar con pruebas el comportamiento actual de citas-api antes de refactorizar, elegir los casos del horario con partición de equivalencia y valores límite, y corregir la inyección SQL con una prueba que primero falla y después pasa.
- **Qué hace (con mis palabras):** cada prueba sigue el patrón preparar, actuar y comprobar. La fixture `cliente` vacía la tabla de citas y el buzón antes de cada prueba y llama a la API dentro del proceso; `buzon_sms` lee los SMS de Mailpit; `dia_laborable()` da una fecha futura de lunes a viernes para que las pruebas no caduquen. `pytest.mark.parametrize` ejecuta la misma prueba con varios datos (las seis entradas no válidas y las diez horas del horario) y `ids=` pone un nombre legible a cada caso, como «BVA 19:30». Las pruebas comprueban la respuesta completa y también el efecto lateral, el SMS. Dos pruebas fijan a propósito comportamientos sospechosos (el solape de las 10:15 y la cardiología que termina a las 20:15), con un comentario y su Issue. La corrección pasa el teléfono como parámetro enlazado: la base de datos lo trata siempre como un dato y nunca como parte de la orden SQL, así que una comilla ya no cambia la consulta.
- **Evidencia de ejecución:** E7a (la prueba de inyección falla antes de corregir, código de salida 1), E7b (pasa después) y E6 (33 casos de caracterización en verde), en `docs/evidencias/lab2/`; PR #12 y PR #13.

## Entrada 4

- **Herramienta:** ChatGPT (plan Gratis, modo «Pensar»), en un chat nuevo
- **Prompt (literal, copiado tal cual):** «Actúa como revisor senior de código Python. Revisa este archivo como si fuera un Pull Request. Para cada problema indica: línea, principio o regla que incumple, gravedad (alta, media, baja) y una propuesta concreta de cambio. Incluye diseño (SOLID), seguridad, pruebas y estilo.» (la instrucción de la guía), seguida del contenido de `src/citas_api/servicio_citas.py`
- **Código recibido (el fragmento, o la ruta del archivo donde está):** no aplica: no he incorporado al repositorio ninguna de sus propuestas de código. Su respuesta completa está en `docs/evidencias/lab2/E8_revision-ia.md`.
- **Dónde lo usé (parte, archivo o pregunta):** Parte F, Pasos F.2 y F.3 (`docs/revision-estructural.md`)
- **Propósito (para qué lo necesitaba):** obtener una revisión del servicio heredado hecha por una IA y auditarla: qué acierta, qué es opinable y qué se inventa.
- **Qué hace (con mis palabras):** la IA devolvió 19 hallazgos (4 altos, 10 medios y 5 bajos), una tabla SOLID, una propuesta de arquitectura y dos pruebas de ejemplo. Clasifiqué 15 comentarios: 10 correctos, 4 discutibles y 1 alucinación (una prueba de ejemplo que pasa sin llamar a citas-api, aunque el sistema sí permite el solape).
- **Evidencia de ejecución:** E8 (la revisión tal cual) y la tabla de auditoría de `docs/revision-estructural.md`, con las ejecuciones que demuestran cada clasificación.

## Entrada 5

- **Herramienta:** Claude (claude.ai)
- **Prompt (literal, copiado tal cual):** le pasé la revisión de ChatGPT (el texto de la E8) para auditarla juntas.
- **Código recibido (el fragmento, o la ruta del archivo donde está):** los comandos de reproducción de la auditoría: seis `curl` simultáneos a `POST /citas` para la condición de carrera, `docker compose stop mailpit` seguido de una reserva y del historial, un `POST /citas` con fecha `+01:00`, otro con el teléfono `++34600111777`, el cambio temporal de `DURACIONES` probado con `pytest -m caracterizacion` y deshecho con `git restore`, y la prueba de ejemplo de ChatGPT copiada en `/tmp/test_gpt.py`.
- **Dónde lo usé (parte, archivo o pregunta):** Parte F, Paso F.3 (columna «Prueba que lo demuestra»).
- **Propósito (para qué lo necesitaba):** demostrar con ejecuciones, y no solo leyendo el código, si cada comentario de la IA era correcto, discutible o una alucinación.
- **Qué hace (con mis palabras):** los `curl` con `&` lanzan las seis reservas a la vez para que compitan por el mismo hueco; parar Mailpit simula que la pasarela de SMS falla; la fecha con zona horaria y el teléfono con dos «+» comprueban entradas que la validación no contempla; aplicar el cambio de `DURACIONES` y ejecutar la suite de caracterización comprueba si una propuesta cambia el comportamiento; y ejecutar la prueba de ChatGPT demuestra que pasa sin probar el sistema.
- **Evidencia de ejecución:** la salida de esos comandos, resumida en la tabla de auditoría de `docs/revision-estructural.md`.

## Entrada 6

- **Herramienta:** Claude (claude.ai)
- **Prompt (literal, copiado tal cual):** no hubo un prompt específico para las pruebas: Claude me las propuso en la misma conversación del Lab 2 a partir del enunciado del Paso G.7.
- **Código recibido (el fragmento, o la ruta del archivo donde está):** las pruebas unitarias que no vienen en el enunciado: en `tests/unit/test_casos_de_uso.py`, todas salvo las dos de ejemplo (`test_reserva_asigna_primer_profesional_libre_y_notifica` y `test_segunda_reserva_a_la_misma_hora_va_al_siguiente`); y el archivo completo `tests/unit/test_api.py`.
- **Dónde lo usé (parte, archivo o pregunta):** Parte G, Paso G.7 (PR «test: pruebas unitarias con dobles»).
- **Propósito (para qué lo necesitaba):** probar las reglas de reservar y cancelar sin Docker, incluida la regla de las 24 horas que no se podía probar en la Parte E, y comprobar que la API traduce los errores de negocio a códigos HTTP.
- **Qué hace (con mis palabras):** las pruebas de `test_casos_de_uso.py` crean los casos de uso con dobles: un repositorio en memoria (fake), un notificador que guarda los SMS (spy) y un reloj que siempre da la misma hora (stub). Comprueban que sin profesionales libres se lanza `SinDisponibilidad` y no se envía SMS, las reglas de fecha (pasado, sábado, minuto 10 y 19:45), cancelar una cita inexistente, una pasada y dos veces, que una cita cancelada libera el hueco y que el historial quita los espacios del teléfono. La de las 24 horas usa valores límite: con 24 h y 1 min se permite, con 24 h exactas también (la regla usa `<`) y con 23 h 59 min se rechaza. `test_api.py` monta la aplicación con `crear_app` y los dobles, y comprueba las respuestas 201, 422, 404 y 409.
- **Evidencia de ejecución:** E10b (20 pruebas unitarias en verde con Docker parado) y E10a (medición de las dos suites).

## Entrada 7

- **Herramienta:** Claude (claude.ai)
- **Prompt (literal, copiado tal cual):** no hubo un prompt específico: le pasé la salida del Paso I.4, que terminaba con «no pull requests match your search in Ireneyss/reservasalud» (Dependabot no había abierto ningún PR), y después la respuesta de la API, «Dependabot alerts are disabled for this repository».
- **Código recibido (el fragmento, o la ruta del archivo donde está):** dos comandos que no vienen en el enunciado: `gh api repos/Ireneyss/reservasalud/dependabot/alerts --jq '.[] | "\(.number) \(.state) \(.dependency.package.name) \(.security_advisory.severity) \(.security_advisory.cve_id)"'` y `gh api repos/Ireneyss/reservasalud/dependency-graph/sbom --jq '.sbom.packages[].name' | grep -i -E "multipart|fastapi"`.
- **Dónde lo usé (parte, archivo o pregunta):** Parte I, Paso I.4 (cerrar el PR de Dependabot y pregunta ✎ Trivy frente a Dependabot).
- **Propósito (para qué lo necesitaba):** averiguar por qué Dependabot no había propuesto ningún cambio para la misma CVE que Trivy acababa de bloquear.
- **Qué hace (con mis palabras):** el primer comando pide a la API de GitHub las alertas de Dependabot del repositorio y muestra de cada una el número, el estado, el paquete, la gravedad y la CVE. La primera vez respondió con un 403: las alertas estaban desactivadas, así que Dependabot no vigilaba nada. Las activé en Settings → Advanced Security. El segundo comando descarga el SBOM que GitHub genera a partir del grafo de dependencias de main y filtra dos paquetes: si aparece python-multipart, GitHub ya la conoce y las alertas pueden llegar. Así comprobé que un control que creía encendido desde el Paso A.6 no lo estaba, y que Trivy, en el pipeline, bloqueó la CVE en el momento sin depender de esa configuración.
- **Evidencia de ejecución:** la salida de los dos comandos, resumida en la Sesión 4 de `docs/lab2-bitacora.md`; E13a (Trivy en rojo) y E13b (los cuatro checks en verde).
