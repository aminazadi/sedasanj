---
title: "ConfiguraciÃ³n de un canal de Telegramâ\x80\x8B"
source: https://ccmanual.issabel.com/es/digital-campaigns/telegram-channel.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# ConfiguraciÃ³n de un canal de Telegram [â](#configuracion-de-un-canal-de-telegram)

  

La integraciÃ³n de `Telegram` en `Issabel Contact Center` se realiza a travÃ©s de la secciÃ³n **Chatbroker** que actÃºa como intermediario. La configuraciÃ³n sigue una serie de pasos determinados

## Requisitos previos [â](#requisitos-previos)

Antes de realizar la integraciÃ³n se necesita:

- 1. Acceso administrativo al panel de `Issabel PBX`.
- 2. Acceso a la configuraciÃ³n del `Contact Center` dentro de `Issabel PBX`, `Panel Manager` y `Chatbroker`.
- 3. Cuenta de Telegram.

## ConfiguraciÃ³n en `Telegram` [â](#configuracion-en-telegram)

En primer lugar es necesario crear un bot desde una cuenta de `Telegram`. Para esto se deben seguir los siguientes pasos:

- 1. Abrir `Telegram` en un dispositivo y buscar por el bot denominado **@BotFather**. Es posible buscarlo en la barra lateral o acceder a este a travÃ©s del siguiente enlace: <https://telegram.me/BotFather>.
- 2. Empezar una conversaciÃ³n con el bot con el comando `/start` para iniciar la configuraciÃ³n de un nuevo bot. En las versiones mÃ¡s actuales aparece un botÃ³n para iniciar la conversiÃ³n y configuraciÃ³n.
  - Para obtener mÃ¡s informaciÃ³n acerca de los bots de `Telegram` se puede acceder al siguiente enlace: <https://core.telegram.org/bots>.
  - Para acceder al manual de la API de los bots de `Telegram` se puede acceder al siguiente enlace: <https://core.telegram.org/bots/api>.
  - El bot mostrarÃ¡ una lista de opciones de acciones que se pueden realizar. En este punto se debe ingresar el comando `newbot` para crear un nuevo bot de `Telegram`.
- 3. Ingresar un nombre para el bot a crear
- 4. Ingresar un nombre de usuario para el bot a crear. El nombre de usuario no puede contener espacios y debe terminar con la palabra "bot".
- El sistema generarÃ¡ un toker de acceso Ãºnico el cual se debe copiar para ingresarlo en el canal a crear desde el `Panel Manager` de `Issabel Contact Center`.

![Acceso a BotFather](/assets/bot_father_access.Fo2ylUPR.webp)

![Opciones de BotFather](/assets/bot_father_options.GTcPqXVW.webp)

![CreaciÃ³n de Bot Telegram](/assets/bot_creation_telegram.wowX3aRg.webp)

## Pasos para configurar el canal de `Telegram` [â](#pasos-para-configurar-el-canal-de-telegram)

Para la configuraciÃ³n de este tipo de canal digital, es necesario acceder a la interfaz de administraciÃ³n de la `PBX` con una cuenta que tenga permisos de administraciÃ³n y navegar a `Contact Center` â `Panel Manager`. TambiÃ©n es posible acceder mediante la url: `https://dominio_pbx/fop2/admin`. Una vez ahÃ­ es necesario acceder a la secciÃ³n de **Chatbroker**.

### 1. CreaciÃ³n de un nuevo canal [â](#_1-creacion-de-un-nuevo-canal)

- En la pestaÃ±a de **Chat Broker**, se debe hacer clic en aÃ±adir para agregar un canal.
- Asignar un nombre en el campo **Description**, por ejemplo: "Telegram".
- Seleccionar el tipo de canal `Telagram` en el campo **Provider**.

![CreaciÃ³n de nuevo canal digital](/assets/chat_broker_main_interface_es.iCDN79pH.webp)

### 2. ConfiguraciÃ³n del canal de `Telegram` [â](#_2-configuracion-del-canal-de-telegram)

Se debe configurar el objeto **JSON** que define el parÃ¡metro del canal:

- **BOT\_TOKEN:** Se refiere al token de acceso Ãºnico generado por **BotFather** al configurar un nuevo bot desde `Telegram`.

En el campo **DID** se puede ingresar el nombre de bot creado en `Telegram`.   
 Es importante tener en cuenta que la integraciÃ³n con `Telegram` no soporta llamadas de voz, pero si permite enviar y recibir mensajes de audio. Por lo tanto, es recomendable deshabilitar el campo **Enable Voice** y habilitar el campo **Enable Audio**  
 En la section de **Capabilities** es necesario seleccionar la opciÃ³n **full** para permitir el envÃ­o de audios, imÃ¡genes y documentos como datos adjuntos en el canal a crear.

![ConfiguraciÃ³n de canal de Telegram](/assets/chat_broker_telegram_setup.10zL-wim.webp)

### 3. ConfiguraciÃ³n adicional [â](#_3-configuracion-adicional)

**CRM**  
 Se puede asociar un CRM externo para gestionar las interacciones con los clientes.   
**Mensaje de Bienvenida**  
 Se personaliza en el campo **AutoReply**, por ejemplo:   
 "Â¡Hola! Â¿CÃ³mo podemos ayudarte hoy?"   
**Horarios de atenciÃ³n**

- Activar el campo **Habilitar horario laboral**.
- Configurar los dÃ­as y horarios en la opciÃ³n **Administrar.**.
- Permite enviar respuestas automÃ¡ticas cuando el chat estÃ¡ fuera de horario.

**Encuesta de SatisfacciÃ³n**

- Activar **Enable CSAT en ON**.
- Personalizar las preguntas de evaluaciÃ³n como:
  - **CSAT Survey Message:** EvaluaciÃ³n del agente.
  - **CSAT Feedback Message:** Solicitud de retroalimentaciÃ³n.
  - **CSAT Bye Message:** Mensaje de despedida.
  - **CSAT Inactive Close Message:** Cierre por inactividad.

**Etiquetas de CalificaciÃ³n**

- Se pueden agregar etiquetas como: **Soporte**, **AsesorÃ­a**, **Ventas**, **SPAM**, **No\_Deseado**, etc.
- Si una etiqueta contiene espacios, usar guion bajo: **No\_Deseado**.

**AsignaciÃ³n de Agentes**

- Se configuran los grupos de extensiones en **Service Group**.
- Se puede asignar atenciÃ³n a:
  - Todas las extensiones.
  - Un grupo especÃ­fico de agentes.

**ConfiguraciÃ³n de un Bot**

- `Issabel Contact Center` tiene un Bot interactivo para flujos conversacionales.
- Se puede configurar un bot externo con la URL en el campo Bot URL.
- Si no se usa bot, dejar el valor predeterminado **None**.

![ParÃ¡metros opcionales de chat 1](/assets/web_chat_optional_parameters_1.Y-YXDt1C.webp)

![ParÃ¡metros de horarios chat 1](/assets/web_chat_business_hours_1.IhACBzzE.webp)

![ParÃ¡metros de horarios chat 2](/assets/web_chat_business_hours_2.DYLda96s.webp)

![Chat CSAT](/assets/webchat_CSAT.ZiH32veQ.webp)

![ParÃ¡metros opcionales chat final](/assets/web_chat_optional_parameters_last.8gV_0ase.webp)

## Prueba del canal de `Telegram` [â](#prueba-del-canal-de-telegram)

- Enviar un mensaje de prueba y confirmar que la conversariÃ³n ingrese y sea visible para los agentes asignados desde la [consola de agente](/es/agent-console/handle-chat.html).
- Para configuraciones adicionales del bot se recomienda revisar la documentaciÃ³n de bots de `Telegram`.

Este proceso permite la integraciÃ³n exitosa del canal `Telegram` en `Issabel Contact Center`, facilitando la comunicaciÃ³n en tiempo real con los clientes. Con la configuraciÃ³n adecuada, se pueden personalizar respuestas, horarios, encuestas de satisfacciÃ³n, integraciÃ³n con CRM y la asignaciÃ³n de agentes para mejorar la atenciÃ³n y la eficiencia operativa.

  

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
