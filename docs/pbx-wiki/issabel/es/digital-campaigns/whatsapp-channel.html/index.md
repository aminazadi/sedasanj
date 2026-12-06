---
title: "ConfiguraciÃ³n de un canal de Whatsappâ\x80\x8B"
source: https://ccmanual.issabel.com/es/digital-campaigns/whatsapp-channel.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# ConfiguraciÃ³n de un canal de Whatsapp [â](#configuracion-de-un-canal-de-whatsapp)

  

La integraciÃ³n de un canal de `Whatsapp` en `Issabel Contact Center` se realiza a travÃ©s de la secciÃ³n **Chat Broker** que actÃºa como intermediario. La configuraciÃ³n sigue una serie de pasos que permiten establecer el canal digital, personalizarlo y vincularlo al sitio web donde se desplegarÃ¡ el chat en vivo.

## Requisitos previos relacionados con Meta [â](#requisitos-previos-relacionados-con-meta)

Issabel Contact Center integra el canal de `WhatsApp` a travÃ©s de la **API oficial de Meta**. Esta integraciÃ³n requiere que el cliente cuente con una cuenta comercial de [Meta Business](https://business.facebook.com/) debidamente verificada, asÃ­ como acceso al portal de desarrolladores de Meta en [developers.facebook.com](https://developers.facebook.com/).   
  

Se asume que el usuario que realiza esta configuraciÃ³n:

- Entiende el proceso comercial de Meta y ha completado la verificaciÃ³n de su cuenta comercial.
- Tiene acceso para crear y administrar una aplicaciÃ³n de WhatsApp Business en la plataforma de desarrolladores de Meta.
- Cuenta con los permisos necesarios para generar tokens, configurar Webhooks y asociar nÃºmeros telefÃ³nicos a travÃ©s de la API de WhatsApp.

  
**Importante:** Issabel no gestiona procesos comerciales con Meta ni provee acceso a nÃºmeros de WhatsApp Business. El cliente debe gestionar directamente estos requisitos con Meta antes de comenzar la configuraciÃ³n tÃ©cnica en Issabel Contact Center.

## Secciones del sistema involucradas [â](#secciones-del-sistema-involucradas)

Antes de realizar la integraciÃ³n se necesita:

- 1. Acceso administrativo al panel de `Issabel PBX`.
- 2. Acceso a la configuraciÃ³n del `Contact Center` dentro de `Issabel PBX`, `Panel Manager` y `Chat Broker`.

## Pasos para configurar el canal `Whatsapp` [â](#pasos-para-configurar-el-canal-whatsapp)

Para la configuraciÃ³n de este tipo de canal digital, es necesario acceder a la interfaz de administraciÃ³n de la `PBX` con una cuenta que tenga permisos de administraciÃ³n y navegar a `Contact Center` â `Panel Manager`. TambiÃ©n es posible acceder mediante la url: `https://dominio_pbx/fop2/admin`. Una vez ahÃ­ es necesario acceder a la secciÃ³n de **Chat Broker**. En la pestaÃ±a iniciar, se debe hacer clic en aÃ±adir para agregar un canal.

![CreaciÃ³n de nuevo canal digital](/assets/chat_broker_main_interface_es.iCDN79pH.webp)

### 1. CreaciÃ³n de un nuevo canal [â](#_1-creacion-de-un-nuevo-canal)

- Asignar un nombre en el campo **Description**, por ejemplo: "Whatsapp".
- Seleccionar el tipo de canal `meta` en el campo **Provider**.

### 2. ConfiguraciÃ³n del canal de `Whatsapp` [â](#_2-configuracion-del-canal-de-whatsapp)

Se debe configurar el objeto **JSON** que define los parÃ¡metros del **template** chat:

- **PAGE\_ACCESS\_TOKEN:** Es el token permanente generado en el portal de gestiÃ³n de desarrolladores de Meta. (MÃ¡s adelante se explica cÃ³mo obtener este parÃ¡metros desde [Meta Business](https://business.facebook.com/))
- **PAGE\_ID:** Para el canal digital de `Whatsapp`, este parÃ¡metro es el identificador de nÃºmero de telÃ©fono de la aplicaciÃ³n de `meta` asociada.
- **WEBHOOK\_VERIFY\_TOKEN:** Es un token aleatorio elegido por el usuario que serÃ¡ necesario al configurar los webhooks en el portal para desarrolladores de Meta.
- **PUBLIC\_URL:** Es la URL pÃºblica de tu servidor (no es necesaria cuando al configurar un cana de `WhatsApp`)
- **DID:** Este campo debe contener el nÃºmero completo de `WhatsApp`, incluido el cÃ³digo del paÃ­s, pero sin el signo **+**.
- **Capabilities:** AquÃ­ se establece la capacidad del canal digital a crear. **sms** para el envÃ­o de mensajes de texto Ãºnicamente, **mms** para el envÃ­o de mensajes de texto y algunos medios, y **full** para permitir el envÃ­o de todo tipo de recursos por este canal (texto, audios, videos, documentos, etc).

![ParÃ¡metros principales de Whatsapp channel](/assets/whatsapp_channel_main_parameters.NCey36ER.webp)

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

## GeneraciÃ³n de Token de acceso permanente de Meta del cÃ³digo de inserciÃ³n [â](#generacion-de-token-de-acceso-permanente-de-meta-del-codigo-de-insercion)

Para todos los procesos relacionados con la configuraciÃ³n y generaciÃ³n de tokens y webhooks en para `whatsapp` en `meta` se debe tener creada una aplicaciÃ³n vÃ¡lida y verificada para el [portfolio comercial](https://www.facebook.com/business/help/1710077379203657) de la cuenta a asociar al canal digital. [MÃ¡s informaciÃ³n](https://developers.facebook.com/docs/development/create-an-app/).

Una vez que se tiene creada una app de `meta`, es necesario dirigirse a la pÃ¡gina de [Meta Business](https://business.facebook.com/), seleccionar el portfolio comercial de la cuenta a asociar, navegar a **ConfiguraciÃ³n** â **Usuarios** â **Usuarios del sistema**. AquÃ­ se mostrarÃ¡ una lista de los usuarios que tienen acceso al portfolio comercial seleccionado. De no existir usuarios, es posible crearlos asignando un nombre y rol. TambiÃ©n es posible agregar o editar su acceso.

![Usuarios del sistema Meta Business Portfolio](/assets/system_users_list.DK5RKH1B.webp)

![Agregar usuario del sistema Meta Business Portfolio](/assets/add_system_user_meta.hALlsocH.webp)

Es necesario seleccionar un usuario, y hacer click en **Generar Token**. Se desplegarÃ¡ un ventana emergente en la que se debe seguir una serie de pasos para generar el token para el canal digital de `Whatsapp`.

- **Seleccionar app:** En este paso se debe seleccionar la aplicaciÃ³n para la cual se generarÃ¡ el token.
- **Establecer expiraciÃ³n:** AquÃ­ se debe elegir si el token caducarÃ¡ despuÃ©s de 60 dÃ­as o si no tendrÃ¡ caducidad.
- **Asignar permisos:** Finalmente, se despliega una lista de permisos que el token otorgarÃ¡ al canal digital a asociar. Es necesario seleccionar la opciÃ³n **whatsapp\_business\_messaging**.
- Al hacer click en **Generar Token**, `meta` procederÃ¡ con la generaciÃ³n de un token de aucerdo con los parÃ¡metros seleccionados. Si es la primera vez que se realiza este proceso, es posible que se solicite autenticarse nuevamente por seguridad.
- Una vez generado el token, aparecerÃ¡ en la pantalla. Es necesario copiarlo y pegarlo en el campo **PAGE\_ACCESS\_TOKEN**, del **JSON** del **template** de la configuraciÃ³n del canal de `whatsapp` en `Chat Broker`.

![Seleccionar app para token](/assets/add_token_first_step_meta.OjHTVGNB.webp)

![Establecer caducidad de token](/assets/add_token_second_step_meta.hGYo_blA.webp)

![Asignar permisos en token](/assets/add_token_third_step_meta.D6IqX2e9.webp)

## ConfiguraciÃ³n de API de `Whatsapp` en `Meta` [â](#configuracion-de-api-de-whatsapp-en-meta)

En el area de configuraciÃ³n de API de `whatsapp` en `meta`, se pueden obtener parÃ¡metros importantes para para la configuraciÃ³n del canal en `Issabel Contact Center`. En primer lugar, es necesario ingresar al [Panel del Apps de Meta](https://developers.facebook.com/apps/), y seleccionar la app a configurar. Dentro de la App seleccionada, es necesario dirigirse a: **Whatsapp** â  **ConfiguraciÃ³n de la API**. AquÃ­, se tiene una lista de los nÃºmeros de telÃ©fonos asociados a la App. Es necesario seleccionar el nÃºmero que se va a asociar al canal de `Whatsapp` en `Issabel Contact Center`. El nÃºmero de telÃ©fono seleccionado es el que se debe ingresar en el campo **DID** en la configuraciÃ³n del canal en `Chat Broker`. Se mostrarÃ¡ tambiÃ©n el **identificador de nÃºmero de telÃ©fono**, cuyo valor es necesario copiar y pegar en el campo **PAGE\_ID** del **JSON** del **template** del canal en `Chat Broker`. TambiÃ©n es posible generar un token temporal con una duraciÃ³n de 24 horas que se puede colocar en el campo **PAGE\_ACCESS\_TOKEN** del **JSON** del **template** del canal, para realizar pruebas. Si ya se tiene un token permanente, no es necesario generarlo desde esta secciÃ³n.

![ConfiguraciÃ³n de la API de Whatsapp en Meta](/assets/api_configuration_meta_app.vCniq4mQ.webp)

![Identificadores de nÃºmeros de API de Whatsapp](/assets/meta_app_number_ids.nsvEV8YU.webp)

![GeneraciÃ³n de token temporal](/assets/token_generation_24_hours_meta_app.prjZUguB.webp)

## ConfiguraciÃ³n de API de `Webhooks` en `Meta` [â](#configuracion-de-api-de-webhooks-en-meta)

Cuando ya se ha creado el canal de `Whatsapp` en `Chat Broker`, es necesario copiar el `webhook` asociado para colocarlo en la secciÃ³n correspondiente de la app de `Meta`. Para esto es necesario hacer click en el botÃ³n de "compartir", ubicado al lado derecho de la lista de canales disponibles en `Chat Broker`.

![Compartir Webhook de whatsapp](/assets/share_webhook_whatsapp_channel.vUcPS_AN.webp)

Posteriormente, es necesario dirigirse al [Panel](https://developers.facebook.com/apps/) de la app asociada y navegar a: **Whatsapp** â  **Inicio rÃ¡pido**. Dentro de las opciones disponibles, se debe seleccionar la de **Condigurar webhooks**.

![Ingreso a configuraciÃ³n de webhooks](/assets/web_hook_configuration_meta_app.O09NOb0X.webp)

Desde la ventana de configuraciÃ³n de `webhooks` de `Whatsapp`, se deben configurar dos parÃ¡metros importantes:

- **URL de devoluciÃ³n de llamada:** Se refiere a la URL a la que `Meta` enviarÃ¡ los eventos. En este campo se debe colocar el enlace del webhook copiado desde el canal correspondiente creado en `Chat Broker`.
- **Token de verificaciÃ³n:** Se refiere al token creado al crear el punto de conexiÃ³n del `webhook`. En este campo se debe colocar el valor del campo **WEBHOOK\_VERIFY\_TOKEN** del **JSON** del **template** del canal.

Una vez configurados ambos parÃ¡metros, se debe hacer click en **Verificar y guardar**. Si hay errores se deben verificar que los tokens y webhooks sean correctos y repetir el proceso. De no existir errores, se deberÃ¡ mostrar como **suscrito** el campo **messages** dentro de los campos del webhook.

![ConfiguraciÃ³n de webhook whatsapp](/assets/web_hook_meta_app_setup.CIQnn_Ap.webp)

![SuscripciÃ³n de mensajes de webhook](/assets/webhook_meta_app_message_suscription.7tCKHCek.webp)

## Prueba del canal de `Whatsapp` [â](#prueba-del-canal-de-whatsapp)

- Enviar un mensaje de whatsapp al nÃºmero del canal configurado.
- Responder desde la consola de agente.
- Enviar medios dependiendo de las capabilidades configuradas del canal para verificar su correcto funcionamiento (Opcional).

![VerificaciÃ³n de funcionamiento de canal de Whatsapp](/assets/whatsapp_channel_test.RkIUU1bC.webp)

Este proceso permite la integraciÃ³n exitosa del canal de `Whatsapp` en `Issabel Contact Center`, facilitando la comunicaciÃ³n en tiempo real con los clientes. Con la configuraciÃ³n adecuada, se pueden personalizar respuestas, horarios, encuestas de satisfacciÃ³n, integraciÃ³n con CRM y la asignaciÃ³n de agentes para mejorar la atenciÃ³n y la eficiencia operativa.

  

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
