---
title: "InstallaciÃ³n del mÃ³dulo del Contact Center en Issabel PBXâ\x80\x8B"
source: https://ccmanual.issabel.com/es/installation/contact-center-module-installation.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# InstallaciÃ³n del mÃ³dulo del Contact Center en Issabel PBX [â](#installacion-del-modulo-del-contact-center-en-issabel-pbx)

  

La instalaciÃ³n y configuraciÃ³n de `Issabel Contact Center` es un proceso esencial que permite a las empresas optimizar su comunicaciÃ³n y mejorar la experiencia del cliente. Este sistema, basado en la robusta plataforma de `Asterisk`, proporciona herramientas avanzadas para la gestiÃ³n de llamadas, la automatizaciÃ³n de procesos y la atenciÃ³n personalizada. En este contexto, la correcta implementaciÃ³n y configuraciÃ³n del Contact Center es crucial para asegurar un flujo de trabajo eficiente y una atenciÃ³n al cliente de alta calidad.

  

En esta secciÃ³n de esta documentaciÃ³n, se exploran las actividades clave involucradas en la instalaciÃ³n y configuraciÃ³n de `Issabel Contact Center`, desde la instalaciÃ³n inicial hasta la personalizaciÃ³n de caracterÃ­sticas especÃ­ficas, como la creaciÃ³n de colas de llamadas, la configuraciÃ³n de `IVR`, y la integraciÃ³n con sistemas externos. Estas actividades no solo son fundamentales para el funcionamiento diario del `Contact Center`, sino que tambiÃ©n sientan las bases para una comunicaciÃ³n efectiva y un servicio al cliente excepcional.

## InstalaciÃ³n del mÃ³dulo `Issabel Contact Center` [â](#instalacion-del-modulo-issabel-contact-center)

Ahora es necesario ejecutar nuevamente el comando de instalaciÃ³n:

bash

```
yum install issabel-contact-center
```

- El sistema analizarÃ¡ los repositorios disponibles, y al encontrar la opciÃ³n adecuada iniciarÃ¡ nuevamente el proceso de instalaciÃ³n del mÃ³dulo `Issabel Contact Center`.

![InstalaciÃ³n de mÃ³dulo de Issabel Contact Center](/assets/install_issabel_contact_center_1.bwmD2YC8.webp)

- Durante la instalaciÃ³n del mÃ³dulo, el sistema mostrarÃ¡ algunas dependencias a instalar junto con su tamaÃ±o, y preguntarÃ¡ si puede continuar. En todos los casos es necesario dar una respuesta afirmativa

![InstalaciÃ³n de mÃ³dulo de Issabel Contact Center](/assets/install_issabel_contact_center_2.J7y1aXaA.webp)

![InstalaciÃ³n de mÃ³dulo de Issabel Contact Center](/assets/install_issabel_contact_center_3.kFQYrloG.webp)

- SÃ­ el proceso de instalaciÃ³n concluye correctamente, se mostrarÃ¡ un mensaje como el mostrado el la siguiente imagen

![InstalaciÃ³n de mÃ³dulo de Issabel Contact Center](/assets/install_issabel_contact_center_4.OTLFwr-h.webp)

Finalmente es necesario reiniciar el servicio de `FOP2`:

bash

```
service fop2 restart
```

- Si el servicio se reinicia de manera correcta, la salida mostrarÃ¡ un mensaje como el que se muestra a continuaciÃ³n:

```
Restarting fop2 (via systemctl):                           [  OK  ]
[root@server]#
```

## VerificaciÃ³n de instalaciÃ³n [â](#verificacion-de-instalacion)

Es posible verificar la instalaciÃ³n del mÃ³dulo de `Issabel Contact Center` ingresando a la interfaz de administraciÃ³n de la PBX mediante un navegar con una cuenta con permisos de administrador, y en la lista de la barra lateral aparecerÃ¡ un menÃº desplegable con el nombre de `Contact Center`, y tres submenÃºs: `Panel`, `Panel Manager` y `Reportes`

![VerificaciÃ³n de instalaciÃ³n del mÃ³dulo de Contact Center](/assets/contact_center_sidebar_panel_es.3X0zX9QO.webp)

TIP

Se recomienda seguir todos los pasos antes mencionados para no tener problemas durante el proceso de instalaciÃ³n.

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
