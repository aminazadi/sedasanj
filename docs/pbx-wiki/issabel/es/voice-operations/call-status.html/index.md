---
title: "Estatus de llamadaâ\x80\x8B"
source: https://ccmanual.issabel.com/es/voice-operations/call-status.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Estatus de llamada [â](#estatus-de-llamada)

  

El estatus de llamada en `Issabel Contact Center` es un elemento fundamental dentro del Dialer, ya que permite hacer seguimiento a cada llamada realizada dentro de una campaÃ±a, clasificÃ¡ndola segÃºn el resultado obtenido. Estos estatus son utilizados para generar reportes, mejorar la gestiÃ³n de contactos y definir acciones futuras dentro de la estrategia del `Contact Center`.

## Â¿DÃ³nde se visualiza el estatus de llamada? [â](#Â¿donde-se-visualiza-el-estatus-de-llamada)

Se puede consultar dentro del pestaÃ±a de `NÃºmero` en el Dialer de `Issabel Contact Center`, al revisar el detalle de una llamada, donde cada nÃºmero de telÃ©fono tiene asociado un estatus despuÃ©s de cada intento de marcaciÃ³n que se guarda en la variable **Dial Status**.

![Estatus de llamada](/assets/call_status.2Ik4TziA.webp)

## Dial Status [â](#dial-status)

El contenido de esta variable se refiere al estado de marcado segÃºn lo informado por el comando `Originate` de `Asterisk`. Este comando permite iniciar llamadas desde la `CLI` **(Command Line Interface)** o mediante una aplicaciÃ³n externa, conectando una extensiÃ³n con otro nÃºmero o ejecutando un dialplan especÃ­fico. Es Ãºtil para realizar llamadas automÃ¡ticas, probar configuraciones o integrar `Asterisk` con otros sistemas.   
 Cuando se ejecuta originate, `Asterisk` intenta marcar el nÃºmero especificado y devuelve una respuesta sobre si la llamada fue exitosa, fallÃ³ o no pudo completarse. Si se usa el comando `Originate` a travÃ©s de la `Asterisk Manager Interface (AMI)`, la respuesta incluirÃ¡ el campo `Reason`, que indica el resultado de la llamada. Su detalle se describe a continuaciÃ³n:

| CÃ³digo `Reason` | Estado | DescripciÃ³n |
| --- | --- | --- |
| `0` | `NO_ANSWER` | No se obtuvo respuesta del destinatario. |
| `1` | `BUSY` | El destino estaba ocupado. |
| `2` | `FAILURE` | La llamada fallÃ³ por un error desconocido. |
| `3` | `CONGESTION` | La red estÃ¡ congestionada y la llamada no se pudo completar. |
| `4` | `ANSWER` | La llamada fue contestada exitosamente. |

## Tipos de Estatus de Llamada [â](#tipos-de-estatus-de-llamada)

Las llamadas pueden tener diferentes estados dependiendo de su resultado. A continuaciÃ³n, se describen los mÃ¡s comunes:   

- **1. Llamadas Conectadas**  
   Son aquellas en las que el contacto respondiÃ³ la llamada. Dentro de esta categorÃ­a pueden incluirse:
  - **Contestada:** El usuario atendiÃ³ la llamada.
  - **Transferida:** La llamada fue dirigida a otro agente o departamento.
  - **Contestador AutomÃ¡tico:** La llamada fue atendida por un buzÃ³n de voz.
- **2. Llamadas No Contestadas**  
   Son intentos de contacto en los que el usuario no respondiÃ³. Pueden clasificarse en:
  - **No Contesta:** El usuario atendiÃ³ la llamada.
  - **Fuera de Servicio:** El nÃºmero no es vÃ¡lido o estÃ¡ desconectado.
  - **Rechazada:** El usuario rechazÃ³ la llamada activamente.
- **2. Llamadas Fallidas**  
   Son aquellas en las que hubo algÃºn error en el proceso de marcaciÃ³n. Ejemplos:
  - **NÃºmero InvÃ¡lido:** El nÃºmero no estÃ¡ en el formato correcto o no existe.
  - **Error de MarcaciÃ³n:** Problemas tÃ©cnicos en la central telefÃ³nica o en el proveedor de telefonÃ­a.
  - **Fallida por RestricciÃ³n:** El nÃºmero pertenece a una lista de **Do Not Call**.

## Â¿CÃ³mo se asigna el Estatus de Llamada? [â](#Â¿como-se-asigna-el-estatus-de-llamada)

DespuÃ©s de cada intento de llamada, el sistema de `Issabel Contact Center` asigna automÃ¡ticamente un estatus basado en el resultado de la comunicaciÃ³n. Esta informaciÃ³n se almacena en la base de datos y puede ser utilizada para:

- **Reciclado de Llamadas:** Si el contacto no contestÃ³, la llamada puede ser programada para intentarlo mÃ¡s tarde.
- **AnÃ¡lisis de Rendimiento:** Se pueden generar reportes con los porcentajes de llamadas exitosas, fallidas y pendientes.
- **Estrategias de Retargeting:** Si un cliente no contesta varias veces, puede ser reasignado a otro tipo de campaÃ±a o agente especializado.

## Importancia del Estatus de Llamadas [â](#importancia-del-estatus-de-llamadas)

- Optimiza la gestiÃ³n del `Contact Center`, asegurando que los agentes trabajen con informaciÃ³n actualizada.
- Facilita la toma de decisiones basadas en datos reales de contacto con clientes.
- Ayuda a mejorar la tasa de conversiÃ³n en campaÃ±as de ventas o atenciÃ³n al cliente.

## VisualizaciÃ³n de los Estatus en el Dashboard del Dialer [â](#visualizacion-de-los-estatus-en-el-dashboard-del-dialer)

El estatus de llamada en `Issabel Contact Center` es una herramienta clave para la administraciÃ³n y control de las campaÃ±as de llamadas. Al utilizar estos estatus de manera estratÃ©gica, se pueden mejorar los Ã­ndices de contacto efectivo, optimizar los recursos y obtener mejores resultados en la gestiÃ³n del `Contact Center`.

  

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
