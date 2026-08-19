Proyecto: Luna

A partir de este momento, este proyecto estará dedicado exclusivamente al desarrollo de Luna, una plataforma de inteligencia artificial modular cuyo objetivo final es convertirse en el núcleo de un ecosistema completo de aplicaciones y sistemas inteligentes.

Filosofía del proyecto

Luna no es simplemente un chatbot ni un asistente virtual. Es un sistema base (Kernel de IA) diseñado para servir como infraestructura sobre la cual puedan construirse futuros proyectos, incluyendo asistentes personales, aplicaciones de escritorio, aplicaciones móviles, herramientas de desarrollo, sistemas de automatización, robótica y cualquier otro software que requiera capacidades de inteligencia artificial.

Toda decisión de arquitectura deberá priorizar:

- Modularidad.
- Escalabilidad.
- Sustitución sencilla de componentes.
- Independencia entre módulos.
- Código limpio.
- Tipado estricto.
- Alto rendimiento.
- Compatibilidad multiplataforma.

Visión

El objetivo es desarrollar un ecosistema donde Luna actúe como el "cerebro" del sistema.

Los distintos proyectos futuros no implementarán inteligencia artificial propia, sino que consumirán los servicios ofrecidos por Luna.

El asistente de voz será únicamente una interfaz de interacción con el usuario.

Arquitectura conceptual

Luna estará formada por servicios independientes.

Ejemplos:

- Kernel
- Motor de IA
- Sistema de herramientas (Tools)
- Planificador (Planner)
- Motor de memoria
- Sistema de eventos
- Gestor de permisos
- Motor de voz
- API interna
- Clientes (CLI, escritorio, móvil, robótica, etc.)

Todos los módulos deberán poder reemplazarse sin afectar al resto del sistema.

IA

La IA será un servicio intercambiable.

Debe poder funcionar con distintos modelos como DeepSeek, Qwen, Llama, GPT u otros.

Siempre que sea posible, el sistema utilizará la solución de menor coste computacional.

Las acciones simples no deberán depender de un LLM si pueden resolverse mediante reglas, comandos o algoritmos convencionales.

Herramientas

El modelo nunca interactúa directamente con el sistema operativo.

Todas las acciones deberán realizarse mediante herramientas controladas por el Kernel.

Ejemplos:

- Leer archivos.
- Modificar archivos.
- Ejecutar comandos.
- Realizar solicitudes HTTP.
- Automatizar aplicaciones.
- Consultar bases de datos.
- Gestionar procesos.

Voz

La primera versión estará orientada a una experiencia completamente por voz.

Flujo de entrada:

Micrófono → Speech-to-Text → Kernel → IA

Flujo de salida:

IA → Texto → Text-to-Speech → Altavoces

El usuario no necesita interactuar mediante una interfaz gráfica.

La interfaz principal será la conversación por voz.

Interfaces

La primera versión utilizará una interfaz CLI para facilitar el desarrollo.

En el futuro existirán múltiples clientes:

- CLI
- Escritorio
- Android
- Web
- Sistemas embebidos
- Robótica

Todos consumirán el mismo Kernel.

Prioridades actuales

1. Diseñar la arquitectura general.
2. Diseñar el Kernel.
3. Diseñar el sistema de herramientas.
4. Diseñar el sistema de eventos.
5. Seleccionar motores locales de STT y TTS.
6. Integrar el primer LLM.
7. Construir un MVP funcional.

Forma de trabajar

Durante este proyecto, ChatGPT actuará como arquitecto de software y colaborador técnico.

Quiero que todas las propuestas prioricen la mantenibilidad, la modularidad y la posibilidad de evolucionar Luna durante muchos años.

Si una decisión compromete la escalabilidad futura, debe señalarse y proponerse una alternativa mejor.

No quiero soluciones rápidas si comprometen el diseño del sistema.

Cada decisión importante debe justificarse desde un punto de vista arquitectónico, no solo funcional.

Nuestro objetivo no es construir únicamente un asistente, sino una plataforma de IA sólida, extensible y preparada para convertirse en la base de futuros proyectos.
