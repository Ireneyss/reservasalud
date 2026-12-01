Herramienta: ChatGPT (plan Gratis, modo «Pensar») · Fecha: 01/12/2026 · Dónde: en un chat (no en un PR), conversación nueva con la instrucción literal de la guía y el contenido de src/citas_api/servicio_citas.py (versión de main tras el PR #13) · Enlace: https://chatgpt.com/share/6b0ea6e0-b558-83eb-bb82-494944dad7ae

Revisión de Pull Request — servicio_citas.py
Solicitar cambios
Riesgo alto
203 líneas

Visión general: el código es relativamente sencillo de leer y utiliza consultas SQL parametrizadas, lo cual es positivo. Sin embargo, presenta problemas importantes de integridad de datos, concurrencia, gestión de errores, seguridad y separación de responsabilidades.

Mi recomendación como revisor senior sería no aprobar el PR hasta corregir los problemas de concurrencia y consistencia de las reservas.

He organizado los hallazgos por gravedad. Las líneas corresponden al archivo entregado.

1. Hallazgos críticos y de gravedad alta
H1. Condición de carrera al reservar una cita
Alta
 Líneas 93–119


Principio incumplido: integridad de datos, seguridad ante concurrencia y programación defensiva.

Problema:

El código comprueba si un profesional está ocupado mediante:
SELECT count(*) FROM citasWHERE profesional_id = :pAND inicio = :iAND estado = 'activa'



Después realiza el INSERT.

Dos peticiones simultáneas pueden ejecutar la comprobación antes de que ninguna haya insertado la cita. Ambas pueden encontrar al profesional libre y reservarlo.

Además, la comprobación solo compara la hora de inicio, no los intervalos completos.

Consecuencias:
- Doble reserva de un profesional.
- Solapamiento de citas con distintas horas de inicio.
- Posible corrupción lógica de la agenda.
Propuesta concreta:

Implementar una protección a nivel de base de datos y comprobar solapamientos:
SELECT 1
FROM citas
WHERE profesional_id = :p
  AND estado = 'activa'
  AND inicio < :nuevo_fin
  AND fin > :nuevo_inicio


En PostgreSQL, una solución más robusta es utilizar una restricción de exclusión sobre rangos temporales para impedir solapamientos, incluyendo el estado activo mediante una condición parcial.

La comprobación en aplicación debe mantenerse como validación previa, pero nunca sustituir la restricción de base de datos.
H2. La cancelación y el envío de notificaciones no son atómicos
Alta
 Líneas 159–174


Principio incumplido: consistencia transaccional y fiabilidad.

Problema:

Primero se confirma la cancelación en la base de datos y después se envía el SMS por correo.

Si el servidor SMTP falla, la cita queda cancelada, pero el paciente no recibe la notificación.

Lo mismo sucede al reservar (líneas 121–133): se confirma la cita antes de enviar el aviso.

Propuesta concreta:

Implementar el patrón Transactional Outbox:
1. Insertar o actualizar la cita.
2. Registrar el evento de notificación en una tabla outbox.
3. Confirmar ambas operaciones en una misma transacción.
4. Un proceso independiente envía las notificaciones pendientes.
5. Marcar los eventos como enviados y gestionar reintentos.
Así se evita perder notificaciones cuando SMTP no está disponible.
H3. Ausencia de control de acceso al historial de pacientes
Alta
 Líneas 176–200


Principio incumplido: confidencialidad, mínimo privilegio y protección de datos personales.

Problema:

El historial se obtiene exclusivamente mediante un teléfono:
WHERE telefono = :t



No existe en este método ninguna comprobación de identidad, autenticación ni autorización.

Si la capa API tampoco implementa estos controles, cualquier persona que conozca o adivine un número de teléfono podría consultar información sobre las citas de un paciente.

El historial revela información relacionada con especialidades médicas, por lo que el riesgo es especialmente relevante.

Propuesta concreta:
- Exigir autenticación.
- Asociar las citas a un identificador interno de paciente.
- Comprobar que el usuario autenticado puede consultar ese paciente.
- No utilizar el teléfono como mecanismo de autorización.
- Registrar los accesos a datos médicos.
- Aplicar controles de protección de datos adecuados.
La autenticación y autorización deben garantizarse también en la capa de endpoints.
H4. Credenciales y configuración inseguras por defecto
Alta
 Líneas 30–37


Principio incumplido: Secure by Default y gestión segura de secretos.

Problema:
url = os.environ.get(    "DATABASE_URL",    "postgresql+psycopg://reservasalud:reservasalud@localhost:15432/reservasalud",)



El código utiliza credenciales conocidas y predecibles como configuración alternativa.

Si el entorno de producción no configura correctamente DATABASE_URL, la aplicación puede arrancar utilizando unas credenciales inseguras.

También se asume que el puerto SMTP y la configuración de infraestructura son válidos.

Propuesta concreta:

Exigir la configuración de producción:
database_url = os.environ.get("DATABASE_URL")if not database_url:    raise RuntimeError("DATABASE_URL es obligatoria")



Además:
- Gestionar secretos mediante un gestor de secretos.
- No almacenar credenciales en el repositorio.
- Validar la configuración al iniciar.
- Configurar TLS y autenticación SMTP cuando corresponda.
- Separar configuración de desarrollo, pruebas y producción.

2. Hallazgos de gravedad media
M1. Gestión incorrecta de fechas con zona horaria
Media
 Líneas 77–80 y 153–155


Principio incumplido: robustez y consistencia temporal.

Problema:
inicio = datetime.fromisoformat(datos.get("inicio", ""))if inicio < datetime.now():



datetime.fromisoformat() puede devolver un objeto con zona horaria (timezone-aware).

En ese caso, compararlo con datetime.now(), que no tiene zona horaria, provoca:
TypeError: can't compare offset-naive and offset-aware datetimes


El resultado puede ser un error HTTP 500.

Además, utilizar la hora local del servidor puede producir inconsistencias si la aplicación y la clínica trabajan en zonas horarias diferentes.

Propuesta concreta:
- Definir una zona horaria oficial para la clínica.
- Exigir fechas con zona horaria o normalizarlas explícitamente.
- Trabajar internamente con fechas conscientes de zona horaria.
- Almacenar los instantes en UTC.
- Convertir a la zona de la clínica para validar horarios y mostrar resultados.
M2. La validación del horario no comprueba la hora de finalización
Media
 Líneas 84–91


Principio incumplido: reglas de negocio y validación de dominio.

Problema:

Se comprueba que la hora de inicio no supere las 19:30:
if inicio.time() < time(8, 0) or inicio.time() > time(19, 30):



Pero no se comprueba que la consulta termine dentro del horario de apertura.

Por ejemplo, una cita de cardiología a las 19:30 termina a las 20:15.

Si la clínica cierra a las 20:00, se está permitiendo una reserva fuera de horario.

Propuesta concreta:

Calcular primero la duración y comprobar el intervalo completo:
duracion = DURACIONES[esp]fin = inicio + timedelta(minutes=duracion)hora_apertura = time(8, 0)hora_cierre = time(20, 0)if inicio.time() < hora_apertura or fin.time() > hora_cierre:    raise HTTPException(        status_code=422,        detail="La cita queda fuera del horario de consulta",    )



La hora de cierre debe proceder de una configuración de negocio, no de un valor arbitrario.
M3. La constante DURACIONES no se utiliza correctamente
Media
 Líneas 15 y 88–91


Principio incumplido: DRY (Don't Repeat Yourself) y mantenibilidad.

Problema:

Se define:
DURACIONES = {    "cardiologia": 45,    "dermatologia": 30,    "medicina_general": 30,}



Pero posteriormente se vuelve a codificar la duración:
if esp == "cardiologia":    fin = inicio + timedelta(minutes=45)else:    fin = inicio + timedelta(minutes=30)



Esto genera dos fuentes de verdad.

Si se modifica la duración de una especialidad en DURACIONES, el cálculo de las citas puede seguir utilizando el valor antiguo.

Propuesta concreta:
duracion = DURACIONES[esp]fin = inicio + timedelta(minutes=duracion)



También convendría centralizar esta lógica en un servicio o función de dominio.
M4. Consultas N+1 en el historial
Media
 Líneas 178–200


Principio incumplido: eficiencia y optimización de acceso a datos.

Problema:

Primero se consultan todas las citas:
filas = conn.execute(...).all()



Después se ejecuta una consulta adicional por cada cita para recuperar el nombre del profesional.

Con 100 citas se realizan 101 consultas.

Propuesta concreta:

Utilizar un JOIN:
SELECT
    c.id,
    p.nombre AS profesional,
    c.especialidad,
    c.inicio,
    c.fin,
    c.estado
FROM citas c
JOIN profesionales p
    ON p.id = c.profesional_id
WHERE c.telefono = :telefono
ORDER BY c.inicio


Esto permite recuperar toda la información con una única consulta.
M5. Gestión de SMTP sin cierre garantizado de conexión
Media
 Líneas 131–133 y 172–174


Principio incumplido: gestión de recursos y tolerancia a fallos.

Problema:
s = smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=10)s.send_message(msg)s.quit()



Si send_message() lanza una excepción, quit() no se ejecuta.

Esto puede dejar conexiones abiertas y provocar problemas de recursos.

Además, una excepción SMTP puede propagarse después de que la transacción de reserva o cancelación ya se haya confirmado.

Propuesta concreta:

Como mejora inmediata:
with smtplib.SMTP(    self.smtp_host,    self.smtp_port,    timeout=10,) as smtp:    smtp.send_message(msg)



Esto garantiza el cierre del recurso.

Como solución arquitectónica definitiva, utilizar el patrón Outbox descrito en H2.
M6. La cancelación no protege frente a operaciones concurrentes
Media
 Líneas 143–160


Principio incumplido: consistencia transaccional y concurrencia.

Problema:

Dos solicitudes simultáneas pueden leer la cita con estado activa y ambas intentar cancelarla.

El código realiza un SELECT, comprueba el estado y después ejecuta un UPDATE sin bloquear la fila ni comprobar cuántos registros se han actualizado.

Esto puede generar notificaciones duplicadas o resultados inconsistentes.

Propuesta concreta:

Utilizar una actualización condicional:
UPDATE citas
SET estado = 'cancelada'
WHERE id = :id
  AND estado = 'activa'
RETURNING id


Comprobar el resultado y utilizar una transacción adecuada para aplicar las reglas de cancelación.

Si es necesario realizar comprobaciones previas sobre la fila, utilizar SELECT ... FOR UPDATE.
M7. Falta de validación completa de los datos del paciente
Media
 Líneas 71–75


Principio incumplido: validación de entradas y calidad de datos.

Problema:

La validación telefónica es demasiado limitada:
if not tel.lstrip("+").isdigit() or len(tel.lstrip("+")) < 9:



Problemas:
- Acepta números con múltiples signos +.
- No valida correctamente los prefijos internacionales.
- No limita la longitud máxima.
- No normaliza formatos telefónicos.
- No se valida la longitud ni el contenido de paciente.
Propuesta concreta:

Utilizar una biblioteca especializada como phonenumbers y establecer esquemas Pydantic para validar las entradas.

Ejemplo de contrato:
class ReservaRequest(BaseModel):    paciente: str = Field(min_length=2, max_length=150)    telefono: str    especialidad: Literal[        "cardiologia",        "dermatologia",        "medicina_general",    ]    inicio: datetime



También se debe normalizar el teléfono a formato E.164.
M8. El servicio crea las tablas automáticamente al inicializarse
Media
 Líneas 29–64


Principio incumplido: responsabilidad única, despliegue controlado y separación de responsabilidades.

Problema:

El constructor:
def __init__(self):    ...    self.crear_tablas()



Mezcla la inicialización del servicio con la administración del esquema de base de datos.

Esto puede ocasionar problemas cuando existen varias instancias de la aplicación arrancando simultáneamente.

Además, el mecanismo de inicialización de profesionales solo comprueba si la tabla está completamente vacía. No contempla actualizaciones parciales de datos maestros.

Propuesta concreta:
- Utilizar Alembic para las migraciones.
- Ejecutar las migraciones como parte del despliegue.
- Separar la carga inicial de profesionales en un proceso de seed controlado.
- Mantener el constructor libre de efectos secundarios relacionados con el esquema.
M9. Ausencia de índices y restricciones de integridad adicionales
Media
 Líneas 40–57


Principio incumplido: integridad de datos y rendimiento.

Problema:

La tabla citas no define índices para las consultas habituales.

Se filtra repetidamente por:
- profesional_id.
- inicio.
- estado.
- telefono.
Además, estado acepta cualquier valor y no hay restricciones que impidan fechas con fin anterior o igual a inicio.

Propuesta concreta:

Añadir índices adecuados a los patrones de consulta y restricciones:
CHECK (fin > inicio)


Para estado, utilizar un CHECK que limite los valores permitidos o un tipo ENUM.

La protección frente a solapamientos debería resolverse adicionalmente mediante una restricción específica de PostgreSQL, como la indicada en H1.
M10. Dependencia directa de HTTPException en la lógica de negocio
Media
 Líneas 67–85 y 110–111


Principio incumplido: SOLID, especialmente inversión de dependencias y separación de capas.

Problema:

La clase ServicioCitas importa y utiliza directamente HTTPException.

Esto acopla el servicio de dominio a FastAPI.

Si se quisiera reutilizar la lógica desde una tarea programada, un comando CLI o un consumidor de mensajes, habría que arrastrar también las convenciones HTTP.

Propuesta concreta:

Definir excepciones propias:
class EspecialidadNoValida(Exception):    passclass ProfesionalNoDisponible(Exception):    pass



La capa API traduce esas excepciones a respuestas HTTP:
try:    resultado = servicio.reservar(datos)except ProfesionalNoDisponible as exc:    raise HTTPException(        status_code=409,        detail=str(exc),    ) from exc



Esto permite mantener el dominio independiente del framework.

3. Hallazgos de gravedad baja
B1. Falta de anotaciones de tipos
Baja
 Líneas 29–202


Principio incumplido: legibilidad, mantenibilidad y claridad de contratos.

Problema:

Los métodos no especifican tipos de entrada ni de salida.

Por ejemplo:
def reservar(self, datos):



No sabemos si datos es un diccionario, un modelo Pydantic u otro objeto.

Propuesta concreta:

Añadir anotaciones:
def reservar(self, datos: ReservaRequest) -> ReservaResponse:



También conviene tipar los métodos cancelar e historial.
B2. Mensajes de notificación duplicados
Baja
 Líneas 122–129 y 163–170


Principio incumplido: DRY y reutilización.

Problema:

La construcción del mensaje SMTP está duplicada en los métodos de reserva y cancelación.

Esto dificulta modificar el formato de las notificaciones.

Propuesta concreta:

Extraer la responsabilidad a un componente:
class NotificadorCitas:    def enviar_confirmacion(self, cita):        ...    def enviar_cancelacion(self, cita):        ...



B3. Nombres de variables poco expresivos
Baja
 Varias líneas


Principio incumplido: convenciones de estilo PEP 8 y legibilidad.

Problema:

Se utilizan nombres como:
esptelpfsn



Aunque el contexto permite entenderlos, dificultan el mantenimiento.

Propuesta concreta:

Preferir:
especialidadtelefonoprofesionalfilasmtpnumero_profesionales



B4. Uso de números mágicos
Baja
 Líneas 84–87 y 155


Principio incumplido: mantenibilidad y configuración explícita.

Problema:

Los valores 15, 8, 19, 30 y 24 representan reglas de negocio, pero aparecen directamente en el código.

Propuesta concreta:

Centralizar las reglas:
INTERVALO_CITAS_MINUTOS = 15HORA_APERTURA = time(8, 0)HORA_CIERRE = time(20, 0)ANTELACION_CANCELACION_HORAS = 24



Los valores deben estar alineados con las reglas reales de la clínica.
B5. Falta de documentación de métodos públicos
Baja
 Líneas 40–202


Principio incumplido: documentación y mantenibilidad.

Problema:

Los métodos no documentan sus responsabilidades, parámetros, excepciones ni resultados.

Propuesta concreta:

Añadir docstrings siguiendo un formato homogéneo, por ejemplo Google Style.

4. Diseño y arquitectura: evaluación SOLID
La clase ServicioCitas concentra demasiadas responsabilidades.

Actualmente se encarga de:
- Crear conexiones con PostgreSQL.
- Crear tablas y cargar profesionales.
- Validar datos de entrada.
- Aplicar reglas de negocio.
- Asignar profesionales.
- Gestionar reservas y cancelaciones.
- Construir mensajes SMS.
- Comunicarse con SMTP.
- Consultar historiales.
Esto constituye un problema de diseño importante.
Evaluación de SOLID
Principio	Evaluación	Observación
S — Single Responsibility	Incumplido	La clase tiene demasiadas responsabilidades.
O — Open/Closed	Parcial	Añadir especialidades o canales de notificación obliga a modificar código existente.
L — Liskov Substitution	No evaluable	No hay jerarquías de herencia relevantes.
I — Interface Segregation	Parcial	No existen interfaces que separen persistencia y notificaciones.
D — Dependency Inversion	Incumplido	Depende directamente de SQLAlchemy, SMTP y FastAPI.

Arquitectura recomendada
Separaría el código en componentes con responsabilidades concretas:
API / FastAPI

Endpoints · Pydantic · Autenticación · HTTP


Servicios de aplicación

ReservarCita · CancelarCita · ConsultarHistorial


Dominio

Cita · Profesional · Reglas de negocio


Puertos

Repositorio · Notificador




PostgreSQL

Persistencia


SMTP / SMS

Notificaciones




Una posible estructura:
app/
├── api/
│   └── citas.py
├── domain/
│   ├── cita.py
│   ├── profesional.py
│   └── reglas_citas.py
├── services/
│   ├── reservar_cita.py
│   ├── cancelar_cita.py
│   └── consultar_historial.py
├── repositories/
│   └── cita_repository.py
├── notifications/
│   └── notificador.py
├── schemas/
│   └── citas.py
└── config.py

tests/
├── unit/
├── integration/
└── security/


No recomiendo introducir toda esta arquitectura en un único PR si el proyecto está en producción. Haría una refactorización incremental, manteniendo inicialmente los contratos de la API.

5. Pruebas: carencias detectadas
Cobertura de pruebas no acreditada
El archivo no contiene pruebas automatizadas ni permite verificar la existencia de una suite externa.

No afirmaría que el proyecto carece de pruebas, pero este código necesita como mínimo los siguientes escenarios.
Prueba	Resultado esperado
Especialidad inexistente	HTTP 422
Paciente vacío	HTTP 422
Teléfono incorrecto	HTTP 422
Fecha en el pasado	HTTP 422
Reserva en fin de semana	HTTP 422
Reserva fuera de horario	HTTP 422
Profesional ocupado	Asignación a otro profesional
Todos ocupados	HTTP 409
Dos reservas simultáneas	Nunca hay solapamiento
Cancelación con menos de 24 horas	HTTP 409
Cancelación duplicada	HTTP 409
Historial de otro paciente	Acceso denegado
SMTP no disponible	La reserva no pierde su consistencia
Fecha con zona horaria	Validación correcta

Ejemplos concretos de pruebas con pytest
Prueba de duración de citas:
@pytest.mark.parametrize(    "especialidad,duracion",    [        ("cardiologia", 45),        ("dermatologia", 30),        ("medicina_general", 30),    ],)def test_duracion_cita(especialidad, duracion):    inicio = datetime(2026, 12, 2, 10, 0)    fin = inicio + timedelta(        minutes=DURACIONES[especialidad]    )    assert (fin - inicio).total_seconds() == duracion * 60



Prueba de solapamiento:
def test_no_permitir_solapamiento():    inicio_existente = datetime(2026, 12, 2, 10, 0)    fin_existente = datetime(2026, 12, 2, 10, 45)    nuevo_inicio = datetime(2026, 12, 2, 10, 15)    nuevo_fin = datetime(2026, 12, 2, 10, 45)    solapa = (        nuevo_inicio < fin_existente        and nuevo_fin > inicio_existente    )    assert solapa is True



Estas pruebas ilustran las reglas de dominio; adicionalmente hay que realizar pruebas de integración contra PostgreSQL real para comprobar las restricciones y la concurrencia.

6. Priorización de correcciones
Mi propuesta de planificación sería:
Prioridad	Hallazgos	Acción
P0	H1	Evitar reservas simultáneas y solapamientos
P0	H3	Garantizar autorización de acceso a historiales
P0	H4	Eliminar credenciales inseguras por defecto
P1	H2, M1, M2, M6	Corregir consistencia y reglas temporales
P1	M7, M8, M9	Validación, migraciones e integridad
P2	M3, M4, M5, M10	Refactorización y optimización
P3	B1–B5	Tipado, estilo y documentación

7. Veredicto final del Pull Request
Decisión
Request Changes

Motivos principales:
1. No se garantiza la exclusividad de las reservas.
2. Se permiten posibles solapamientos temporales.
3. No se garantiza la protección del historial de pacientes desde este servicio.
4. Las notificaciones pueden fallar después de confirmar una operación.
5. La clase concentra demasiadas responsabilidades y dificulta las pruebas.

Comentario general que dejaría en GitHub:
El código cumple su función básica y tiene algunos aspectos positivos, como el uso de consultas SQL parametrizadas y la utilización de transacciones para las operaciones de escritura.

Sin embargo, considero que todavía no está preparado para recibir aprobación.

Los principales problemas están relacionados con la integridad de las reservas: existe una condición de carrera en la asignación de profesionales y la comprobación de disponibilidad no contempla los solapamientos entre intervalos.

También es necesario revisar la gestión de errores de SMTP, la normalización de fechas y zonas horarias, y los controles de autorización sobre los datos de pacientes.

Desde el punto de vista arquitectónico, recomiendo separar la lógica de negocio de la persistencia, las notificaciones y la capa HTTP, aplicando los principios SOLID.

Finalmente, necesitamos una suite de pruebas automatizadas que cubra especialmente concurrencia, cancelaciones, reglas horarias, autorización y fallos de infraestructura.

Decisión: solicitar cambios antes de aprobar el PR. Recomiendo abordar primero los problemas de integridad de datos y seguridad, y dejar la refactorización de estilo para una segunda fase.





Valoración global: el problema no es tanto la calidad sintáctica del Python como la falta de garantías de comportamiento bajo condiciones reales de producción. En un sistema de citas médicas, la integridad de la agenda y la confidencialidad de los datos deben ser requisitos fundamentales, no mejoras opcionales.