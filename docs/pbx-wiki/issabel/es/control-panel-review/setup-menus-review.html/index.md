---
title: "Revisando los menÃºs de configuraciÃ³nâ\x80\x8B"
source: https://ccmanual.issabel.com/es/control-panel-review/setup-menus-review.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Revisando los menÃºs de configuraciÃ³n [â](#revisando-los-menus-de-configuracion)

  

El `Panel Manager` de `Issabel Contact Center` permite configurar usuarios, permisos, detalles de botones y opciones. TambiÃ©n le permitirÃ¡ instalar, desinstalar y configurar plugins del panel. El mÃ³dulo lee informaciÃ³n de configuraciÃ³n del backend y la utiliza para rellenar sus propias tablas. Para acceder a este administrador, desde la interfaz de administraciÃ³n de la `PBX` es necesario navegar a: `Contact Center` â `Panel Manager`. TambiÃ©n es posible acceder mediante la url: `https://dominio_pbx/fop2/admin/`. Al ingresar, se muestran los diferentes menÃºs de configuraciÃ³n, que se describe a continuaciÃ³n:

## Dashboard [â](#dashboard)

El `Dashboard` o `Tablero` del `Panel Manager` muestra un resumen con el nÃºmero de usuarios, botones, plantillas, grupos, campaÃ±as, perfiles, y la versiÃ³n del Chat Broker. AdemÃ¡s, muestra es estado y versiÃ³n del servidor del panel, asÃ­ como el motor de configuraciÃ³n. Desde esta secciÃ³n se puede ingresar a los diferentes mÃ³dulos del `Panel Manager` para su configuraciÃ³n.

![Dashboard de Panel Manager](/assets/panel_manager_dashboard_es.GseC5j7B.webp)

## Usuarios [â](#usuarios)

Desde aquÃ­ pueden administrarse usuarios y permisos para el panel, asÃ­ como tambiÃ©n restringir los botones que se mostrarÃ¡n para un usuario seleccionado y los grupos a los que se desea dicho usuario tenga acceso. TambiÃ©n es posible seleccionar los plugins que se desee activar para el usuario.

![Usuarios de Panel Manager](/assets/panel_manager_users_es.DyntpNd5.webp)

## Botones [â](#botones)

Desde aquÃ­ es posible modificar opciones para la visualizaciÃ³n de botones, como:

- **Nombre**
- **Privacidad:** Para prevenir que una extensiÃ³n sea capaz de escuchar o para ocular el identificador de llamadas.
- **Grupos:** Para agrupar visualmente en el panel.

  
 Es posible tambiÃ©n cambiar el orden de los mismos, ya sea por nombre o nÃºmero usando las respectivas opciones en el menÃº **Acciones**, o bien arrastrando y soltando cada fila para ordenarlos de cualquier modo.

![Botones de Panel Manager](/assets/panel_manager_buttons_es.TwGDi4mz.webp)

## Grupos [â](#grupos)

Los grupos pueden ser usados para restringir la vista de botones en el panel. Puede por ejemplo: crer un grupo con 5 extensiones y asignar ese grupo a un usuario en el menÃº de: **Usuarios**, de forma de que el mismo sÃ³lo pueda ver esas extensiones en su panel.

![Grupos de Panel Manager](/assets/panel_manger_groups_es.whaf7IR7.webp)

## Plantillas [â](#plantillas)

Una plantilla es un conjunto de permisos, grupos y plugins que puede asignarse en un sÃ³lo paso desde el menÃº de **Usuarios** para facilitar la administraciÃ³n de los mismos.

![Plantilla de Panel Manager](/assets/panel_manager_templates_es.HlSyv79A.webp)

## Permisos restrictivos [â](#permisos-restrictivos)

Los Permisos Restrictivos permiten limitar acciones a un grupo de extensiones en particular. Solo deben utilizarse para restringir las acciones a un grupo. Si se desea un modo rÃ¡pido de asignar permisos, se debe usar plantillas en lugar de permisos avanzados, ya que estos permisos solo limitarÃ¡n las acciones que los usuarios podrÃ¡n realizar.

![Permisos de Panel Manager](/assets/panel_manager_permissions_es.bYAbpLUk.webp)

## Complementos o Plugins [â](#complementos-o-plugins)

Desde aquÃ­ es posible instalar, desinstalar, subir y configurar Complementos o plugins para el panel. Se pueden obtener complementos en lÃ­nea desde los repositorios en lÃ­nea, o bien subir y administrar complementos localmente.

![Plugins de Panel Manager](/assets/panel_manager_plugins_es.9WNh7zfe.webp)

## ConfiguraciÃ³n [â](#configuracion)

En configuraciÃ³n pueden modificarse opciones bÃ¡sicas de configuraciÃ³n y apariencia del panel, como habilitar drag&drop, web sockets, cambiar el nÃºmero de lÃ­neas a mostrar por botÃ³n, configurar opciones de presencia, etc.

![ConfiguraciÃ³n de Panel Manager](/assets/panel_manager_configuration_es.tMqTnc9g.webp)

## Dialer o Discador [â](#dialer-o-discador)

FOP2 Dialer es un componente de marcador para la `PBX`, incluido como un complemento de `FOP2` para una fÃ¡cil instalaciÃ³n y administraciÃ³n a travÃ©s de `Panel Manager`.

![Dialer de Panel Manager](/assets/panel_manager_dialer_es.hAAY_IAr.webp)

## Perfiles [â](#perfiles)

Esta secciÃ³n estÃ¡ diseÃ±ada para crear y configurar perfiles, a los cuales se les puede asignar un prefile de cola, url de pop up al timbrar y url de pop up al conectar.

![Perfiles de Panel Manager](/assets/panel_manager_profile_es.y67Uv3mL.webp)

## Scripter [â](#scripter)

Se utilizar para formularios dinÃ¡micos o scripts, ya sea para campaÃ±as entrantes o salientes. Permite mostrar en el Dialer los destinos personalizados que creados en `Issabel` o que aparecerÃ¡n automÃ¡ticamente cuando se creen scripts telefÃ³nicos particulares.   
 Si se tiene instalada esta dependencia, se puede elegir un script para adjuntarlo a la campaÃ±a del Dialer, de modo que cada vez que se realice una llamada y suene, la consola del agente mostrarÃ¡ el script. Esto, en combinaciÃ³n con el marcador y las variables `Asterisk`, son herramientas muy poderosas.

## Chat Broker [â](#chat-broker)

EstÃ¡ diseÃ±ado para manejar y centralizar la mensajerÃ­a instantÃ¡nea entre agentes y clientes, facilitando la comunicaciÃ³n en mÃºltiples canales desde una Ãºnica interfaz.

![Chat Broker de Panel Manager](/assets/chat_broker_main_interface_es.iCDN79pH.webp)

## Chat Analytics [â](#chat-analytics)

Este mÃ³dulo estÃ¡ diseÃ±ado para mostrar datos analÃ­ticos acerca de los chats, Tiene la siguientes opciones:   

- Panel de anÃ¡lisis de chat
- Informe de chats
- DistribuciÃ³n
- DifusiÃ³n
- Informe de DifusiÃ³n

  
 Se pueden filtar los distinos reportes por fechas, canales, agentes, grupos, estados, entre otras mÃ©tricas

![Chat Analytics de Panel Manager](/assets/panel_manager_chat_analytics_es.63EbZg8r.webp)

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
