---
title: "Modelo de Funcionamientoâ\x80\x8B"
source: https://ccmanual.issabel.com/es/contact-center-description/operating-model.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Modelo de Funcionamiento [â](#modelo-de-funcionamiento)

  

El `Contact Center` de `Issabel` es un mÃ³dulo que se instala sobre una implementaciÃ³n existente de `Issabel`, especÃ­ficamente sobre el mÃ³dulo `Issabel PBX`, que se encarga de gestionar la infraestructura de telefonÃ­a y las funciones previas. El `Contact Center` no es una soluciÃ³n independiente (**stand-alone**), sino una extensiÃ³n que proporciona capacidades adicionales para la gestiÃ³n de contactos multicanal.

## 1. Arquitectura General [â](#_1-arquitectura-general)

El `Contact Center` de `Issabel` estÃ¡ construido sobre el motor `Asterisk` y se conecta a la infraestructura de telefonÃ­a a travÃ©s de `Issabel PBX`.

- **Comportamiento Multicanal:** El sistema gestiona comunicaciones a travÃ©s de diferentes canales como telefonÃ­a, WhatsApp, Telegram, SMS, y chat web. Aunque las licencias se describen como "omnicanal", el comportamiento real es multicanal, ya que no todos los canales estÃ¡n completamente conectados entre sÃ­. Sin embargo, las interacciones de telefonÃ­a y WhatsApp sÃ­ pueden estar conectadas al perfil de un cliente.
- **Capa de Datos:** Almacenamiento centralizado de datos de llamadas, registros y reportes. Esta capa es gestionada por Issabel, considerando las caracterÃ­sticas multicanal mencionadas.

## 2. GestiÃ³n de Flujos de Trabajo [â](#_2-gestion-de-flujos-de-trabajo)

El `Contact Center` de `Issabel` admite tanto campaÃ±as entrantes como salientes con flujos de trabajo personalizados:

- **CampaÃ±as Entrantes:** Las llamadas entrantes y solicitudes omnicanal son gestionadas a travÃ©s de la interfaz unificada, que permite a los agentes manejar todo tipo de consultas.
- **CampaÃ±as Salientes:** Los agentes gestionan llamadas mediante diferentes modos de marcaciÃ³n, permitiendo una operaciÃ³n fluida y optimizada para cada tipo de campaÃ±a.

## 3. Roles y Responsabilidades [â](#_3-roles-y-responsabilidades)

La asignaciÃ³n de roles en el Contact Center recae en el administrador del sistema.

- **Agentes:** Estas licencias pueden ser asignadas tanto a agentes como a supervisores. El administrador tiene la prerrogativa de crear usuarios con los permisos adecuados para actuar como supervisores o agentes, o incluso ambos roles simultÃ¡neamente.
- **Administradores:** Esta figura tiene acceso tanto al Contact Center como al sistema completo de Issabel, y gestiona la configuraciÃ³n y administraciÃ³n de usuarios y permisos. Este usuario corresponde a un usuario de Issabel y no consume una licencia de Contact Center, a menos que se designe una deliveradamente.

## 4. Capacidades de IntegraciÃ³n [â](#_4-capacidades-de-integracion)

El `Contact Center` de `Issabel` tiene la capacidad de integrarse con otros sistemas a travÃ©s de su API. Sin embargo, muchas de estas integraciones dependen del soporte de APIs de terceros.

- **CRMs:** Hoy en dÃ­a, muchas integraciones con CRMs alojados en la nube dependen del nivel de apertura de sus APIs. Anteriormente, la interacciÃ³n con CRMs se lograba mediante URL con variables que consultaban la informaciÃ³n del cliente segÃºn su nÃºmero de telÃ©fono, pero esta prÃ¡ctica ha sido limitada por los propios CRMs.
- **IA y Chatbots:** Issabel cuenta con integraciones con OpenAI para chatbots, mejorando la eficiencia de las interacciones con los clientes.

## 5. Escalabilidad y Disponibilidad [â](#_5-escalabilidad-y-disponibilidad)

- **Alta disponibilidad (HA):** Es una caracterÃ­stica que aplica principalmente cuando el sistema estÃ¡ alojado en la nube de `Issabel`.
- **Nubes Privadas:** En este caso, la responsabilidad de implementar HA recae en el cliente o el partner, y es necesario considerar que en este caso un ambiente de alta disponibilidad que tenga un servidor adicional requiere licencias tanto en el servidor primario como en el secundario.

## 6. GestiÃ³n de Incidentes y Continuidad del Negocio [â](#_6-gestion-de-incidentes-y-continuidad-del-negocio)

La gestiÃ³n de incidentes y la continuidad del negocio estÃ¡n cubiertas cuando el sistema estÃ¡ alojado en la nube de `Issabel`. Para implementaciones en nubes privadas o en las instalaciones del cliente, el partner y el cliente son los responsables.

- **Issabel Network:** Es una herramienta Ãºtil que ayuda a mantener respaldos de ciertas funcionalidades de `Issabel`. Para respaldos mÃ¡s grandes, como el historial de llamadas y grabaciones, se recomienda que el partner diseÃ±e una estrategia de backup fuera de `Issabel`.

## 7. Proceso de ActualizaciÃ³n y Mantenimiento [â](#_7-proceso-de-actualizacion-y-mantenimiento)

**Actualizaciones automÃ¡ticas y mantenimiento programado**

- Se ofrecen exclusivamente en la nube de `Issabel`, facilitando la aplicaciÃ³n de parches de seguridad y nuevas funcionalidades.
- `Issabel` se encarga de la supervisiÃ³n y gestiÃ³n de las versiones de software.

**Nubes Privadas y Depliegue en Premisa**

- Los partners pueden solicitar asistencia profesional de `Issabel` de manera programada si asÃ­ lo requieren.
- De manera general, se espera que los partners administre y mantengan sus propios servidores, incluyendo:
  - **Actualizaciones de paquetes y del sistema operativo.**
  - **Actualizaciones de Asterisk y componentes de Issabel.**
  - **VerificaciÃ³n de logs** y reportes de rendimiento.
  - **Copias de seguridad periÃ³dicas** y validaciÃ³n de la restauraciÃ³n de datos.

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
