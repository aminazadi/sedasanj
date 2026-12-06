---
title: "Grabacionesâ\x80\x8B"
source: https://ccmanual.issabel.com/es/pbx-setup/recordings.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Grabaciones [â](#grabaciones)

  

Las `grabaciones` en `Issabel PBX` se refieren a la capacidad del sistema para capturar y almacenar audio de llamadas para diversos propÃ³sitos, como aseguramiento de calidad, cumplimiento, capacitaciÃ³n o resoluciÃ³n de disputas. Esta caracterÃ­stica es un componente vital de muchos sistemas PBX, e `Issabel` proporciona herramientas robustas para gestionar las `grabaciones` de llamadas de manera eficiente.   
 La `grabaciÃ³n` de llamadas en `Issabel Contact Center` se puede configurar fÃ¡cilmente en el panel de administraciÃ³n de `Issabel PBX`. `Issabel Contact Center` tomarÃ¡ como referencia las configuraciones de grabaciÃ³n que estÃ¡n en `Issabel PBX` tanto en Extensiones como en Colas de Servicio.

## CaracterÃ­sticas clave de `grabaciÃ³n` en `Issabel PBX` [â](#caracteristicas-clave-de-grabacion-en-issabel-pbx)

**1. `GrabaciÃ³n` automÃ¡tica de llamadas:**  

- Permite la `grabaciÃ³n` de llamadas automÃ¡ticamente para extensiones, colas o rutas seleccionadas.

**2. `GrabaciÃ³n` bajo demanda:**  

- Permite a los usuarios iniciar y detener manualmente las `grabaciones` durante una llamada utilizando cÃ³digos de funciÃ³n o configuraciones del sistema.

**3. Control granular:**  

- Las `grabaciones` se pueden configurar para:   
  - Extensiones
  - Colas
  - Rutas entrantes y salientes.

**4. Formatos de `grabaciÃ³n`:**  

- Los formatos de archivo de audio comunes incluyen **.wav**, **.wav49**, **.gsm**, entre otros, para compatibilidad y almacenamiento eficiente.

**5. Almacenamiento y recuperaciÃ³n:**  

- Las `grabaciones` se almacenan en el servidor y se pueden acceder a travÃ©s de la interfaz web de `Issabel` en el mÃ³dulo de `Grabaciones`.
- Las `grabaciones` se pueden filtrar por fecha, hora, extensiÃ³n o ruta de la llamada (entrante o saliente).

## `Grabaciones` por extensiÃ³n [â](#grabaciones-por-extension)

Para habilitar la `grabaciÃ³n` por extensiÃ³n, es necesario acceder a la configuraciÃ³n de la extensiÃ³n en `Issabel PBX` y configurar las opciones de grabaciÃ³n:

- **Llamadas Entrantes Externas:** `GrabaciÃ³n` de llamadas entrantes desde fuentes externas.
- **Llamadas Salientes Externas:** `GrabaciÃ³n` de llamadas salientes a fuentes externas.
- **Llamadas Entrantes Internas:** `GrabaciÃ³n` de llamadas recibidas de otras extensiones en el sistema.
- **Llamadas Salientes Internas:** `GrabaciÃ³n` de llamadas realizadas a otras extensiones en el sistema.
- En los cuatro parÃ¡metros anteriores, las opciones son:   
  - **Siempre:** para habilitar la `grabaciÃ³n` para la extensiÃ³n actual independientemente de la configuraciÃ³n de `grabaciÃ³n` de sus padres (colas o rutas).
  - **Indistinto:** para heredar las opciones de `grabaciÃ³n` de la ruta o cola a la que pertenece la extensiÃ³n actual.
  - **Nunca:** para deshabilitar la `grabaciÃ³n` para la extensiÃ³n actual independientemente de la configuraciÃ³n de `grabaciÃ³n` de sus padres (colas o rutas).
- **GrabaciÃ³n a demanda:** Habilitar o deshabilitar la capacidad de realizar `grabaciÃ³n` bajo demanda por medio de un comando. Las reglas de polÃ­tica de llamadas generales aÃºn se aplican y si las llamadas ya se estÃ¡n grabando, no se pueden pausar.
- **PolÃ­tica de Prioridad de GrabaciÃ³n:** Prioridad de la polÃ­tica de `grabaciÃ³n` de llamadas en relaciÃ³n con otras extensiones cuando hay un conflicto entre una extensiÃ³n que desea `grabaciÃ³n` y otra que no la desea. La mÃ¡s alta de las dos determina la polÃ­tica, en caso de empate, la polÃ­tica global (llamante o receptor) determina la polÃ­tica.

![Opciones de grabaciÃ³n de extensiones](/assets/extensions_recording_options_es.oSuBouG0.webp)

### `Grabaciones` de colas [â](#grabaciones-de-colas)

Para habilitar la `grabaciÃ³n` por cola de servicio, es necesario ingresar a la configuraciÃ³n de una cola en `Issabel PBX` y configurar sus opciones de `grabaciÃ³n`:

- **GrabaciÃ³n de llamadas:** Las llamadas entrantes a los agentes se pueden `grabar`. (guardadas en /var/spool/asterisk/monitor). La opciÃ³n "No" deshabilita la `grabaciÃ³n` para la cola actual. Las otras opciones son los formatos en los que se almacenarÃ¡n las `grabaciones` de audio (**wav49**, **wav**, **gsm**).
- **Modo de `grabaciÃ³n`:** Define el momento en que la llamada comenzarÃ¡ la grabaciÃ³n. Elija **Incluir Tiempo Esperando** para que comience la `grabaciÃ³n` tan pronto como la llamada ingrese a la cola, o posponga la `grabaciÃ³n` hasta **Luego de Atendido** y la llamada se conecte con un miembro de la cola.

![Opciones de grabaciÃ³n de colas](/assets/queue_recording_options_es.-LfLNJ8I.webp)

### `Grabaciones` de rutas [â](#grabaciones-de-rutas)

Para habilitar la `grabaciÃ³n` por ruta, es necesario ingresar a la configuraciÃ³n de una ruta entrante o saliente en `Issabel PBX` y configurar sus opciones de `grabaciÃ³n`:

- **`GrabaciÃ³n` de llamadas:** Controla o anula el comportamiento de `grabaciÃ³n` de llamadas para las llamadas que ingresan a este DID. Tiene las siguientes opciones:   
  - **Permitir:** Esta opciÃ³n respetarÃ¡ la configuraciÃ³n normal de `grabaciÃ³n` de llamadas.
  - **Grabar al atender:** Esta opciÃ³n se configura para comenzar la `grabaciÃ³n` cuando la llamada se grabarÃ­a de otra manera, ignorando cualquier configuraciÃ³n que diga lo contrario.
  - **Grabar inmediatamente:** Esta opciÃ³n se configura para comenzar la `grabaciÃ³n` de inmediato, capturando timbres, anuncios, MoH, etc. Nunca deshabilitarÃ¡ la grabaciÃ³n independientemente de la configuraciÃ³n posterior.
  - **Nunca:** Desactiva completamente la grabaciÃ³n de todas las llamadas que pasen por la ruta actual.

![Opciones de grabaciÃ³n de rutas](/assets/recording_options_routes_es.AdceBv7E.webp)

## RevisiÃ³n de `grabaciones` [â](#revision-de-grabaciones)

Para revisar las `grabaciones` de `Issabel Contact Center`, es necesario ingresar a la administraciÃ³n web de `Issabel PBX` y en el menÃº `PBX` seleccionar la opciÃ³n `Grabaciones`. Aplicando los filtros necesarios es posible obtener las `grabaciones` que el sistema ha realizado segÃºn las configuraciones realizadas. Desde esta opciÃ³n se pueden escuchar las `grabaciones` o descargarlas a un disco duro local.

![RevisiÃ³n de grabaciones](/assets/recordings_review.qFtkqeND.webp)

## Mejores prÃ¡cticas para usar `grabaciones` [â](#mejores-practicas-para-usar-grabaciones)

**1. Cumplimiento legal:**  

- AsegÃºrese de que la `grabaciÃ³n` de llamadas cumpla con las leyes y regulaciones locales, que a menudo requieren notificar a los participantes de la `grabaciÃ³n`.

**2. ProtecciÃ³n de la privacidad:**  

- Implemente control de acceso para restringir quiÃ©n puede escuchar o descargar las `grabaciones`.

**3. OptimizaciÃ³n del almacenamiento:**  

- Utilice formatos de audio comprimidos como **.gsm** para ahorrar espacio en disco.
- Archive `grabaciones` mÃ¡s antiguas en soluciones de almacenamiento externas.

**4. Seguridad:**  

- Encripte las `grabaciones` para evitar el acceso no autorizado.
- Actualice regularmente `Issabel PBX` para corregir vulnerabilidades.

  

La funciÃ³n de `grabaciones` en `Issabel PBX` es una herramienta poderosa para monitorear y gestionar las comunicaciones dentro de una organizaciÃ³n. Con opciones de configuraciÃ³n flexibles, almacenamiento seguro y acceso fÃ¡cil, las `grabaciones` pueden mejorar significativamente la productividad, el cumplimiento y el servicio al cliente cuando se usan adecuadamente.

  

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
