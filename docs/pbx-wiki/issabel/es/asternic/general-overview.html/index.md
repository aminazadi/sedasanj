---
title: "Asternic Call Center Statsâ\x80\x8B"
source: https://ccmanual.issabel.com/es/asternic/general-overview.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Asternic Call Center Stats [â](#asternic-call-center-stats)

  

`Asternic Call Center Stats` es parte es un conjunto de herramientas de generaciÃ³n de informes diseÃ±ado para sistemas telefÃ³nicos basados ââen `Asterisk`. Ofrece interfaces web intuitivas para generar informes detallados y anÃ¡lisis sobre la actividad de llamadas e interacciones. Es utilizado con frecuencia en diversos `Contact Center` que necesitan supervisar y optimizar sus comunicaciones. En particular, esta herramienta se enfoca en entornos de `Concat Centers` basados ââen colas, asÃ­ como para rastrear el rendimiento de sus agentes, la carga de las colas y la eficiencia del manejo de llamadas.

## CaracterÃ­sticas principales [â](#caracteristicas-principales)

Las caracterÃ­sticas de principales de `Asternic Call Center Stats` son:

- Monitoreo de colas en tiempo real
- Seguimiento de inicio y cierre de sesiÃ³n de agentes
- EstadÃ­sticas de llamadas por:
- Agente
- Cola
- Fecha/hora
- DuraciÃ³n de la llamada
- Monitoreo del nivel de servicio (SLA)
- Llamadas abandonadas vs. contestadas
- Informes personalizables
- Paneles y paneles de control en tiempo real
- ExportaciÃ³n de informes (PDF, CSV)

## Beneficios de uso [â](#beneficios-de-uso)

- Es mucho mÃ¡s intuitivo que los registros (logs) sin procesar de `Asterisk` o las herramientas de lÃ­nea de comandos.
- Ayuda con las evaluaciones del rendimiento de los agentes, el seguimiento de los SLA y la facturaciÃ³n.
- Es fÃ¡cil de instalar y se utiliza frecuentemente con configuraciones personalizadas de `Asterisk`.

## Acceso en `Issabel PBX` [â](#acceso-en-issabel-pbx)

Para acceder a la ventana de reportes de `Asternic Call Center Stats`, es necesario ingresar a la `PBX` y navegar a: `Contact Center` â `Reportes`. Tambien es posible acceder mediante el url: `https://dominio_pbx/stats`. Se mostrarÃ¡ una un formulario de inicio de sesiÃ³n para acceder a los reportes.

![Acceso a reportes de Asternic desde el menÃº de PBX](/assets/asternic_access_menu.r8DagEDo.webp)

![acceso a reportes de Asternic en pÃ¡gina propia](/assets/asternic_access_whole_page.v81RxksV.webp)

## Generalidades [â](#generalidades)

DespuÃ©s de iniciar sesiÃ³n, se muestra una pantalla que incluye una pestaÃ±a de inicio y un menÃº de configuraciÃ³n. En la pantalla de incio, se tienen los parÃ¡metros para mostrar los datos de las fuentes que se mostrarÃ¡n en los reportes. Los parÃ¡metros a configurar son:

- **Colas:** Es una lista en donde se deben incluir o excluir las colas para mostrar o no sus datos en el reporte.
- **Agentes:** Es una lista en donde se deben incluir o excluir los agentes para mostrar sus datos en el reporte.
- **Fechas:** Se pueden establecer rangos de fechas para el reporte. Se tienen atajos para asignar rangos comunes como: dÃ­a anterior al dÃ­a actual, dÃ­a actual, semana actual, Mes actual y Ãºltimos tres meses.

Una vez establecidos los parÃ¡metros correspondientes se debe hacer click en **Mostrar Reporte**. El tiempo estimado en que se muestran los datos puede variar dependiendo de las capacidades computacionales del servidor, asÃ­ como de la cantidad de data y rangos de fecha seleccionados.

![PÃ¡gina de inicio de reportes de Asternic](/assets/home_asternic.FRee2pUu.webp)

## Consideraciones importantes [â](#consideraciones-importantes)

- En la lista de **colas** y **agentes** disponibles solamente los que hayan tenido interacciones (llamadas, chats, etc.) en la `PBX`. Otros elementos que no hayan tenido interacciones no se mostrarÃ¡n aunque estÃ©n correctamente creados y configurados en la `PBX` hasta que tengan su primera interacciÃ³n.
- En tÃ©rminos generales, se recomienda incluir todos los elementos de las listas de **colas** y **agentes** para no omitir informaciÃ³n crucial de manera involuntaria, (desbordamiento de llamadas, transferencias entre agentes).
- De manera predeterminada, los reportes disponibles de `Asternic Call Center Stats` se pueden generar a partir del mes en el que el servicio haya sido instalado en la `PBX`. Para incluir rangos anteriores es necesario modificar la configuraciÃ³n de registros desde la base de datos.

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
