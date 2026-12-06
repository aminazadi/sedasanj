---
title: "CreaciÃ³n de formularios en Scripterâ\x80\x8B"
source: https://ccmanual.issabel.com/es/previous-setup/create-scripts.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# CreaciÃ³n de formularios en Scripter [â](#creacion-de-formularios-en-scripter)

  

`Scripter` es una herramienta que permite crear Ã¡rboles de decisiones interactivos, encuestas, formularios dinÃ¡micos o tutoriales basados ââen la web. Los datos recopilados se pueden guardar en cualquier sistema que tenga una API RESTFul, y se pueden recopilar datos dinÃ¡micos desde herramientas web remotas que ofrezcan APIs basadas en web. Es posible integrarlo a `Issabel Contact Center` mediante una licencia de pago.

## CreaciÃ³n de un `Script` [â](#creacion-de-un-script)

Para la configuraciÃ³n de `scripts`, es necesario acceder a la interfaz de administraciÃ³n de la `PBX` con una cuenta que tenga permisos de administraciÃ³n y navegar a `Contact Center` â `Panel Manager`. TambiÃ©n es posible acceder mediante la url: `https://dominio_pbx/fop2/admin`. Una vez ahÃ­ es necesario acceder a la secciÃ³n de **Scripter**. AquÃ­, se tiene una lista de los formularios, asÃ­ como opciones para crear o editar registros. Para agregar un nuevo `script` se debe hacer click en el botÃ³n **AÃ±adir (Add)**. Crear formularios es sencillo: cada vez que se crea un nodo, se tiene una pestaÃ±a de **Entrada de datos**, donde es posible agregar campos de formulario a ese nodo en particular. Todos los campos de **entrada de datos** se enumerarÃ¡n al final del contenido del nodo y antes de la pregunta o las respuestas que se puedan haber definido.

![Lista de scripts creados](/assets/scripts_list.nF41nJDd.webp)

![Agregar un nuevo script](/assets/add_script.HlGyFSwy.webp)

## ConfiguraciÃ³n de nodos de entrada de datos [â](#configuracion-de-nodos-de-entrada-de-datos)

Cuando ya se tiene un `script` creado, es posible acceder a la ediciÃ³n de sus nodos desde la lista de `scripts`. En el registro a modificar se debe hacer click en **Editar Nodos**. Para un nuevo `script`. Es necesario agregar o modificar nodos segÃºn se requiera.

![Editar nodos](/assets/edit_notes_script_in_list.Bb_7j5Nr.webp)

![Agregar registro de nodos](/assets/nodes_list.zB0dVkkr.webp)

Para esto, al hacer click en AÃ±adir, se muestra un formulario para registrar el contenido del nodo. Tener un nodo de tipo pregunta permite vincularlo con otro. Para crear un formulario para ingresar datos, se debe hacer clic en la pestaÃ±a **Entrada de datos** como se muestra a continuaciÃ³n:

![PestaÃ±a de entrada de datos en nodos](/assets/data_entry_field_access.AQYqt0HB.webp)

Se mostrarÃ¡ una ventana emergente con los datos de configuraciÃ³n del campo a agregar. Se tienen los siguientes parÃ¡metros:

- **Tipo de campo (Field Type):** Se refiere al tipo de data que se va a asingar al nuevo campo. Las opciones disponibles son: Texto de una sola lÃ­nea, Texto multilÃ­nea, NÃºmero, Fecha, Check box, Radio Buttons, List Box, Hidden, Likert Scale, Rating 0-10, Webhook Lookup
- **Nombre de variable (Variable name):** Se refiere al nombre asignado a la variable correspondiente al campo que se va a crear. Las variables se pueden pasar a otros sistemas con los que se estÃ¡ integrando a travÃ©s de API o Webhook.
- **Etiqueta o marcador de posiciÃ³n (Label /Placeholder):** AquÃ­ se etiqueta este campo para los usuarios finales. Las etiquetas aparecen fuera del cuadro de ediciÃ³n y los marcadores de posiciÃ³n dentro.
- TambiÃ©n es posible establecer si el campo va a requerir de una respuesta de manera obligatoria

Es importante tomar en cuenta algunas consideraciones: las escalas Likert se utilizan ampliamente para medir actitudes y opiniones con mayor precisiÃ³n que una simple pregunta de "sÃ­/no". Su configuraciÃ³n es un poco mÃ¡s compleja que las entradas de una sola lÃ­nea. La etiqueta serÃ¡ la pregunta que el usuario va a responder. TambiÃ©n, se tienen Temas y Valores. Es necesario introducirlos uno por lÃ­nea (sin dejar una lÃ­nea vacÃ­a al final, ya que se mostrarÃ¡ como un tema o valor vacÃ­o).

![Agregar campo de entrada de datos](/assets/field_parameters_entry_data_script.ZWD4jMi8.webp)

![Campo de datos de tipo escala de Likert](/assets/add_field_liker_scale_scripts.Z0ZsAOUt.webp)

Una vez configurados los campos del nodo, es necesario agregar una opciÃ³n para terminar el flujo del `script`. Para esto, primero es necesario hacer clic en la pestaÃ±a **Respuestas**, y luego en el botÃ³n **Agregar respuesta**. En la respuesta a configurar, se debe asignar un texto, un enlace de seguimiento, que se refiere al destino de la respuesta (aquÃ­ se puede elegir una opciÃ³n para que el destino sea un nuevo nodo a crear, o seleccionar de la lista de otros nodos existentes), y una calificaciÃ³n.

![Agregar respuesta con destino a otro nodo](/assets/add_answer_node_script.4GxYIctq.webp)

![Agregar respuesta con destino a otro nodo](/assets/new_node_from_previous_node_script.0OTk7m1a.webp)

En el contenido de un nodo, es posible agregar variables contenidas entre {}, para que sea renderizado el contenido de la variable al ser llenado el formulario, haciÃ©ndolo mÃ¡s interactivo y personalizado. Para que al finalizar un nodo se realicen acciones avanzadas, como guardar la informaciÃ³n, se puede configurar la pestaÃ±a de **Web Hook**. AhÃ­, se debe seleccionar una plantilla de API. Al final, siempre es importante guardar los cambios del nodo.

![agregar acciones avanzadas en nodos](/assets/web_hook_node_script.5XOhAwza.webp)

En la lista de nodos, se puede realizar un preview del flujo creado para verificar su funcionamiento. A su vez, desde la lista de `scripts` disponibles, se puede observar los datos que han sido guardados (si aplica). Los `scripts` pueden ser asignados a las campaÃ±as dentro de su configuraciÃ³n segÃºn sea necesario.

![Acceso a preview de nodo](/assets/preview_nodes_script_list.wJLLTmba.webp)

![Preview de nodo](/assets/preview_nodes_script.LOHYbVRe.webp)

![Acceso a datos guardados en scripts](/assets/stored_data_access_scripts.rNuK15FN.webp)

Los `scripts` forman una herramienta esencial para optimizar las operaciones del call center, adaptÃ¡ndose a las distintas metas y dinÃ¡micas de las campaÃ±as configuradas.

  

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
