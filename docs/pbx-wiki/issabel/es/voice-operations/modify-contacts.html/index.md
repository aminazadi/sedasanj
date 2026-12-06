---
title: "ModificaciÃ³n contactosâ\x80\x8B"
source: https://ccmanual.issabel.com/es/voice-operations/modify-contacts.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# ModificaciÃ³n contactos [â](#modificacion-contactos)

  

La modificaciÃ³n de contactos en `Issabel Contact Center` es una funcionalidad clave dentro del mÃ³dulo del Dialer, ya que permite actualizar, editar o corregir la informaciÃ³n de los nÃºmeros telefÃ³nicos que forman parte de las campaÃ±as de marcaciÃ³n.

## Â¿DÃ³nde se realiza la ModificaciÃ³n de Contactos? [â](#Â¿donde-se-realiza-la-modificacion-de-contactos)

Se realiza en la secciÃ³n de `NÃºmeros` dentro del Dialer en `Issabel Contact Center`. Desde aquÃ­, los administradores y supervisores pueden visualizar, modificar y reciclar contactos de acuerdo con la estrategia de la campaÃ±a. TambiÃ©n es posible actualizar un contacto desde la pestaÃ±a de `Grupos` del Dialer

## ParÃ¡metros que se pueden modificar desde la pestaÃ±a `NÃºmeros` [â](#parametros-que-se-pueden-modificar-desde-la-pestana-numeros)

Desde esta pestaÃ±a se pueden editar los registros y modificar la informaciÃ³n de contacto de las llamadas:   

- **Datos bÃ¡sicos del contacto:**  
  - **Nombre:** Se puede actualizar el nombre del cliente o prospecto.
  - **Destino (NÃºmero de telÃ©fono):** Si hubo un error en la digitaciÃ³n del nÃºmero, es posible corregirlo.
  - **Identificador de llamadas (Caller ID):** Puede ser modificado en caso de ser necesario.
  - **Variables:** Estos parÃ¡metros delimitados por el formato clave = valor y separados por el caracter |, tambiÃ©n pueden ser modificadas desde esta secciÃ³n
  - Desde esta secciÃ³n tambiÃ©n se pueden modificar otros parÃ¡metros especÃ­ficos de la llamada. Los parÃ¡metros no permitidos para cambiar desde esta secciÃ³n estarÃ¡n deshabilitados para su ediciÃ³n, como son: Last Update, Dial status, Unique ID, Dial attemps.

![Listado de nÃºmeros](/assets/numbers_list.9x8s2WBb.webp)

![EdiciÃ³n de nÃºmeros](/assets/manage_number_dialer.OOQ5F21n.webp)

## ModificaciÃ³n de contactos desde la pestaÃ±a de `Grupos` [â](#modificacion-de-contactos-desde-la-pestana-de-grupos)

Desde esta pestaÃ±a, se pueden modificar manualmente los datos generales del contacto como **Nombre**, **nÃºmero**, **Caller ID**, y **variables**. TambÃ­Ã©n es posible modificar el nombre del grupo del contacto.

![Lista de grupos](/assets/call_groups_list_overview.E0J_yGJM.webp)

![EdiciÃ³n de grupos](/assets/add_call_groups.90YAc0oS.webp)

TambiÃ©n es posible modificar de manera masiva los registros de los contactos de la base de datos. Para esto es necesario exportar los contactos actuales en formato CSV desde el botÃ³n correspondiente dentro de la pestaÃ±a de `grupos` de la secciÃ³n del Dialer, modificar los datos en el archivo CSV con un editor de texto o aplicaciÃ³n especÃ­fca para este fin, e importar el archivo actualizado nuevamente al sistema. Es importante recordar que el formato que debe tener el archivo CSV es el siguiente:

bash

```
groupname,name,number,clid,vars
Sales,John,5550000,18002223333,VAR=VALUE|VAR2=VALUE2
Sales,Mary,5550001,18002223333,VAR=VALUE|VAR2=VALUE2
```

## Impacto de la modificaciÃ³n de contactos [â](#impacto-de-la-modificacion-de-contactos)

- **CorrecciÃ³n de errores** en la base de datos, asegurando que los nÃºmeros sean vÃ¡lidos y funcionales.
- **OptimizaciÃ³n de campaÃ±as** al actualizar la informaciÃ³n de clientes y prospectos.
- **Mejor gestiÃ³n de recursos** evitando marcar nÃºmeros incorrectos o inactivos.
- **Mejor experiencia del usuario** al garantizar que los agentes tengan informaciÃ³n precisa sobre cada contacto.

La modificaciÃ³n de contactos en `Issabel Contact Center` es una herramienta poderosa que permite mantener actualizada y depurada la base de datos de contactos, optimizando asÃ­ la eficiencia de las campaÃ±as de marcaciÃ³n.

  

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
