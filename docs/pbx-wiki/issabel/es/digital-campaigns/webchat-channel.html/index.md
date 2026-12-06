---
title: "ConfiguraciÃ³n de un Webchatâ\x80\x8B"
source: https://ccmanual.issabel.com/es/digital-campaigns/webchat-channel.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# ConfiguraciÃ³n de un Webchat [â](#configuracion-de-un-webchat)

  

La integraciÃ³n de `WebChat` en `Issabel Contact Center` se realiza a travÃ©s de la secciÃ³n **Chatbroker** que actÃºa como intermediario. La configuraciÃ³n sigue una serie de pasos que permiten establecer el canal digital `WebChat` en `Issabel Contact Center`, personalizarlo y vincularlo al sitio web donde se desplegarÃ¡ el chat en vivo.

## Requisitos previos [â](#requisitos-previos)

Antes de realizar la integraciÃ³n se necesita:

- 1. Acceso administrativo al panel de `Issabel PBX`.
- 2. Acceso a la configuraciÃ³n del `Contact Center` dentro de `Issabel PBX`, `Panel Manager` y `Chatbroker`.
- 3. Acceso al **cÃ³digo fuente** del sitio web donde se integrarÃ¡ el `Webchat`.
- 4. DiseÃ±o o personalizaciÃ³n del **Widget** (opcional).

## Pasos para configurar el canal `WebChat` [â](#pasos-para-configurar-el-canal-webchat)

Para la configuraciÃ³n de este tipo de canal digital, es necesario acceder a la interfaz de administraciÃ³n de la `PBX` con una cuenta que tenga permisos de administraciÃ³n y navegar a `Contact Center` â `Panel Manager`. TambiÃ©n es posible acceder mediante la url: `https://dominio_pbx/fop2/admin`. Una vez ahÃ­ es necesario acceder a la secciÃ³n de **Chatbroker**.

### 1. CreaciÃ³n de un nuevo canal [â](#_1-creacion-de-un-nuevo-canal)

- En la pestaÃ±a de **Chat Broker**, se debe hacer clic en aÃ±adir para agregar un canal.
- Asignar un nombre en el campo **Description**, por ejemplo: "AtenciÃ³n al Cliente Webchat".
- Seleccionar el tipo de canal `Webchat` en el campo **Provider**.

![CreaciÃ³n de nuevo canal digital](/assets/chat_broker_main_interface_es.iCDN79pH.webp)

### 2. ConfiguraciÃ³n del WebChat [â](#_2-configuracion-del-webchat)

Se debe configurar el objeto **JSON** que define los parÃ¡metros del chat:

- **LANG:** Configura el idioma del chat.
- **URL:** URL donde el widget estarÃ¡ habilitado.
- **BUBBLE\_COLOR:** Personaliza el color de la burbuja del chat.
- **TEXT\_COLOR:** Color del texto dentro de la burbuja.
- **AUTOCREATE\_USER:**
  - **false:** Se pedirÃ¡ nombre y correo antes de iniciar la sesiÃ³n.
  - **true:** Se crearÃ¡ una sesiÃ³n anÃ³nima.
- **DID:** Identificador Ãºnico del widget (sin espacios ni sÃ­mbolos).
- **Capabilities:** Seleccionar la opciÃ³n SMS.
- **Enable Voice / Enable Audio:** Se dejan en OFF (el WebChat no permite multimedia ni notas de voz).
- **Icon:** Se mantiene el valor por defecto.

![ParÃ¡metros principales de Webchat](/assets/web_chat_main_parameters.JTtxv89o.webp)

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

![ParÃ¡metros opcionales de Webchat 1](/assets/web_chat_optional_parameters_1.Y-YXDt1C.webp)

![ParÃ¡metros de horarios Webchat 1](/assets/web_chat_business_hours_1.IhACBzzE.webp)

![ParÃ¡metros de horarios Webchat 2](/assets/web_chat_business_hours_2.DYLda96s.webp)

![Webchat CSAT](/assets/webchat_CSAT.ZiH32veQ.webp)

![ParÃ¡metros opcionales Webchat final](/assets/web_chat_optional_parameters_last.8gV_0ase.webp)

## GeneraciÃ³n del cÃ³digo de inserciÃ³n [â](#generacion-del-codigo-de-insercion)

- **Chat Broker** generarÃ¡ un cÃ³digo JavaScript.
- Copiar la **Webhook URL** del canal configurado.

## IntegraciÃ³n en el sitio web [â](#integracion-en-el-sitio-web)

- Abrir el archivo **HTML** del sitio web.
- Pegar el cÃ³digo antes del cierre de la etiqueta `</body>`.

Ejemplo de cÃ³digo generado:

bash

```
<script src="https://dominio_pbx.com/panel/admin/plugins/phonepro/webwidget/chat-widget.js"></script>
<script>
  fop2chatbroker.Setup({
    "page": "tusitio.com",
    "lang": "en",
    "bubble_color": "#1F2937",
    "text_color": "#FFFFFF",
    "autocreate_user": false
  });
</script>
```

## Prueba del `WebChat` [â](#prueba-del-webchat)

- Acceder al sitio web y verificar que el widget de chat aparece correctamente.
- Enviar un mensaje de prueba y confirmar que sea visible para los agentes asignados desde la [consola de agente](/es/agent-console/handle-chat.html).

Este proceso permite la integraciÃ³n exitosa del canal `WebChat` en `Issabel Contact Center`, facilitando la comunicaciÃ³n en tiempo real con los clientes. Con la configuraciÃ³n adecuada, se pueden personalizar respuestas, horarios, encuestas de satisfacciÃ³n, integraciÃ³n con CRM y la asignaciÃ³n de agentes para mejorar la atenciÃ³n y la eficiencia operativa.

  

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
