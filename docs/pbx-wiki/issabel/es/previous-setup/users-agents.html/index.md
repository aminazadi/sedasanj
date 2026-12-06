---
title: "Usuarios: Agentes en Issabel Conctan Centerâ\x80\x8B"
source: https://ccmanual.issabel.com/es/previous-setup/users-agents.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Usuarios: Agentes en Issabel Conctan Center [â](#usuarios-agentes-en-issabel-conctan-center)

  

En `Issabel Contact Center`, los agentes son usuarios que interactÃºan directamente con las campaÃ±as de voz para gestionar llamadas entrantes o salientes. A continuaciÃ³n, se explican con detalle los aspectos relacionados con los agentes:

## GestiÃ³n de Usuarios y Agentes [â](#gestion-de-usuarios-y-agentes)

La configuraciÃ³n de usuarios en `Issabel Contact Center` se basa en la informaciÃ³n almacenada en una base de datos del `Panel Manager`, la cual se alimenta de la informaciÃ³n de extensiones configuradas en `Issabel PBX`. Desde el panel, se pueden gestionar los usuarios y permisos de la consola de agente, ademÃ¡s de marcar los grupos que podrÃ¡ ver el usuario o los plugins que tendrÃ¡ habilitados. Los detalles de logueo incluyen parÃ¡metros como el nÃºmero de extensiÃ³n asignado al usuario, que tambiÃ©n funciona como login o identificador, y la contraseÃ±a para la conexiÃ³n al panel. Los perfiles permitidos son los definidos a los que estarÃ¡ asignado el usuario para las colas de atenciÃ³n en las campaÃ±as asignadas. Sus parÃ¡metros se describen a continuaciÃ³n:

- **1. CreaciÃ³n de Usuarios:**  
  - Los usuarios se gestionan a travÃ©s del menÃº de usuarios dentro del `Panel Manager` de administraciÃ³n de `Issabel Contact Center`. Cuando se crean nuevos usuarios, se debe utilizar la funciÃ³n **recrear usuarios** ubicada dentro del menÃº desplegable del botÃ³n de acciones que estÃ¡ al lado derecho de la pantalla para actualizar la base de datos y permitir que estos sean visibles en el panel.
  - Los usuarios se sincronizan con las extensiones configuradas en `Issabel PBX`, que actÃºan como identificadores Ãºnicos para conectarse al sistema.
- **2. ParÃ¡metros de ConfiguraciÃ³n de Usuarios:**  
  - **Login Details:** Incluye las credenciales que los agentes usarÃ¡n para iniciar sesiÃ³n en el panel.
  - **ExtensiÃ³n:** NÃºmero que identifica al usuario dentro del sistema y tambiÃ©n se utiliza como mÃ©todo de inicio de sesiÃ³n.
  - **Secret:** ContraseÃ±a vinculada a la extensiÃ³n del usuario.
  - **Template:** Los templates predefinidos simplifican la configuraciÃ³n de permisos y accesos del usuario. Esto permite asignar configuraciones especÃ­ficas de forma mÃ¡s eficiente.
  - **Permissions:** Determinan las acciones que el usuario puede realizar en el sistema. Para una funcionalidad completa, se recomienda habilitar todos los permisos.
  - **Groups:** Configuran los grupos de botones que un usuario puede visualizar y utilizar.
  - **Plugins:** Herramientas adicionales como el `Web Phone PRO` o funcionalidades avanzadas de colas para mejorar la experiencia y capacidad del agente

![Usuarios y Agentes](/assets/users_agents.NK3xV-l_.webp)

## Roles y Perfiles Permitidos [â](#roles-y-perfiles-permitidos)

- **Allowed Profiles:** Se definen los perfiles que estarÃ¡n asociados al usuario. Esto vincula a los agentes con colas de atenciÃ³n especÃ­ficas dentro de las campaÃ±as.

## AsignaciÃ³n de Permisos [â](#asignacion-de-permisos)

- **CampaÃ±as de Voz:** Los agentes pueden visualizar informaciÃ³n relacionada con campaÃ±as especÃ­ficas (por ejemplo, Outbound Preview e Inbound) seleccionando las colas correspondientes en las configuraciones de usuario o template.
- **CampaÃ±as Digitales:** Se configuran interacciones con canales digitales como WhatsApp. Los usuarios asignados al grupo correspondiente tendrÃ¡n acceso a estas interaccionesâ

## Operaciones Relacionadas con Agentes [â](#operaciones-relacionadas-con-agentes)

- **SincronizaciÃ³n con CampaÃ±as:** Los agentes estÃ¡n vinculados a campaÃ±as configuradas en Issabel CC, lo que les permite gestionar llamadas de manera efectiva. SegÃºn el diseÃ±o de las campaÃ±as, los agentes pueden operar en diferentes modos como preview o progresivo.
- **PersonalizaciÃ³n de Interacciones:** Con herramientas como `Scripter`, los agentes pueden trabajar con scripts personalizados que les facilitan gestionar las llamadas de manera dinÃ¡mica, adaptÃ¡ndose a las respuestas del cliente.
- **Panel de Control:** Los agentes pueden supervisar estadÃ­sticas y gestionar su interacciÃ³n con las campaÃ±as desde el panel de `Issabel Contact Center`, observando el progreso de las campaÃ±as y el estado de las llamadas en tiempo real.

Esta configuraciÃ³n asegura que los agentes cuenten con las herramientas y permisos necesarios para operar eficientemente dentro del entorno del `call center`.

  

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
