# ADR-0003: Eliminar python-multipart, dependencia sin uso con 4 CVE altas

- **Estado:** aceptada
- **Fecha:** 2026-12-01
- **Decisores:** autora del servicio y revisora asignada (code owners); Tech Lead informado

## Contexto

Al activar G1, el job «G1 · SCA (Trivy)» bloqueó el PR de los gates: `requirements.txt` fija `python-multipart==0.0.17`, con cuatro vulnerabilidades de severidad alta que tienen corrección publicada; la más antigua es de 2024 (CVE-2024-53981). Dependabot, activado en el Paso A.6, encontró las mismas vulnerabilidades y abrió un PR que sube la versión.

Antes de decidir comprobamos si el código la usa:

- `grep -rn "multipart\|Form(\|UploadFile" src/` no encuentra ningún uso: citas-api solo recibe JSON.
- `git log -- requirements.in` muestra que entró en el commit `af6ec61` («wip justificantes»), y el comentario de `requirements.in` dice que era para subir justificantes médicos, una funcionalidad aplazada que nunca llegó a implementarse.
- `pip show python-multipart` no muestra ningún paquete que dependa de ella (`Required-by` vacío): ni FastAPI ni Starlette la exigen para lo que usamos.

Según la §8 del plan de ACS, una vulnerabilidad alta se corrige en 7 días.

## Opciones consideradas

1. **Actualizarla a una versión corregida** (lo que propone Dependabot). Cierra las CVE de hoy, pero mantiene en producción un paquete que no se ejecuta nunca y que seguirá recibiendo CVE nuevas que habrá que atender.
2. **Eliminarla** de `requirements.in` y regenerar el lockfile con `pip-compile`. Quita la superficie de ataque entera y no cambia el comportamiento, porque nadie la usa.
3. **Aceptar el riesgo y documentarlo**, añadiendo una excepción en Trivy. Contradice el plazo de 7 días del plan sin una razón de negocio, y una excepción en el gate se acaba olvidando.

## Decisión

Elegimos la **opción 2, eliminarla**. Una dependencia que no se usa solo aporta riesgo. Se quitan sus dos líneas de `requirements.in`, se regenera `requirements.txt` con `pip-compile --strip-extras`, se desinstala del entorno virtual para no ocultar un uso real y se comprueba que todas las pruebas siguen en verde. El PR de Dependabot se cierra sin fusionar con un enlace a esta ADR: la herramienta propone y el equipo decide.

## Consecuencias

- **Positivas:** desaparecen las cuatro CVE altas y G1 pasa a verde; el lockfile tiene una dependencia menos que vigilar; y las alertas de Dependabot se cierran solas al fusionar, porque el paquete ya no está en el lockfile.
- **Negativas (lo que aceptamos pagar):** si algún día se implementa la subida de justificantes, habrá que volver a añadirla, y ese cambio no será inmediato.
- **Cómo lo controlamos:** si se recupera esa funcionalidad, la dependencia se añade en su versión corregida más reciente, en un PR que tiene que pasar G1 (Trivy) y G3 (aprobación de un code owner), con una ADR nueva que lo justifique.
- **Cómo sabremos si nos equivocamos (indicador y umbral):** si alguna prueba o algún endpoint falla por falta de python-multipart en la v1.0.0, o si en menos de un año hay que volver a añadirla, revisaremos esta decisión.
