---
title: "API de Asternicâ\x80\x8B"
source: https://ccmanual.issabel.com/es/api/asternic-api.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# API de Asternic [â](#api-de-asternic)

  

El `API REST` de `Asternic Call Center Stats PRO` permite acceder de forma remota y automatizada a todos los reportes y estadÃ­sticas que normalmente se visualizan en la interfaz web de usuario. Toda la informaciÃ³n se entrega en formato **JSON**, facilitando su integraciÃ³n con plataformas externas, dashboards personalizados o sistemas de control. Este `API` estÃ¡ orientado a sistemas `Asterisk` con mÃ³dulos de cola **(call queues)**, y se utiliza ampliamente en soluciones basadas en `Issabel Contact Center`.

## Funcionalidades principales [â](#funcionalidades-principales)

El `API` estÃ¡ organizado por entidades, cada una enfocada en un tipo de dato o funciÃ³n especÃ­fica:

### 1. Reports [â](#_1-reports)

Permite obtener los reportes mÃ¡s utilizados del sistema, incluyendo:

- Llamadas contestadas por agente, por cola, por evento, por **DID**.
- Detalle de llamadas contestadas.
- AnÃ¡lisis por tiempos de espera o distribuciÃ³n.
- Filtros disponibles: por fecha, hora, agente, cola.

#### Ejemplo de consulta [â](#ejemplo-de-consulta)

bash

```
/stats/rest/index.php?entity=reports/answered_calls_by_queue&start=YYYY-MM-DD&end=YYYY-MM-DD
```

### 2. Call [â](#_2-call)

- Devuelve el detalle completo de una llamada especÃ­fica (eventos tipo **ENTERQUEUE**, **CONNECT**, **COMPLETEAGENT**, etc.), usando el **uniqueid** de la llamada.
- Ãtil para integraciones con CRMs, grabaciones, anÃ¡lisis de flujos de llamada.

### 3. Queues [â](#_3-queues)

- Permite consultar las `colas` configuradas en el sistema, sus nombres e identificadores.
- TambiÃ©n se puede obtener el detalle de una `cola` especÃ­fica.

### 4. Agents [â](#_4-agents)

- Lista todos los `agentes` registrados en el sistema.
- TambiÃ©n es posible obtener informaciÃ³n detallada por `agente`.

### 5. Realtime [â](#_5-realtime)

- Entrega informaciÃ³n en tiempo real del estado actual del sistema:
  - Llamadas en espera.
  - Estado de los agentes (ocupado, pausado, desconectado).
  - MÃ©tricas en vivo por `cola`: tiempo promedio de espera, llamadas abandonadas, tasa de abandono, etc.
- Ideal para dashboards que requieren actualizaciÃ³n frecuente (cada 5-10 segundos).

### 5. Search [â](#_5-search)

- Permite realizar bÃºsquedas completas en la base de datos, usando parÃ¡metros como fechas, agente, cola, eventos, etc.
- Devuelve registros coincidentes con detalle de tiempos, grabaciones y flujo de llamada.

## Seguridad [â](#seguridad)

- Requiere autenticaciÃ³n mediante usuario/contraseÃ±a definidos en el panel de `Asternic`.
- El acceso a los datos estÃ¡ limitado segÃºn los permisos del usuario autenticado.

## Â¿Para quÃ© sirve este API? [â](#Â¿para-que-sirve-este-api)

- Integrar estadÃ­sticas del `call center` en plataformas externas.
- Automatizar reportes o anÃ¡lisis internos.
- Mostrar informaciÃ³n en dashboards personalizados en tiempo real.
- Acceder a registros histÃ³ricos de llamadas con todos sus eventos y tiempos.
- Se puede encontrar informaciÃ³n mÃ¡s detallada de este `API` en la secciÃ³n de [API para los datos de llamada](/es/api/call-data.html)

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
