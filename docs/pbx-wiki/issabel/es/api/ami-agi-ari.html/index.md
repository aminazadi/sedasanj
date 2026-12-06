---
title: "Interfaces AMI, AGI y ARI en Issabelâ\x80\x8B"
source: https://ccmanual.issabel.com/es/api/ami-agi-ari.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Interfaces AMI, AGI y ARI en Issabel [â](#interfaces-ami-agi-y-ari-en-issabel)

  

`Issabel` estÃ¡ construido sobre `Asterisk`, lo que significa que es posible acceder directamente a sus interfaces estÃ¡ndar: `AMI (Asterisk Manager Interface)`, `AGI (Asterisk Gateway Interface)` y `ARI (Asterisk REST Interface)` para ampliar o personalizar el comportamiento de la `PBX` mÃ¡s allÃ¡ de lo que permite la interfaz de navegador de `Issabel`. A continuaciÃ³n una descripciÃ³n de lo que se puede realizar con cada una:

## AMI â Asterisk Manager Interface [â](#ami-â-asterisk-manager-interface)

**Uso en Issabel:**  
`Issabel` ya utiliza `AMI` internamente (por ejemplo, para `FOP2`, monitoreo de llamadas, estadÃ­sticas), pero tÃº tambiÃ©n puedes conectarte con sistema `PBX`

### Â¿QuÃ© permite hacer? [â](#Â¿que-permite-hacer)

- Monitorear en tiempo real eventos como:
- - Inicios/finales de llamadas.
  - Registro de extensiones SIP.
  - Cambios de estado de agentes.
- Ejecutar acciones como:
- - Originar llamadas **(Originate)** desde sistemas externos (ej. un CRM).
  - Colgar llamadas, moverlas de cola o puente.
  - Controlar grabaciones y monitoreo en vivo.

**Ejemplo real:** Un `CRM` que, al hacer clic en el nÃºmero del cliente, usa `AMI` para disparar una llamada automÃ¡tica desde el telÃ©fono del agente.

## AGI â Asterisk Gateway Interface [â](#agi-â-asterisk-gateway-interface)

**Uso en Issabel:**  
Es posible crear scripts `AGI` en `PHP`, `Python` o `Bash` que se ejecuten como parte del `dialplan` de `Issabel`.

### Â¿QuÃ© permite hacer? [â](#Â¿que-permite-hacer-1)

- Crear `IVRs` dinÃ¡micos que:
- - Consulten bases de datos.
  - Validan identidad (con PIN, DNI, etc.).
  - Controlen quÃ© mensaje o destino se reproduce en tiempo real.
- Automatizar lÃ³gicas condicionales complejas durante una llamada.
- Integrar con sistemas externos (bases de datos, CRMs, bots, etc.).

**Ejemplo real:** Un call center que necesita validar la cÃ©dula del cliente en su base de datos antes de permitir el paso a un agente.

## ARI â Asterisk REST Interface [â](#ari-â-asterisk-rest-interface)

**Uso en Issabel:**  
`ARI` no estÃ¡ activado por defecto en `Issabel`, pero puede habilitarse en instalaciones avanzadas para proyectos a medida.

### Â¿QuÃ© permite hacer? [â](#Â¿que-permite-hacer-2)

- Crear aplicaciones `VoIP` personalizadas con control total sobre:
- - CreaciÃ³n y manejo de llamadas.
  - Uniones dinÃ¡micas en conferencias o puentes.
  - ReproducciÃ³n de audio, grabaciÃ³n, y control de medios.
- Desarrollar interfaces propias tipo `softswitch` o contact center sobre `Asterisk`.

**Ejemplo real:** Un integrador crea un microservicio que detecta llamadas entrantes y las enruta dinÃ¡micamente segÃºn reglas de negocio externas, todo vÃ­a `API REST`.

## Consideraciones [â](#consideraciones)

| Interfaz | Â¿EstÃ¡ habilitada por defecto en Issabel? | Nivel de complejidad | Casos ideales |
| --- | --- | --- | --- |
| `AMI` | â SÃ­ | Medio | Integraciones en tiempo real, click-to-call |
| `AGI` | â SÃ­ (se usa en IVRs por defecto) | Medio | IVRs dinÃ¡micos, validaciones externas |
| `ARI` | X No (requiere configuraciÃ³n manual) | Avanzado | Aplicaciones VoIP personalizadas, media contro |

Para mÃ¡s informaciÃ³n sobre cada una de estas interfaces, puedes consultar la documentaciÃ³n oficial de `Asterisk`:

- [`AMI`](https://docs.asterisk.org/Configuration/Interfaces/Asterisk-Manager-Interface-AMI/)
- [`AGI`](https://docs.asterisk.org/Configuration/Interfaces/Asterisk-Gateway-Interface-AGI/)
- [`ARI`](https://docs.asterisk.org/Configuration/Interfaces/Asterisk-REST-Interface-ARI/)

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
