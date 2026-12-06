---
title: "ConfiguraciÃ³n de un canal de SMS (Twilio)â\x80\x8B"
source: https://ccmanual.issabel.com/es/digital-campaigns/sms-channel.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# ConfiguraciÃ³n de un canal de SMS (Twilio) [â](#configuracion-de-un-canal-de-sms-twilio)

  

La integraciÃ³n de un canal de `SMS` para `Twilio` en `Issabel Contact Center` se realiza a travÃ©s de la secciÃ³n **Chat Broker** que actÃºa como intermediario. La configuraciÃ³n sigue una serie de pasos que permiten establecer el canal digital, personalizarlo y vincularlo al sitio web donde se desplegarÃ¡ el chat en vivo.

## Requisitos previos [â](#requisitos-previos)

Antes de realizar la integraciÃ³n se necesita:

- 1. Acceso administrativo al panel de `Issabel PBX`.
- 2. Acceso a la configuraciÃ³n del `Contact Center` dentro de `Issabel PBX`, `Panel Manager` y `Chat Broker`.

## Pasos para configurar el canal `SMS` [â](#pasos-para-configurar-el-canal-sms)

Para la configuraciÃ³n de este tipo de canal digital, es necesario acceder a la interfaz de administraciÃ³n de la `PBX` con una cuenta que tenga permisos de administraciÃ³n y navegar a `Contact Center` â `Panel Manager`. TambiÃ©n es posible acceder mediante la url: `https://dominio_pbx/fop2/admin`. Una vez ahÃ­ es necesario acceder a la secciÃ³n de **Chat Broker**. En la pestaÃ±a iniciar, se debe hacer clic en aÃ±adir para agregar un canal.

![CreaciÃ³n de nuevo canal digital](/assets/chat_broker_main_interface_es.iCDN79pH.webp)

### 1. CreaciÃ³n de un nuevo canal [â](#_1-creacion-de-un-nuevo-canal)

- Asignar un nombre en el campo **Description**, por ejemplo: "SMS Twilio".
- Seleccionar el tipo de canal `twilio` en el campo **Provider**.

### 2. ConfiguraciÃ³n del canal de `SMS` para `Twilio` [â](#_2-configuracion-del-canal-de-sms-para-twilio)

Se debe configurar el objeto **JSON** que define los parÃ¡metros del **template** chat.

- **TWILIO\_ACCOUNT\_SID** y **TWILIO\_AUTH\_TOKEN** son las credenciales API de Twilio. Es posible encontrarlas en el dashboard de la cuenta de Twilio a vincular.
- **PUBLIC\_URL:** Se refiere a la URL de la PBX de `Issabel`.
- **DID:** Este campo debe contener el nÃºmero completo de telÃ©fono de `Twilio` a vincular, incluido el cÃ³digo del paÃ­s, y el signo **+**.
- **Capabilities:** AquÃ­ se establece la capacidad del canal digital a crear. **sms** para el envÃ­o de mensajes de texto Ãºnicamente, y **mms** para el envÃ­o de mensajes de texto y algunos medios simples

![ParÃ¡metros principales de SMS Twilio channel](/assets/twilio_channel_config.hyNl2zZm.webp)

![Credenciales de cuenta de Twilio](/assets/account_credentials_twilio.3JifVYfg.webp)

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

![ParÃ¡metros opcionales de canal 1](/assets/web_chat_optional_parameters_1.Y-YXDt1C.webp)

![ParÃ¡metros de horarios canal 1](/assets/web_chat_business_hours_1.IhACBzzE.webp)

![ParÃ¡metros de horarios canal 2](/assets/web_chat_business_hours_2.DYLda96s.webp)

![CSAT](/assets/webchat_CSAT.ZiH32veQ.webp)

![ParÃ¡metros opcionales canal final](/assets/web_chat_optional_parameters_last.8gV_0ase.webp)

## ConfiguraciÃ³n de `Webhook` en `Twilio` [â](#configuracion-de-webhook-en-twilio)

Cuando ya se ha creado el canal de `SMS` para `Twilio` en `Chat Broker`, es necesario copiar el `webhook` asociado para colocarlo en la secciÃ³n correspondiente de la cuenta asociada de `Twilio`. Para esto es necesario hacer click en el botÃ³n de "compartir", ubicado al lado derecho de la lista de canales disponibles en `Chat Broker`.

![Compartir Webhook de SMS Twilio](/assets/sms_share_webhook.oiU1ajqU.webp)

Posteriormente, es necesario dirigirse al dashboard de la cuenta de Twilio vinculada y navega a: **Phone Numbers** â  **Manage** â  **Active Numbers**. Se desplegarÃ¡ una lista de los nÃºmeros de telÃ©fono activos disponibles dentro de la cuenta. Es necesario seleccionar el que corresponda al canal digital creado previamente. Dentro de la configuraciÃ³n del nÃºmero de telÃ©fono seleccionado, en la parte inferior se tiene una secciÃ³n en la que se debe pegar el webhook copiado en el `Chat Broker` y guardar los cambios. Con esto el sistema de Twilio podrÃ¡ recibir mensajes y direccionarlos a la `PBX`. En el caso de envÃ­o de mensajes, para nÃºmeros de Estados Unidos es necesario completar un proceso de registro y verificaciÃ³n de nÃºmero **A2P**. [Ver mÃ¡s](https://help.twilio.com/articles/1260800720410-What-is-A2P-10DLC).

![ConfiguraciÃ³n de webhook Twilio](/assets/sms_webhook_twilio.yEBGnX2M.webp)

## Prueba del canal de `SMS` con `Twilio` [â](#prueba-del-canal-de-sms-con-twilio)

- Enviar un mensaje de `SMS` al nÃºmero del canal configurado.
- Responder desde la consola de agente.
- Enviar medios dependiendo de las capabilidades configuradas del canal para verificar su correcto funcionamiento (Opcional).

![VerificaciÃ³n de funcionamiento de canal de SMS en Twilio](/assets/sms_twilio_test_message.ZLvW3GaJ.webp)

Este proceso permite la integraciÃ³n exitosa del canal de `SMS` para `Twilio` en `Issabel Contact Center`, facilitando la comunicaciÃ³n en tiempo real con los clientes. Con la configuraciÃ³n adecuada, se pueden personalizar respuestas, horarios, encuestas de satisfacciÃ³n, integraciÃ³n con CRM y la asignaciÃ³n de agentes para mejorar la atenciÃ³n y la eficiencia operativa.

  

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
