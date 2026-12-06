---
title: "CÃ³mo hacer IVR reverso y campaÃ±as automÃ¡ticas con Scripterâ\x80\x8B"
source: https://ccmanual.issabel.com/es/previous-setup/create-reverse-ivr.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# CÃ³mo hacer IVR reverso y campaÃ±as automÃ¡ticas con Scripter [â](#como-hacer-ivr-reverso-y-campanas-automaticas-con-scripter)

  

Una de las funciones de `Scripter` en `Issabel Contact Center` es la posibilidad de crear plantillas telefÃ³nicas que permiten realizar encuestas telefÃ³nicas automatizadas integradas con la `PBX`. Esta potente funciÃ³n permite realizar automÃ¡ticamente una encuesta de satisfacciÃ³n del cliente al usuario despuÃ©s de que el agente cuelgue la llamada, mediante la configuraciÃ³n de **Continuar en cola** de la `PBX`. Es posible utilizar el almacenamiento integrado de `Scripter` para ver los resultados o realizar una integraciÃ³n visual con `Asternic Call Center Stats` para ver el rendimiento, las mÃ©tricas y las grabaciones en los informes correspondientes. De la misma manera a travÃ©s de esta funcionalidad, es posible crear campaÃ±as automÃ¡ticas que sigan un flujo de un `script` especÃ­fico para realizar encuestas sin necesidad de agentes.

## CreaciÃ³n de un `Script` para encuestas [â](#creacion-de-un-script-para-encuestas)

En el siguiente ejemplo se muestra como crear un `script` para realizar la encuesta de satisfacciÃ³n del cliente. En este caso, la encuesta pedirÃ¡ a los usuarios que califiquen el rendimiento del agente y su satisfacciÃ³n general en una escala del 1 al 5, siendo 1 la puntuaciÃ³n mÃ¡s baja y 5 la mÃ¡s alta. Para esto, es necesario acceder a la interfaz de administraciÃ³n de la `PBX` con una cuenta que tenga permisos de administraciÃ³n y navegar a `Contact Center` â `Panel Manager`. TambiÃ©n es posible acceder mediante la url: `https://dominio_pbx/fop2/admin`. Una vez ahÃ­ es necesario acceder a la secciÃ³n de **Scripter**. AquÃ­, se tiene una lista de los formularios, asÃ­ como opciones para crear o editar registros. Para agregar un nuevo canal se debe hacer click en el botÃ³n **AÃ±adir (Add)**.

![Lista de scripts creados](/assets/scripts_list.nF41nJDd.webp)

![Agregar un nuevo script para encuesta de satisfacciÃ³n](/assets/create_survey_script.6mOVU4IJ.webp)

## ConfiguraciÃ³n de nodos de `script` [â](#configuracion-de-nodos-de-script)

Cuando ya se tiene un `script` creado, se debe hacer click en el botÃ³n **Editar nodos para** comenzar a crear las preguntas del mismo. Una vez dentro de la pantalla de ediciÃ³n de nodos, se debe hacer clic en el botÃ³n **AÃ±adir (Add)** para crear el primer nodo.

![Editar nodos](/assets/edit_nodes_access_survey_script.Eg-p8ydY.webp)

![Agregar registro de nodos](/assets/add_node_survey_script.Q2cA1aT6.webp)

Se abrirÃ¡ el formulario de creaciÃ³n de nodo. Se debe completar los campos bÃ¡sicos. Para una encuesta, es necesario eleccionar el tipo **Pregunta**, ya que se solicitarÃ¡ al usuario que ingrese datos, luego se debe configurar los campos **TÃ­tulo** y **Pregunta**. El campo **Pregunta** es indicativo. El campo **TÃ­tulo** se utilizarÃ¡ como campo de base de datos al almacenar los resultados, asÃ­ que es importante asegurarse de seleccionar un tÃ­tulo relevante para la informaciÃ³n que se desea recopilar en la encuesta. Se debe utilizar tÃ­tulo descriptivo que actÃºe como un nombre de campo.  
 Ahora, se necesitan agregar las respuestas disponibles que el cliente pueda ingresar desde su telÃ©fono, por lo que se debe hacer clic en el botÃ³n **Agregar respuesta** el nÃºmero de veces correspondientes al nÃºmero de respuestas requeridas. DespuÃ©s de que aparezcan las campos para las respuestas, es necesario completar completar los valores correspondientes. El campo **Texto** es indicativo; se puede usarlo para escribir la instrucciÃ³n de voz para la opciÃ³n. El valor es el valor real que se guardarÃ¡ en base de datos. Una vez agregadas las respuestas permitidas, se debe guardar el nodo.  
 Una vez guardado el nodo en la base de datos, se puede grabar o subir indicaciones de audio (no es posible hacerlo antes de guardar el nodo, por lo que primero se debe guardarlo y luego editarlo para subirlo o grabarlo). En cuanto a la grabaciÃ³n, se puede realizar una en ese momento o subir un archivo de audio previamente grabado. Al revisar que todo estÃ© configurado correctamente, se debe guardar nuevamente el nodo. Se pueden agregar los nodos (que en este caso corresponden a preguntas) segÃºn se requiera. Al finalizar es necesario recargar el panel para que el script se pueda integrar con la `PBX`.

![EdiciÃ³n de nodo de encuesta](/assets/add_record_node_survey_script.sFGox4yI.webp)

![Agregar respuestas de nodo de encuesta](/assets/add_answers_node_survey_script.62XNtxoo.webp)

![Reload panel](/assets/reload_panel_survey_script.C94yXt22.webp)

## IntegraciÃ³n con la `PBX` [â](#integracion-con-la-pbx)

Una vez que se tiene el formulario de la encuesta, se puede integrarla en una cola y usarla en plan de marcado de `Issabel`. Esto es muy sencillo, ya que el `Scripter` crearÃ¡ un destino personalizado que se puede utilizar desde la configuraciÃ³n de `Issabel` para acceder a la encuesta en cuestiÃ³n.  
 En este caso, si se quiere enviar a los clientes directamente a la encuesta una vez finalizada una llamada en cola. se debe acceder a la cola en cuestiÃ³n en la `PBX`, navegando a `ConfiguraciÃ³n PBX` â `Aplicaciones` â `Colas` y seleccionar la cola correspondiente. [Ver mÃ¡s sobre configuraciÃ³n de colas](/es/pbx-setup/queues.html).  
 En la ediciÃ³n de la una cola existente en la secciÃ³n de **destino de continuaciÃ³n de cola**, se debe seleccionar la opciÃ³n **destino personalizado**, y asignar el `script` previamente creado. Esto redireccionarÃ¡ a los usuarios de la cola hacia el `script` al finalizar las llamadas.

![ContinuaciÃ³n de destino en cola hacia script](/assets/queue_survey_script_after_call.vNv8vQOX.webp)

## ConfiguraciÃ³n de campaÃ±a automÃ¡tica [â](#configuracion-de-campana-automatica)

Es posible utilizar los `scripts` para asignarlos a campaÃ±as automÃ¡ticas que no necesiten agentes. Esto sirve en los casos en los que se requiera reunir informaciÃ³n con base en una serie de preguntas predefinidas que puedan ser presentadas a los usuarios sin necesidad de tener la guÃ­a de una agente humano.  
 En primer lugar, es necesario [crear](/es/previous-setup/create-reverse-ivr.html#creacion-de-un-script-para-encuestas) y [configurar un script](/es/previous-setup/create-reverse-ivr.html#configuracion-de-nodos-de-script-) con las preguntas y flujo para la campaÃ±a automÃ¡tica. DespuÃ©s, se debe acceder a la cola en cuestiÃ³n en la `PBX`, navegando a `ConfiguraciÃ³n PBX` â `Aplicaciones` â `Colas` y crear una nueva cola. [Ver mÃ¡s sobre configuraciÃ³n de colas](/es/pbx-setup/queues.html).  
 En la cola creada, no se deden asignar agentes estÃ¡ticos ni dinÃ¡micos. En los campos **Destino en caso de fallo** y **destino de continuaciÃ³n de la cola**, se debe seleccionar la opciÃ³n **destino personalizado**, y asignar el `script` previamente creado. Esto redireccionarÃ¡ a los usuarios de la cola hacia el `script` al momento en que las llamadas sean contestadas.

![Destino en caso de fallo hacia script](/assets/fail_over_destination_survey_script_setup.fsBJOpMp.webp)

![ContinuaciÃ³n de destino en cola hacia script](/assets/queue_survey_script_after_call.vNv8vQOX.webp)

Ahora, se debe crear una nueva [campaÃ±a](/es/voice-campaigns/campaign-setup.html), y en los campos de **destino** y **destino AMD**, se debe seleccionar la cola previamente creada.

![ConfiguraciÃ³n de campaÃ±a automÃ¡tica](/assets/automatic_campaign_survey_script.7MXtuLGE.webp)

## RevisiÃ³n de resultados de encuesta [â](#revision-de-resultados-de-encuesta)

Una vez finalizada la encuesta correspondiente a un `script` ya sea como destino posterior a la llamada dentro de una cola, o dentro de una campaÃ±a automÃ¡tica. Todas las respuestas se guardarÃ¡n de forma predeterminada en la base de datos de Scripter. se puede visualizar estor resultados en el botÃ³n correspondiente del `script` en cuestiÃ³n. Estos resultados puedes ser exportados en formato PDF, Excel o CSV con los botones de la barra de herramientas.  
 Si tambiÃ©n se tiene instalado [Asternic Call Center Stats PRO](https://www.asternic.net/), es posible relacionar estos resultados con otras mÃ©tricas de la cola, incluyendo enlaces a grabaciones que le permitirÃ¡n revisar la llamada y evaluar por quÃ© un cliente podrÃ­a no estar satisfecho. La integraciÃ³n con Asternic se explicarÃ¡ en los siguientes pasos.

![agregar acciones avanzadas en nodos](/assets/survey_script_data_access.oJaIA-_4.webp)

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
