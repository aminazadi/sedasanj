---
title: "DEMO de Issabel Contact Centerâ\x80\x8B"
source: https://ccmanual.issabel.com/es/contact-center-description/contactcenter-demo.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# DEMO de Issabel Contact Center [â](#demo-de-issabel-contact-center)

### Alcance del DEMO [â](#alcance-del-demo)

  

El entorno DEMO de `Issabel Contact Center` permite a tÃ©cnicos e integradores evaluar las funciones principales del contact center en un ambiente controlado, ya sea en un entorno de pruebas o en un entorno de producciÃ³n, a elecciÃ³n del usuario.   
   
 Este demo estÃ¡ diseÃ±ado para pruebas y capacitaciones, con limitaciones especÃ­ficas tanto en funcionalidades como en escalabilidad. Es ademÃ¡s una buena forma de familiarizarse con la consola de agente, su ingreso, la marcaciÃ³n manual desde la consola, la atenciÃ³n de llamadas, y cÃ³mo se integran canales digitales y llamadas en un solo ambiente en `Issabel`.

## ActivaciÃ³n y requisitos previos [â](#activacion-y-requisitos-previos)

  

**a) Recomendaciones previas a la instalaciÃ³n**  
 Antes de instalar el mÃ³dulo DEMO del Contact Center, se recomienda revisar y completar todos los pasos previos de la documentaciÃ³n oficial, en especial lo detallado en las secciones **Requisitos Previos** y **Configuraciones PBX** de este manual.   
  
**Nota:** Estas configuraciones son generales y se asume que un integrador `Issabel` ya las conoce. Sin embargo, para el demo, **las extensiones que se creen para los dos agentes deben ser Ãºnicamente extensiones WebRTC**. Es indispensable contar con un certificado SSL vÃ¡lido y un dominio asignado. Si se usa el demo en entorno local sin certificado, el usuario deberÃ¡ aceptar el certificado autofirmado de `Issabel` al acceder a la consola.   
  
**b) InstalaciÃ³n y activaciÃ³n del mÃ³dulo DEMO**

1. Sigue el procedimiento oficial detallado [en esta secciÃ³n del manual](https://ccmanual.issabel.com/es/installation/contact-center-module-installation.html)
2. Al instalar el mÃ³dulo se activan dos usuarios/agentes por defecto. Este es un lÃ­mite estricto de la versiÃ³n demo y no puede ampliarse.
3. Al completar la instalaciÃ³n, verifica que el mÃ³dulo aparezca en el menÃº principal de `Issabel`.
4. ContinÃºa con la configuraciÃ³n de la consola de agente y sus componentes, segÃºn las siguientes secciones del manual.

## Funcionalidades disponibles y no disponibles [â](#funcionalidades-disponibles-y-no-disponibles)

**Disponibles en el DEMO:**

- Llamadas WebRTC entrantes/salientes (Webphone Pro)
- Canal digital Telegram (debes configurar tu propio bot)
- Chatbots (incluso IA como Claude, ChatGPT, Groq) y analÃ­ticas de chat
- Chats internos entre extensiones (mÃ¡ximo 2 agentes activos)
- Libreta de contactos con click to call
- Popups de llamada (notificaciones bÃ¡sicas)
- Colas redireccionadas a los dos agentes activos
- Panel FOP2 bÃ¡sico (hasta 15 âbotonesâ)
- GestiÃ³n de breaks/pausas

**Disponibles como trials:**

- Scripter, acceso trial de 20 dÃ­as
- ReporterÃ­as Asternic (trial de 20 dÃ­as, debe activarse ingresando a la URL `IP-o-dominio-de-issabel/stats/index.php`

**NO disponibles en el DEMO:**

- Discador automÃ¡tico (dialer), sin posibilidad de trial
- IntegraciÃ³n con WhatsApp, Webchat, SMS
- MÃ¡s de dos agentes activos
- CreaciÃ³n de grupos y gestiÃ³n avanzada de extensiones
- Widget Agent Console (notificaciones avanzadas de campaÃ±as)
- Omnicanalidad completa (solo Telegram estÃ¡ disponible)
- CategorizaciÃ³n y reagendamiento avanzados
- GestiÃ³n avanzada de campaÃ±as (solo funciones bÃ¡sicas)
- LÃ­mite visual de 15 elementos en panel FOP2

## Recomendaciones de uso y mejores prÃ¡cticas [â](#recomendaciones-de-uso-y-mejores-practicas)

- Usa solo extensiones WebRTC para los agentes de contact center.
- MantÃ©n a los dos agentes activos definidos primero en la lista y con todos los permisos.
- Utiliza certificado SSL y dominio para evitar problemas de WebRTC; si es entorno local, acepta el certificado autofirmado.
- Revisa el manual oficial en cada paso, incluso para pruebas bÃ¡sicas.
- Solicita y activa los trials de Scripter y Asternic apenas termines la instalaciÃ³n, si vas a necesitar esas funciones.

## Notas importantes [â](#notas-importantes)

- El entorno demo tiene limitaciones de funcionalidad por diseÃ±o.
- El widget Agent Console NO estÃ¡ incluido; la experiencia de notificaciÃ³n de campaÃ±as es bÃ¡sica.
- Las versiones demo pueden mostrar mensajes recordando restricciones o invitando a activar licencia.
- Para funciones o canales adicionales, serÃ¡ necesario adquirir licencia completa.

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
