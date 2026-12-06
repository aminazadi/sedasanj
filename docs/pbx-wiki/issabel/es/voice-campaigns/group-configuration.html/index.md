---
title: "ConfiguraciÃ³n de Gruposâ\x80\x8B"
source: https://ccmanual.issabel.com/es/voice-campaigns/group-configuration.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# ConfiguraciÃ³n de Grupos [â](#configuracion-de-grupos)

  

En `Issabel Contact Center`, en la secciÃ³n del dialer, los grupos tienen un papel fundamental en la organizaciÃ³n y gestiÃ³n de las campaÃ±as, tomando en cuenta que el Dialer debe recibir una lista de nÃºmeros para marcar. Para simplificar la gestiÃ³n, la secciÃ³n de Dialer utiliza el concepto de `grupos`. Desde la pestaÃ±a corespondiente se puede agregar/editar o importar nÃºmeros de grupo. TambiÃ©n es posible agregar todos los nÃºmeros de grupo a cualquier campaÃ±a desde esta pÃ¡gina.   
 Para acceder a los `grupos` de campaÃ±as dentro de Dialer, se debe navegar a: `Contact Center` â `Panel Manager` â `Dialer` â `Grupos`. Tambien es posible acceder mediante el url: `https://dominio_pbx/fop2/admin` â `Dialer` â `Grupos`.

![Lista de grupos de campaÃ±a](/assets/call_groups_list_overview.E0J_yGJM.webp)

Para importar o crear nÃºmeros de telÃ©fono es obligatorio llenar el campo **Grupo** correspondiente a los mismos. Los campos bÃ¡sicos para crear un `grupo` son:   

- **Group:** Nombre del `grupo` para un contacto en particular. Se puede utilizar cualquier lÃ³gica que se desee en ese nombre, como "Test", "Ventas", "Prospectos" o cualquier otro nombre que simplifique la gestiÃ³n de campaÃ±as. Como se mostrarÃ¡ mÃ¡s adelante, se tiene una opciÃ³n de importar todos los nÃºmeros de grupo a una campaÃ±a en particular.
- **Name:** El nombre de la persona o contacto. Esta variable estarÃ¡ disponible en el modo de vista previa, asÃ­ como en el script o formulario del agente, si lo hubiera.
- **Number:** NÃºmero de telÃ©fono al que se debe llamar para el contacto.
- **Caller ID:** Identificador de llamadas que se debe utilizar al llamar al contacto (si estÃ¡ vacÃ­o, se puede completar automÃ¡ticamente al agregar nÃºmeros de grupo a una campaÃ±a, como se explica en la siguiente secciÃ³n).
- **Variables:** Una lista de variables separadas por el carÃ¡cter Pipe, donde debe ir a la par variable = valor para pasar al marcador. Estas variables estarÃ¡n disponibles para los scripts de telÃ©fono o agente.

![Crear grupo de campaÃ±a](/assets/add_call_groups.90YAc0oS.webp)

## CreaciÃ³n de varios registros mediante rangos [â](#creacion-de-varios-registros-mediante-rangos)

Es posible crear un rango de nÃºmeros directamente mediante la interfaz grÃ¡fica de usuario, completando el campo de nÃºmero con dos nÃºmeros separados por un sÃ­mbolo de guiÃ³n. Por ejemplo, para crear 100 registros a partir de los nÃºmeros 555000 a 555099, simplemente es necesario agregar un nuevo registro y en el campo de nÃºmero ingresar:

bash

```
55000-55099
```

Con esto, se tendrÃ¡n 100 nuevos registros creados para ese `grupo` en un solo paso.

## Carga de listado de nÃºmeros [â](#carga-de-listado-de-numeros)

Otra forma de importar nÃºmeros es directamente mediante la importaciÃ³n de archivos CSV. El formato de archivo CSV es el siguiente:

bash

```
groupname,name,number,clid,vars
Sales,John,5550000,18002223333,VAR=VALUE|VAR2=VALUE2
Sales,Mary,5550001,18002223333,VAR=VALUE|VAR2=VALUE2
```

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
