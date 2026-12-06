---
title: "API de Issabelâ\x80\x8B"
source: https://ccmanual.issabel.com/es/api/issabel-api.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# API de Issabel [â](#api-de-issabel)

  

El `API RESTful` de `Issabel` permite integrar y automatizar funciones clave de una central telefÃ³nica basada en `Issabel`, facilitando la gestiÃ³n remota de recursos y su integraciÃ³n con otras plataformas (como `CRMs`, sistemas internos o portales de autogestiÃ³n).

## Funcionalidades disponibles [â](#funcionalidades-disponibles)

### 1. GestiÃ³n de Extensiones `SIP` [â](#_1-gestion-de-extensiones-sip)

- Consultar todas las extensiones configuradas.
- Ver detalles de una extensiÃ³n especÃ­fica.
- Crear nuevas extensiones (con asignaciÃ³n automÃ¡tica o nÃºmero especÃ­fico).
- Editar parÃ¡metros de extensiones existentes (nombre, clave, voicemail, grabaciones, etc.).
- Eliminar una o mÃºltiples extensiones simultÃ¡neamente.

### 2. AdministraciÃ³n de `Ring Groups` (`Grupos de timbrado`) [â](#_2-administracion-de-ring-groups-grupos-de-timbrado)

- Consultar grupos existentes y sus estrategias de timbrado.
- Crear nuevos grupos con estrategia definida (**ringall**, **hunt**, **memoryhunt**, etc.).
- Asignar mÃºltiples extensiones a cada grupo.
- Editar grupos existentes.
- Eliminar uno o varios grupos a la vez.

### 3. AutenticaciÃ³n segura [â](#_3-autenticacion-segura)

- Uso de tokens tipo `JWT (Bearer)` para autenticar llamadas al `API`.
- Soporte para renovaciÃ³n de sesiÃ³n con **refresh\_token**.

### 4. AplicaciÃ³n de cambios en tiempo real [â](#_4-aplicacion-de-cambios-en-tiempo-real)

- El sistema aplica automÃ¡ticamente los cambios tras cada operaciÃ³n.
- TambiÃ©n permite desactivar el **âreloadâ** para cargas masivas **(batch)**.

### 5. IntegraciÃ³n sencilla [â](#_5-integracion-sencilla)

- Compatible con herramientas como **Postman**, **curl**, o cualquier lenguaje con soporte **HTTP**.
- Ideal para integraciones con CRMs, portales de cliente, bots de autogestiÃ³n o scripts internos.

## Alcance del API de Issabel [â](#alcance-del-api-de-issabel)

Aunque en la documentaciÃ³n inicial se presentan ejemplos con `extensiones` y `ring groups`, el `API` de `Issabel` abarca la mayorÃ­a de los mÃ³dulos del sistema. Es posible consultar todos los controladores disponisbles en la ruta del servidor:

bash

```
/var/www/html/pbxapi/controllers
```

Donde se encontrarÃ¡n, entre otros, los siguientes mÃ³dulos:

bash

```
queues.php, trunks.php, inboundroutes.php, outboundroutes.php, ivr.php, recordings.php, conferences.php, paging.php, musiconhold.php, callflow.php, languages.php
```

Esto permite automatizar casi cualquier aspecto del sistema, no solo las funciones bÃ¡sicas. Desarrolladores con experiencia en **HTTP** y **JSON** pueden construir integraciones avanzadas o paneles de gestiÃ³n personalizados sin modificar la interfaz grÃ¡fica de `Issabel`.

  

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
