# ADR-0001: Refactorizar citas-api a arquitectura hexagonal (puertos y adaptadores)

- **Estado:** propuesta
- **Fecha:** 2026-12-01
- **Decisores:** autora del servicio y revisor asignado (code owners); Tech Lead informado

## Contexto

`ServicioCitas` (en `src/citas_api/servicio_citas.py`) mezcla en una sola clase las reglas de negocio y la tecnología: crea su propio motor de base de datos (`create_engine`), abre la conexión SMTP (`smtplib.SMTP`) y lee la hora con `datetime.now()`. El diagnóstico de la Parte C (evidencias E4 y E5) lo cuantifica:

- `reservar` tiene una complejidad ciclomática V(G) de 13 y `cancelar`, de 5. Dos de los cinco caminos de `cancelar` no se pueden probar sin controlar el reloj.
- `servicio_citas.py` es el hotspot del repositorio: 10 cambios × V(G) 24 = 240, 16 veces más que `main.py`.
- El 80 % de sus cambios los hizo una sola persona (bus factor ≈ 1).
- Hay 3 dependencias externas en la lógica de negocio (mapa de la Parte B): no existe ninguna prueba que ejecute `reservar` sin PostgreSQL y Mailpit arrancados.
- SonarQube Cloud le da una A de mantenibilidad (ratio 0,3 %), pero no ve el acoplamiento; sí detecta 7 vulnerabilidades, una de ellas una inyección SQL en `historial`.

Necesitamos poder cambiar las reglas de negocio con pruebas rápidas y fiables, sin miedo a romper lo que funciona.

## Opciones consideradas

1. **Arquitectura hexagonal (puertos y adaptadores).** El dominio y los casos de uso declaran lo que necesitan mediante puertos (repositorio de citas, notificador y reloj); los adaptadores (PostgreSQL, SMTP, reloj del sistema) los implementan, y una raíz de composición decide cuáles se usan. import-linter vigila que el dominio no importe tecnología.
2. **Capas clásicas sin inversión de dependencias** (API → servicio → acceso a datos). Ordena el código, pero el servicio sigue dependiendo directamente de SQLAlchemy y de SMTP, así que seguiría sin poder probarse sin Docker.
3. **No refactorizar y probar solo de extremo a extremo.** Añadir pruebas HTTP contra el entorno completo. Es lo más rápido hoy, pero cada prueba necesita PostgreSQL y Mailpit, es lenta y depende de la fecha; la complejidad de 13 y el bus factor no cambian.
4. **Reescribir desde cero.** Permitiría elegir el diseño libremente, pero perderíamos el comportamiento que funciona en producción, incluidas reglas que nadie ha documentado, y paralizaría las mejoras durante semanas.
5. **No hacer nada.** Sin coste inmediato, pero el hotspot seguirá creciendo y cada cambio será más arriesgado.

## Decisión

Elegimos la **opción 1, arquitectura hexagonal**, aplicada de forma incremental y con las pruebas de caracterización como red de seguridad: primero se fija el comportamiento actual (Parte E), después se extraen los puertos y adaptadores en pasos pequeños por PR (Parte G) y, por último, se vigila la dependencia entre capas con import-linter (Parte H). Es la única opción que convierte las tres «flechas rojas» del mapa en puertos que se pueden sustituir por dobles en las pruebas, sin perder el comportamiento que ya funciona.

## Consecuencias

- **Positivas:** las reglas de `reservar` y `cancelar` se prueban en milisegundos y sin Docker, incluidos los caminos que dependen de la hora; cambiar PostgreSQL o la pasarela de SMS solo afecta a su adaptador; la arquitectura se puede verificar en G0 y G1 con import-linter; el conocimiento queda en pruebas y ADR, no en una sola persona.
- **Negativas (lo que aceptamos pagar):** más archivos e indirección (puertos, adaptadores y raíz de composición) para un servicio pequeño de 431 líneas; una curva de aprendizaje para quien no conozca el patrón; y tiempo de refactorización en el que no se añaden funcionalidades.
- **Cómo sabremos si nos equivocamos (indicador y umbral):** al publicar la v1.0.0, (a) la suite unitaria debe probar las reglas de `reservar` y `cancelar` sin Docker, dentro del umbral de tiempo de RC-3 medido en la Parte G, y (b) `lint-imports` debe estar en verde con 0 contratos rotos. Si tras dos laboratorios un cambio típico de una regla de negocio obliga a tocar más de 3 archivos fuera del dominio, o los contratos se rompen y se ignoran de forma repetida, revisaremos esta decisión con una nueva ADR.
