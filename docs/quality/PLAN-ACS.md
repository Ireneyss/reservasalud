# Plan de ACS · ReservaSalud · citas-api · v0.1

<!--
Estructura de las diapositivas 3.8.3 (contenido mínimo de cada sección) y 3.8.4
(extracto del plan v3.2 de ReservaSalud) del Tema 3.
Este documento explica el QUÉ y el PORQUÉ. El CÓMO ejecutable vive en el repositorio:
.github/workflows/, .pre-commit-config.yaml, pyproject.toml, sonar-project.properties...
Cada cambio de este plan se hace por Pull Request, como el código.
-->

| Versión | Fecha | Autor | Cambios |
|---|---|---|---|
| 0.0 | — | — | Plantilla vacía |
| 0.1 | 2026-12-01 | E050 | Primera versión: alcance y línea base (Parte C), requisitos RC-1 a RC-6, normativa, roles, Definition of Done, inicio de la estrategia de pruebas, gates G0–G6, seguridad, métricas, riesgos y revisión |
| 0.1 · cierre | 2026-12-01 | E050 | Cierre del Lab 2 (Parte J): G0–G3 implantados con su evidencia (§7), comprobación periódica de Dependabot y credenciales de desarrollo (§8), riesgo de la inyección SQL actualizado (§13) y valores medidos en la v1.0.0 (§12) |

## 1. Propósito, alcance y contexto  ·  Lab 2

**Producto.** citas-api es la API REST de ReservaSalud (versión 0.9, heredada): reserva y cancela citas médicas, devuelve el historial de un paciente y avisa por SMS a través de una pasarela de correo. Usa FastAPI, PostgreSQL y un servidor SMTP. La escribió el equipo fundador en un fin de semana y está en producción en una clínica piloto.

**Usuarios.** Pacientes (reservan, cancelan y consultan su historial desde la web), personal de la clínica (gestiona la agenda) y el equipo de desarrollo (mantiene el servicio).

**Línea base (Parte C, 01/12/2026, evidencias E4 y E5).**

| Medida | Valor | Fuente |
|---|---|---|
| Líneas de código | 431 | SonarQube Cloud |
| Deuda técnica · ratio · calificación | 36 min · 0,3 % · A | SonarQube Cloud |
| Vulnerabilidades · Security rating | 7 · E (incluida una inyección SQL, `pythonsecurity:S3649`) | SonarQube Cloud |
| Security Hotspots · duplicación | 0 · 0,0 % | SonarQube Cloud |
| V(G) máxima | 13 (`reservar`); `cancelar` 5 | Ruff C901 |
| Hotspot | `servicio_citas.py`: 10 cambios × V(G) 24 = 240 (16 veces `main.py`) | `git log` + Ruff |
| Bus factor del hotspot | 80 % de los cambios de una persona | `git shortlog` |
| Mensajes con Conventional Commits | 4 de 15 (27 %) | `git log` |
| Pruebas | 1 prueba de ejemplo; ninguna ejecuta `reservar` sin PostgreSQL y Mailpit | `tests/` |
| Dependencias externas de la lógica de negocio | 3 (base de datos, SMTP y reloj del sistema) | Mapa de la Parte B |

**Características críticas (ISO/IEC 25010:2023).** Seguridad, porque se tratan datos de salud; fiabilidad, porque una cita perdida o duplicada tiene consecuencias clínicas; interacción, porque la usan pacientes de cualquier edad; y mantenibilidad, porque el diagnóstico muestra que es lo que falla: nadie se atreve a tocar el servicio.

**Requisitos de calidad medibles (GQM).**

| ID | Característica · subcaracterística | Requisito medible | Cómo se mide (evidencia) | Línea base |
|---|---|---|---|---|
| RC-1 | Seguridad · Confidencialidad | 0 vulnerabilidades altas o críticas abiertas más allá del plazo de §8 | Semgrep y Trivy en G1, SonarQube Cloud en G2 | 7 vulnerabilidades, 1 crítica (inyección SQL) |
| RC-2 | Mantenibilidad · Modularidad | 0 contratos de arquitectura rotos en `main` | import-linter en G0 y G1 | No hay capas ni contratos |
| RC-3 | Mantenibilidad · Capacidad para ser probado | Las reglas de `reservar` y `cancelar` se prueban sin Docker, con dobles para la base de datos, el SMS y el reloj, y la suite unitaria tarda de media ≤ 5 ms por prueba sin Docker (umbral fijado con la medición de la Parte G, E10a: 2,3 ms por prueba unitaria frente a 92 ms por prueba de caracterización) | `pytest -m "not caracterizacion"` y `scripts/medir_suites.sh` (Parte G) | 0 pruebas de esas reglas sin Docker; 2 de los 5 caminos de `cancelar` no se pueden probar sin controlar el reloj |
| RC-4 | Mantenibilidad · Analizabilidad | Ninguna función nueva o modificada con V(G) > 10 | Ruff C901 con `max-complexity = 10` en G0 y G1 | `reservar` = 13 |
| RC-5 | Mantenibilidad · Modificabilidad | Código nuevo con calificación de mantenibilidad A (ratio de deuda ≤ 5 %) y sin issues nuevos | Quality gate «Sonar way» en G2 | Ratio global 0,3 % |
| RC-6 | Fiabilidad · Disponibilidad (se medirá en el Lab 5) | Borrador de SLO de «Reservar cita»: ≥ 99,5 % de las peticiones válidas sin error 5xx en una ventana de 30 días. El plan v3.2 de un producto maduro exige 99,9 % (Tema 3, §3.8.4); partimos de un objetivo menos estricto porque aún no tenemos línea base de producción | SLI «peticiones no-5xx / válidas» en producción (Lab 5) | No se mide: no hay observabilidad |

Los umbrales salen de nuestra línea base, no del plan v3.2 de un producto maduro: el objetivo de esta versión es dejar de empeorar (Clean as You Code) y hacer el servicio probable, no alcanzar las cifras de una empresa con 15 despliegues al día.

## 2. Marco normativo  ·  Lab 2

**RGPD.** citas-api trata datos de salud (especialidad, fechas de las citas y su relación con un paciente identificable), una categoría especial del art. 9. Consecuencias para el trabajo diario:
- Pruebas y entornos: solo datos ficticios (pacientes «Paciente Prueba», teléfonos 600 111 xxx); nunca datos reales en pruebas, evidencias, capturas ni Issues.
- Registros: los logs no contienen nombres ni teléfonos en claro.
- Prompts a una IA: nunca se pegan datos reales de pacientes ni fragmentos de la base de datos de producción.
- Vulnerabilidades: se gestionan en un aviso de seguridad privado, no en un Issue público. Una fuga de datos obligaría a notificar a la AEPD en 72 horas (art. 33).

**NIS2 y CRA.** El sector sanitario está en el ámbito de NIS2: la clínica cliente es una entidad obligada y ReservaSalud, como proveedor de un servicio digital que usa, forma parte de su cadena de suministro, así que la clínica nos exigirá gestión de vulnerabilidades, notificación de incidentes y control de cambios. El CRA se aplica a productos con elementos digitales que se comercializan; un SaaS puro, como citas-api, queda en general fuera, pero se aplicaría si ReservaSalud distribuyera el servicio como software instalable en la clínica. Por eso, para citas-api el marco que pesa es NIS2 a través del cliente: adoptamos desde ahora las prácticas que nos pediría (gestión de vulnerabilidades con plazos, SBOM y procedencia de cada versión, registro de cambios por PR y notificación de incidentes), que además son las mismas que exigiría el CRA si algún día cambiara el modelo de distribución.

**AI Act.** La IA de sugerencia de huecos que planea ReservaSalud se clasifica en el plan del Tema 3 como de riesgo mínimo (§3.8.4): propone horarios, no toma decisiones clínicas. En el Lab 3 se comprobará si esa clasificación es correcta.

## 3. Organización y roles  ·  Lab 2

| Actividad | Autora (E050, @Ireneyss) | Revisor asignado (@Liria18) | Profesor (Tech Lead) |
|---|---|---|---|
| Escribir código, pruebas y evidencias | R, A | I | — |
| Revisar y aprobar un PR (G3) | I | R, A | — |
| Cambiar el plan de ACS o un gate | R | C (revisa el PR) | A |
| Pedir una excepción a un gate (break-glass) | R | C | A |
| Corregir una vulnerabilidad dentro del plazo de §8 | R, A | C | I |

R: responsable de hacerlo · A: aprueba y rinde cuentas · C: consultado · I: informado. Los propietarios del código se declaran en `.github/CODEOWNERS` (Parte I).

## 4. Objetivos de calidad (SLI, SLO y presupuesto de error)  ·  Lab 5
<!-- Se completa en el Lab 5. -->

## 5. Estándares y Definition of Done  ·  Lab 2

Un PR está terminado cuando:
1. El título y los commits siguen Conventional Commits y el PR trata un solo motivo (idealmente menos de 400 líneas cambiadas).
2. Enlaza el Issue que lo justifica («Closes #N») o, si es una vulnerabilidad, el aviso de seguridad privado.
3. Los gates G0 a G3 están en verde: pre-commit en local; build, estilo, arquitectura, pruebas, Semgrep y Trivy en el pipeline; quality gate de SonarQube Cloud; y la aprobación del propietario del código.
4. Las pruebas de caracterización siguen en verde o, si el comportamiento cambia a propósito, el cambio está explicado y tiene su propia prueba.
5. Si un contrato de arquitectura cambia, hay una ADR enlazada.
6. Las evidencias del cambio están en `docs/evidencias/` y en la plantilla del PR.
7. El uso de IA es responsable: la autora entiende cada línea, ninguna IA hace commits y los usos relevantes se registran en `docs/lab2-ia.md`.

## 6. Estrategia de pruebas  ·  Lab 2 (inicio) y Lab 3

Pirámide objetivo (Tema 4, §4.2.5 y §4.2.6):
- **Base, la mayoría:** pruebas unitarias del dominio y de los casos de uso, con dobles para el repositorio, el SMS y el reloj. Sin Docker, en milisegundos. Hoy no existen: es el objetivo de la Parte G.
- **Medio:** pruebas de integración de los adaptadores (PostgreSQL y SMTP contra Mailpit) y la suite de caracterización, que hoy es la red de seguridad para refactorizar.
- **Cima, pocas:** pruebas de extremo a extremo por HTTP de los flujos críticos (reservar y cancelar).

Los casos se eligen con partición de equivalencia y valores límite (Parte E). La cobertura, la mutación y los datos de prueba se completan en el Lab 3.

## 7. Quality Gates  ·  Lab 2 (G0–G3), Lab 3 (G5), Lab 4 (G4), Lab 5 (G6)

| Gate | Criterio | Umbral | Acción | Responsable | Evidencia | Estado |
|---|---|---|---|---|---|---|
| G0 · Antes de cada commit | Estilo, formato, secretos y contratos de arquitectura | 0 errores de Ruff, 0 secretos de Gitleaks, 0 contratos rotos de import-linter | Hard en local: el commit no se crea | Autora | `.pre-commit-config.yaml` (`pre-commit install`); pruebas de fuego E12a (Gitleaks) y E12b (import-linter) | **Implantado** (Lab 2, PR #26) |
| G1 · En cada PR | Build, estilo, arquitectura, pruebas, SAST y SCA | Build y pruebas en verde; 0 hallazgos de Semgrep; 0 vulnerabilidades altas o críticas corregibles en Trivy | Hard: check obligatorio del ruleset | Autora | `.github/workflows/calidad.yml`: checks «G1 · Build, estilo, arquitectura y pruebas», «G1 · SAST (Semgrep)» y «G1 · SCA (Trivy)»; E13a, E13b y E14a | **Implantado** (Lab 2, PR #26) |
| G2 · Calidad del código nuevo | Clean as You Code | Quality gate «Sonar way» aprobado en el código nuevo (cobertura ≥ 80 % y duplicación ≤ 3 % en el código nuevo, sin issues nuevos) | Hard: check obligatorio | Autora | Check «G2 · SonarQube Cloud (Sonar way)» con `sonar.qualitygate.wait=true` y `sonar-project.properties`; E13b | **Implantado** (Lab 2, PR #26) |
| G3 · Revisión | Aprobación de un propietario del código | 1 aprobación de un code owner que no sea el autor, sobre el último push | Hard: el ruleset impide fusionar | Revisor asignado | `.github/CODEOWNERS` y ruleset «main protegida» (1 aprobación de code owner, último push, conversaciones resueltas, 4 checks obligatorios con la rama al día, sin bypass); E14b y E14c | **Implantado** (Lab 2, PR #26) |
| G4 · Cadena de suministro (merge y build) | La versión que se publica es la que se construyó y probó | SBOM CycloneDX, artefacto firmado y 0 CVE críticas | Hard: sin firma ni SBOM no se promociona | Autora | SBOM, firma y procedencia adjuntas a la versión | Planificado (Lab 4) |
| G5 · Validación (staging) | El sistema completo funciona antes de producción | Pruebas de integración y E2E en verde, DAST de referencia sin alertas altas y rendimiento dentro del SLO (umbrales con la línea base del Lab 3) | Soft al principio, hard cuando haya línea base | Autora | Informes de E2E, DAST y rendimiento del pipeline | Planificado (Lab 3) |
| G6 · Análisis canary | La versión nueva se comporta en producción al menos como la estable | SLIs del canary ≥ línea base de la versión estable, con despliegue progresivo 5 % → 25 % → 100 % | Hard: reversión automática si el canary empeora | Autora, con el Tech Lead | Análisis del canary y registro del despliegue | Planificado (Lab 5) |

Los gates siguen el pipeline de referencia del Tema 3 (§3.4.3): lo rápido y barato primero (*fail fast*). Al empezar, G0 a G3 entran como *soft gates* (§3.8.5): el ruleset de `main` pide PR pero 0 aprobaciones. En la Parte I se endurecen a *hard gates*, con checks obligatorios y 1 aprobación. Los umbrales de G4 a G6 se calibrarán con la línea base de cada laboratorio, no se copian del plan v3.2. Desde el PR #26 (01/12/2026), G0 a G3 son *hard gates*, y las pruebas de fuego (E12 y E14) demuestran que cada uno bloquea lo que debe. G2 también se ejecuta en cada fusión a `main`: el 01/12/2026 se puso en rojo en `main` por una contraseña escrita en el código (`secrets:S6698`, BLOCKER) que entró con la refactorización; se corrigió en el PR #30 y el quality gate de `main` volvió a «OK».

**Excepción (break-glass):** solo con la aprobación del Tech Lead y del revisor asignado, abriendo un Issue que explique el motivo. En las 24 horas siguientes se registra en ese mismo Issue qué gate se saltó, quién lo aprobó y cuándo se restauró.

## 8. Seguridad y cadena de suministro  ·  Lab 2 y Lab 4

**Plazos de corrección por severidad (Tema 3, §3.8.4):** crítica, 48 horas; alta, 7 días; media, 30 días. Las bajas se priorizan en la siguiente revisión del plan.

**Controles al terminar el Lab 2:**
- SAST: Semgrep en G1, con una regla propia contra la inyección SQL, y SonarQube Cloud en G2.
- SCA: Trivy en G1 sobre el lockfile y Dependabot (alertas y actualizaciones de seguridad agrupadas).
- Comprobación periódica de Dependabot: en el Lab 2 las alertas estuvieron desactivadas sin que nadie lo notara hasta la Parte I. En cada revisión del plan (§14) se comprueba que siguen activas: `gh api repos/Ireneyss/reservasalud/vulnerability-alerts` debe responder 204 y `…/automated-security-fixes`, `"enabled": true`.
- Credenciales: ninguna contraseña en el código de `src/` (PR #30: `DATABASE_URL` solo se lee del entorno). Las de `compose.yaml` y `tests/caracterizacion/conftest.py` son de un entorno de desarrollo con datos ficticios; en el despliegue real (Lab 4) irán en secretos del entorno.
- Secretos: Gitleaks en G0.
- Rama `main` protegida por un ruleset sin excepciones: PR obligatorio, sin force push ni borrado y, desde la Parte I, checks y aprobación obligatorios.
- Divulgación: las vulnerabilidades se documentan en avisos de seguridad privados. Primer caso: GHSA-j2xh-x236-54f7 (inyección SQL en el historial, CVSS 3.1 7,5), tratada como crítica por afectar a datos de salud.

## 9. Despliegue y gestión de cambios  ·  Lab 4

## 10. Observabilidad e incidentes  ·  Lab 5

## 11. Fiabilidad y resiliencia  ·  Lab 5

## 12. Métricas e informes  ·  Lab 2 (línea base) y Lab 5

| Métrica | Línea base v0.9 (01/12/2026) | v1.0.0 (Parte J) |
|---|---|---|
| Vulnerabilidades (SonarQube Cloud) | 7 | 0 (la última, `secrets:S6698`, corregida en el PR #30) |
| CVE altas en dependencias | 4 (python-multipart 0.0.17) | 0: Trivy en verde; la dependencia se eliminó (ADR-0003) |
| Cobertura | Sin medir (1 prueba de ejemplo) | 99,3 % (SonarQube Cloud, quality gate de `main` en «OK») |
| Security rating | E | A |
| Ratio de deuda técnica · calificación | 0,3 % · A | 0,0 % · A |
| V(G) máxima | 13 (`reservar`) | 8 (`validar_solicitud`, Ruff C901) |
| Funciones con V(G) > 10 | 1 | 0 |
| Contratos de arquitectura cumplidos | No hay contratos | 3 de 3 (`lint-imports`, E11b) |
| Pruebas de caracterización | 1 de ejemplo | 33 (E6) |
| Pruebas unitarias sin Docker | 0 | 20, 2,3 ms por prueba (E10a y E10b) |
| Bus factor del hotspot | 80 % de una persona | `servicio_citas.py` eliminado; todo el código tiene dos code owners y revisión obligatoria (G3) |
| Commits con Conventional Commits | 4 de 15 | 19 de 19 en `main` desde el inicio del Lab 2 |
| Lead time for changes (DORA) | No se mide todavía (Lab 5) | No se mide todavía (Lab 5) |
| Change failure rate (DORA) | No se mide todavía (Lab 5) | No se mide todavía (Lab 5) |

## 13. Riesgos  ·  Lab 2

| Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|
| Bus factor: el 80 % de los cambios de `servicio_citas.py` son de una sola persona; si se va, nadie conoce el hotspot | Alta | Alto | Revisión obligatoria por otro propietario (G3), CODEOWNERS con dos personas, ADR para cada decisión y pruebas de caracterización que documentan el comportamiento |
| Fuga de datos de salud por la inyección SQL del historial | Baja desde la corrección (PR #13, aviso cerrado); la regla de Semgrep impide que vuelva (E14a) | Muy alto (RGPD art. 9, notificación a la AEPD) | Aviso privado, corrección en 48 h con prueba de regresión (Parte E) y regla de Semgrep que impide que vuelva (G1) |
| Regresiones al refactorizar: no hay pruebas y la lógica depende de la base de datos, el SMTP y el reloj | Media | Alto | Pruebas de caracterización antes de tocar el código; refactorizar en pasos pequeños por PR; no mezclar refactorizar y corregir |
| Dependencias de terceros con vulnerabilidades publicadas | Media | Alto | Trivy en G1 y Dependabot; plazos de §8 |
| Pruebas frágiles que dependen de la fecha en que se ejecutan | Alta | Medio | Inyectar un reloj (puerto) y usar fechas fijas en las pruebas unitarias (Parte G) |

## 14. Mejora continua y revisión  ·  Lab 2

- **Frecuencia:** al final de cada laboratorio (versión 0.x) y siempre que cambie un gate, un umbral o aparezca una vulnerabilidad crítica.
- **Quién aprueba:** la autora propone el cambio por PR, el revisor asignado lo revisa y el profesor, como Tech Lead, lo aprueba.
- **Historial:** la tabla de versiones de este documento y el historial de Git y de los PR de `docs/quality/`. Cada decisión de arquitectura queda en `docs/adr/`.
