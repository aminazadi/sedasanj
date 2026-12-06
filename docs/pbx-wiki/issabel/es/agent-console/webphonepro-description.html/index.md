---
title: "DescripciÃ³n del Webphone Proâ\x80\x8B"
source: https://ccmanual.issabel.com/es/agent-console/webphonepro-description.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# DescripciÃ³n del Webphone Pro [â](#descripcion-del-webphone-pro)

  

El `Webphone Pro` es el widget principal de la consola del agente en `Issabel Contact Center`. Su funcionalidad depende del tipo de licencia activa (`Voz` u `Omnicanal`) y permite la gestiÃ³n de llamadas y canales digitales de forma centralizada.

## Funcionalidades principales [â](#funcionalidades-principales)

- Permite realizar y recibir llamadas.
- GestiÃ³n de llamadas automÃ¡ticas asignadas por campaÃ±as.
- MarcaciÃ³n manual a cualquier nÃºmero siguiendo el patrÃ³n de la PBX.
- InteracciÃ³n en tiempo real con clientes desde canales digitales (con licencia omnicanal).
- ComunicaciÃ³n interna con otros agentes mediante chat o llamada directa a extensiÃ³n.
- VisualizaciÃ³n del historial de atenciÃ³n digital.
- SupervisiÃ³n de canales digitales en tiempo real (para supervisores con licencia omnicanal).

## Casos de uso [â](#casos-de-uso)

- **Operaciones de Contact Center:** AtenciÃ³n de llamadas entrantes y salientes desde campaÃ±as activas.
- **Departamentos administrativos o comerciales:** Uso como extensiÃ³n telefÃ³nica con opciÃ³n de click-to-call desde la libreta de direcciones.
- **Operaciones Omnicanal:** GestiÃ³n simultÃ¡nea de llamadas y canales digitales como WhatsApp, Telegram, WebChat o SMS.

## Componentes del Webphone Pro [â](#componentes-del-webphone-pro)

A continuaciÃ³n, se detallan los componentes principales del `Webphone Pro`.

![Vista general del Webphone Pro](/assets/wehphonepartsesp.KhuNlpdS.webp)

### 1. Barra informativa [â](#_1-barra-informativa)

- Muestra la hora actual.
- Indica el nombre del agente y la extensiÃ³n activa.
- Informa si el agente estÃ¡ en lÃ­nea.
- SeÃ±ala si el agente tiene login en alguna cola de atenciÃ³n (requisito para recibir llamadas).

### 2. Ãrea de interacciÃ³n digital [â](#_2-area-de-interaccion-digital)

- Interfaz principal para gestionar conversaciones con clientes o agentes.
- Soporta texto, emoticonos, documentos y mensajes de voz (si estÃ¡ habilitado).
- Permite transferencias a grupos de trabajo, bots o agentes.
- Incluye campos para categorizar y cerrar interacciones.
- Permite agregar nuevos contactos (en canales `WhatsApp` o `SMS`).

![Vista del Ã¡rea de interacciÃ³n digital](/assets/digital-interaction-area.1F8l78sE.webp)

### 3. Barra de contactos [â](#_3-barra-de-contactos)

- Muestra los contactos activos en interacciÃ³n.
- Permite ver agentes del mismo grupo disponibles para chat interno.
- Lista a los clientes en espera de atenciÃ³n.
- Incluye filtros para:
  - Conversaciones activas.
  - Extensiones de agentes disponibles.
  - Mensajes no leÃ­dos.

![Vista de la barra de contactos](/assets/wp-contactbar.kZtR1_rO.webp)

### 4. Casilla de marcaciÃ³n rÃ¡pida [â](#_4-casilla-de-marcacion-rapida)

Campo de entrada donde se puede pegar o escribir un nÃºmero de telÃ©fono (siguiendo el patrÃ³n de marcado de Issabel) para realizar una llamada inmediata.

### 5. MenÃº lateral [â](#_5-menu-lateral)

Contiene herramientas y configuraciones adicionales:

- **Dialpad:** Teclado visual para marcar con el cursor.
- **ConfiguraciÃ³n de audio:** SelecciÃ³n de entrada y salida de audio.
- **Configuraciones de llamada:**
  - Llamada en espera.
  - OpciÃ³n **Auto-contestado**: permite que el agente entre automÃ¡ticamente a llamada sin necesidad de aceptar manualmente (puede forzarse desde el `Panel Manager`).
  - Modo intercomunicador.
  - SelecciÃ³n de tono de llamada.
  - **Reiniciar telÃ©fono:** Reinicia el softphone en caso de errores.
- **Correo de voz:** Permite revisar los correos de voz que tiene el agente.

  
 Si el agente cuenta con licencia **Omnicanal**, tambiÃ©n se mostrarÃ¡:

- **Historial de atenciÃ³n** por canal digital.
- **Monitor de canales digitales** (solo visible para perfiles de supervisiÃ³n).

![Vista del menÃº lateral](/assets/contact-sidebar.kqEMGoXJ.webp)

## Consideraciones tÃ©cnicas [â](#consideraciones-tecnicas)

- La disponibilidad de funciones depende del tipo de licencia y permisos asignados al agente.
- El `Auto-contestado` puede configurarse a nivel global para que no pueda ser modificado desde el Webphone.
- El `Webphone Pro` se ejecuta completamente desde navegador y no requiere instalaciÃ³n local.

  

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com).
