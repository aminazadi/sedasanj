---
title: "Acerca de la secciÃ³n Chat Brokerâ\x80\x8B"
source: https://ccmanual.issabel.com/es/control-panel-review/about-chat-broker-section.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Acerca de la secciÃ³n Chat Broker [â](#acerca-de-la-seccion-chat-broker)

  

El `Chat Broker` es un componente integral del `Issabel Contact Center`, estÃ¡ diseÃ±ado para manejar y centralizar la mensajerÃ­a instantÃ¡nea entre agentes y clientes, facilitando la comunicaciÃ³n en mÃºltiples canales desde una Ãºnica interfaz.

![Interfaz principal de ChatBroker](/assets/chat_broker_main_interface_es.iCDN79pH.webp)

## Funcionalidades de `Chat Broker` de `Issabel Contact Center` [â](#funcionalidades-de-chat-broker-de-issabel-contact-center)

**1. GestiÃ³n Centralizada de Chats:**  

- El `Chat Broker` permite a los agentes gestionar chats de mÃºltiples canales (como WhatsApp, Facebook Messenger, Telegram, y mÃ¡s) desde la interfaz de `Issabel Contact Center`, centralizando la comunicaciÃ³n en un solo lugar.

**2. Soporte Multicanal:**  

- El `Chat Broker` estÃ¡ diseÃ±ado para integrarse con diferentes plataformas de mensajerÃ­a, permitiendo que los agentes reciban y respondan mensajes de varios canales de forma simultÃ¡nea, mejorando la eficiencia y la capacidad de respuesta.

**3. Enrutamiento de Mensajes:**  

- Los mensajes entrantes se enrutan automÃ¡ticamente al agente adecuado o al grupo de agentes, basado en criterios predefinidos, como disponibilidad, habilidades, o la carga de trabajo actual. Esto asegura que cada cliente reciba una atenciÃ³n rÃ¡pida y adecuada.

**4. Historial de Conversaciones:**  

- El `Chat Broker` mantiene un registro completo de todas las interacciones, permitiendo a los agentes y administradores revisar el historial de conversaciones en cualquier momento. Esto es Ãºtil para el seguimiento, anÃ¡lisis y resoluciÃ³n de problemas.

**5. Notificaciones en Tiempo Real:**  

- Los agentes reciben notificaciones en tiempo real de los mensajes entrantes, lo que permite una respuesta rÃ¡pida y eficiente a las consultas de los clientes.

**6. IntegraciÃ³n con CRM y Otros Sistemas:**  

- El `Chat Broker` puede integrarse con sistemas CRM y otras herramientas de gestiÃ³n, permitiendo un flujo de trabajo mÃ¡s coherente y eficiente. Esta integraciÃ³n facilita el acceso a la informaciÃ³n del cliente durante una conversaciÃ³n, mejorando la calidad del servicio.

**7. Panel de SupervisiÃ³n y AnÃ¡lisis:**  

- Los supervisores pueden monitorear la actividad del chat en tiempo real, revisar mÃ©tricas clave, y generar informes para analizar el rendimiento de los agentes y la eficiencia del canal de mensajerÃ­a.

**8. ConfiguraciÃ³n Personalizable:**  

- Las reglas de enrutamiento, las respuestas automÃ¡ticas, y otras configuraciones pueden personalizarse segÃºn las necesidades especÃ­ficas del negocio, asegurando que el sistema se adapte a los flujos de trabajo y requerimientos del equipo de soporte.

## Beneficios del `Chat Broker` en `Issabel Contact Center` [â](#beneficios-del-chat-broker-en-issabel-contact-center)

- **Eficiencia Operativa:** Centraliza la gestiÃ³n de chats en mÃºltiples canales, reduciendo la necesidad de cambiar entre diferentes aplicaciones.
- **Mejora de la Experiencia del Cliente:** Asegura que las consultas se manejen de manera rÃ¡pida y por el agente mÃ¡s adecuado, mejorando la satisfacciÃ³n del cliente.
- **AnÃ¡lisis y SupervisiÃ³n:** Proporciona herramientas para monitorear y analizar el rendimiento, lo que ayuda en la toma de decisiones basada en datos.

El `Chat Broker` de `Issabel Contact Center` es una herramienta poderosa para cualquier organizaciÃ³n que maneje mÃºltiples canales de comunicaciÃ³n digital, proporcionando una soluciÃ³n unificada para gestionar eficientemente la interacciÃ³n con los clientes y mejorar la productividad del equipo de soporte.

## Acceso a `Chat Broker` [â](#acceso-a-chat-broker)

Para ingresar a `Chat Broker` primero es necesario ingresar a la interfaz web de administracieon de la `PBX` y navegar a: `Contact Center` â `Panel Manager`. TambiÃ©n es posible entrar por el url: `https://dominio_pbx/fop2/admin`. Se desplegara la ventana con el menÃº de opciones para la configuraciÃ³n de varios aspectos del `Contact Center`. En las opciones de lado izquierdo, se debe navegar hasta encontrar la opciÃ³n `Chat Broker` y seleccionarla. Este mÃ³dulo cuenta con tres pestaÃ±as: `Chat Broker`, `Respuestas rÃ¡pidas`, y `Agentes de Chat Bot`.

## PestaÃ±a `Chat Broker` [â](#pestana-chat-broker)

La primera funciÃ³n, `Chat Broker`, es la pantalla principal al momento de elegir la opciÃ³n dentro de las opciones del Panel Manager. AquÃ­ es donde se agregan las conexiones a los distintos canales digitales que ofrece la plataforma. Tambien muestra el listado de canales configurados mostrando la siguiente informaciÃ³n.   
 Al hacer hacer clic en el botÃ³n para agregar un nuevo elemento a lista, se desplegarÃ¡ un formulario, cuyos mÃ¡s importantes parÃ¡metros se describe a continuaciÃ³n:   

- **DescripciÃ³n:** Indica el nombre con el que vamos a identificar el canal en el sistema.
- **Proveedor:** El nombre del servicio (Meta,Telegram, etc).
- **DID:** NÃºmero de telefono o identificador, esto depende del tipo de canal a configurar.
- **Webhook:** URL del webhook que proporciona Chat Broker para conectar las interacciones de los canales digitales hacia Issabel Contact Center.

  
 Cuando se agreguen elementos se mostrarÃ¡n en la lista correspondiente.

![Formulario de agregar registro de Chat Broker 1](/assets/chat_broker_add_record_1_es.tvUht0RR.webp)

![Formulario de agregar registro de Chat Broker 2](/assets/chat_broker_add_record_2_es.38weTgfb.webp)

![Lista de registros de Chat Broker](/assets/chat_broker_records_list_es.PZC0sacO.webp)

## PestaÃ±a `Respuestas RÃ¡pidas` [â](#pestana-respuestas-rapidas)

En el entendido que los agentes del `call center` necesitan responder con rapidez las interacciones de Chat. Chat Broker permite agregar respuestas rÃ¡pidas para ser utilizadas al momento de atender una interacciÃ³n.   

- Estas respuestas Ãºnicamente pueden contener texto.
- Se componen de un identificador (Atajo) y su contenido.

Al hacer hacer clic en el botÃ³n para agregar un nuevo elemento a lista, se desplegarÃ¡ un formulario, cuyos mÃ¡s importantes parÃ¡metros se describe a continuaciÃ³n:   

- **Atajo:** Es el identificador o la palabra corta para invocar la respuesta rÃ¡pida.
- **Contenindo:** Es el contenido de la respuesta.

  
 Cuando se agreguen elementos se mostrarÃ¡n en la lista correspondiente.

![Vista General de respuestas rÃ¡pidas](/assets/quick_answers_overview_es.JfNv9ADX.webp)

![Formulario de respuestas rÃ¡pidas](/assets/quick_answers_form_es.oBcq0CeQ.webp)

![Lista de respuestas rÃ¡pidas](/assets/quick_answers_list_es.uduWSzKn.webp)

## PestaÃ±a `Agentes de Chatbot` [â](#pestana-agentes-de-chatbot)

Esta Ã¡rea permite registrar agentes de chatbot con modelos automÃ¡ticos, interactivos, e incluso de inteligencia artificial.   
 Al hacer hacer clic en el botÃ³n para agregar un nuevo elemento a lista, se desplegarÃ¡ un formulario, cuyos mÃ¡s importantes parÃ¡metros se describe a continuaciÃ³n:   

- **Nombre:** Nombre que tendrÃ¡ el agente de chatbot a registrar.
- **Tipo:** Es el proveedor del mÃ³dulo de chat que se va a utilizar las opciones para este campo son:   
  - chatgpt
  - groq
  - openai\_assistant
  - fop2bot
  - claude
  - interactive\_bot
  - custom
- **Token Openai:** Es el token de autenticaciÃ³n en caso de utilizar un proveedor de Openai.
- **Modelo:** Es la versiÃ³n del modelo de chatbot a utilizar de acuerdo con el proveedor seleccionado.
- **Prompt (Sistema, AcciÃ³n, Barandilla):** Son las instrucciones y el contexto que se le va a dar al chatbot seleccionado para sus respuestas.

  
 Cuando se agreguen elementos se mostrarÃ¡n en la lista correspondiente.

![Vista General de agentes de chatbot](/assets/chatbot_agents_overview_es.YXGNvO_f.webp)

![Formulario de agentes de chatbot 1](/assets/chatbot_agents_form_1_es.LqWd0R4o.webp)

![Formulario de agentes de chatbot 2](/assets/chatbot_agents_form_2_es.mFQODFv0.webp)

![Lista de agentes de chatbot](/assets/chatbot_agents_list_es.N6e-Xfa-.webp)

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
