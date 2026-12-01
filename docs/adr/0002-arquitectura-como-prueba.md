# ADR-0002: Comprobar la arquitectura con contratos de import-linter

- **Estado:** aceptada
- **Fecha:** 2026-12-01
- **Decisores:** autora del servicio y revisora asignada (code owners); Tech Lead informado

## Contexto

La ADR-0001 decidió refactorizar citas-api a puertos y adaptadores, y la Parte G lo hizo: el dominio (`citas_api.dominio`) no importa FastAPI, SQLAlchemy ni smtplib, y los casos de uso (`citas_api.aplicacion`) solo hablan con puertos. Pero esa regla, hoy, solo está escrita en una ADR y en la cabeza de quien hizo la refactorización. Bastaría un `from sqlalchemy import text` en `dominio/modelos.py`, o un import indirecto a través de otro módulo, para volver a acoplar las reglas de negocio a la tecnología sin que nadie se diera cuenta. El servicio heredado llegó a su estado (V(G) 13, hotspot 240, tres dependencias creadas dentro de la clase) precisamente así: cambio a cambio, sin que ninguna herramienta lo impidiera.

Necesitamos que la arquitectura de la ADR-0001 se compruebe sola, en segundos y en cada cambio, también cuando la dependencia prohibida llega de forma transitiva.

## Opciones consideradas

1. **Contratos de import-linter.** Tres contratos en `pyproject.toml`: capas (`api > adaptadores > aplicacion > dominio`), el dominio no importa frameworks ni infraestructura, y los casos de uso no importan tecnología. import-linter construye el grafo completo de imports, así que también detecta las dependencias transitivas, y muestra la cadena que lleva hasta el import prohibido.
2. **Revisión manual en cada PR.** No cuesta nada configurarla, pero depende de que el revisor se fije, no escala y no detecta los imports indirectos, que no aparecen en el diff del PR.
3. **Una prueba propia con el módulo `ast`.** Una prueba de pytest que recorra los archivos y busque imports prohibidos. Es posible, pero habría que programar y mantener la resolución de imports relativos y transitivos, que es justo lo que import-linter ya resuelve y prueba.
4. **No comprobarlo.** Sin coste hoy, pero la arquitectura se degradaría como la del servicio heredado.

## Decisión

Elegimos la **opción 1, import-linter**, con los tres contratos de la Parte H. Se ejecuta con `lint-imports` en G0 (hook de pre-commit) y en G1 (pipeline de cada PR), de modo que una dependencia prohibida no llega ni a la revisión. La probamos rompiéndola a propósito: dos imports prohibidos en `dominio/modelos.py` rompieron dos contratos, el del dominio y, de forma transitiva, el de los casos de uso (evidencia E11a); sin ellos, los tres contratos se cumplen (E11b).

## Consecuencias

- **Positivas:** la arquitectura de la ADR-0001 pasa a ser una prueba ejecutable que falla en segundos; se detectan las dependencias indirectas, que en una revisión manual pasarían desapercibidas; la salida explica la cadena de imports, así que el error se entiende y se corrige rápido; y es la misma idea que ArchUnit en Java, conocida en la industria.
- **Negativas (lo que aceptamos pagar):** una herramienta y una configuración más que mantener; los contratos solo ven imports estáticos (un `importlib.import_module("sqlalchemy")` dentro de una función no lo detectaría); y el riesgo de que alguien, para que pase el gate, añada excepciones con `ignore_imports` o quite un módulo de la lista sin justificarlo.
- **Cómo lo controlamos:** cualquier cambio en `[tool.importlinter]` de `pyproject.toml` pasa por PR con la aprobación de un code owner (G3), y toda excepción (`ignore_imports`) exige una ADR nueva que la justifique.
- **Cómo sabremos si nos equivocamos (indicador y umbral):** si en la v1.0.0 hay alguna excepción `ignore_imports` sin ADR, o si los contratos se rompen y se ignoran (por ejemplo, con `--no-verify`) más de una vez en un laboratorio, revisaremos esta decisión.
