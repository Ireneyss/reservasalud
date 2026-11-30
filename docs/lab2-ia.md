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

<!--
Si usáis IA: borrad la línea «No he usado IA.» y copiad el bloque de abajo una vez por cada uso,
numerando las entradas (## Entrada 1, ## Entrada 2…). La entrada de ejemplo sin tocar no cuenta.
Los siete campos son obligatorios; si fue solo como tutor o para la ortografía, escribid
«no aplica» en «Código recibido» y en «Evidencia de ejecución».

## Entrada N

- **Herramienta:**
- **Prompt (literal, copiado tal cual):**
- **Código recibido (el fragmento, o la ruta del archivo donde está):**
- **Dónde lo usé (parte, archivo o pregunta):**
- **Propósito (para qué lo necesitaba):**
- **Qué hace (con mis palabras; línea a línea si es corto):**
- **Evidencia de ejecución:**
-->
