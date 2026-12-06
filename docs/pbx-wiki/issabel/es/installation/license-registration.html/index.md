---
title: "Registro de licencia de de Issabel Contact Centerâ\x80\x8B"
source: https://ccmanual.issabel.com/es/installation/license-registration.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Registro de licencia de de Issabel Contact Center [â](#registro-de-licencia-de-de-issabel-contact-center)

  

Una vez que se ha instalado exitosamente el mÃ³dulo de `Contact Center` de `Issabel`, es necesario registrar una licencia para poder utilizar todas sus funcionalidades completas. Este proceso se realiza en dos etapas:

- Acceder al servidor de la PBX a travÃ©s de una lÃ­nea de comandos o terminal, donde se debe ejecutar el comando correspondiente para registrar la licencia.
- Posteriormente, ingresar a la interfaz grÃ¡fica de Issabel y agregar el cÃ³digo de licencia en el mÃ³dulo License Manager, ubicado en el menÃº Addons.

## Comando de registro [â](#comando-de-registro)

Para registrar una licencia de `Issabel Contact Center`, se debe ejecutar el siguiente comando:

bash

```
/usr/local/fop2/fop2_server --register --rp=http
```

Se mostrarÃ¡ una interfaz interactiva en donde se solicitarÃ¡ ingresar el cÃ³digo de la licencia a registrar.

bash

```
License Activation
------------------

Enter your serial code: <Ingresar cÃ³digo de licencia aquÃ­>
```

Luego de ingresar el cÃ³digo, el sistema evaluarÃ¡ si este estÃ¡ disponible.

bash

```
Serial code available!
```

DespuÃ©s, se solicitarÃ¡ ingresar el nombre del licenciatario, el cual se mostrarÃ¡ en el piÃ© de pÃ¡gina del panel del mÃ³dulo de `Issabel Contact Center`.

bash

```
Enter your licensee name (it will appear on the panel footer)  <Ingresar nombre de licenciatario aquÃ­>
```

Si el registro de la licencia es exitoso, se mostrarÃ¡ un mensaje correspondiente.

bash

```
Registration Successfull

You must restart the FOP2 service to enable the license
```

Ahora, es necesario reiniciar el servicio de `FOP2` para habilitar la licencia registrada. Para esto, se debe ejecutar el comando:

bash

```
service fop2 restart
```

## Registro en License Manager [â](#registro-en-license-manager)

Una vez completado el ingreso de la licencia por consola, es necesario agregarla en el mÃ³dulo License Manager del menÃº Addons de Issabel.   
  
 Para ello, acceda a la interfaz grÃ¡fica de Issabel con privilegios de administrador y dirÃ­jase a: Addons â License Manager.

  

Dentro de esta secciÃ³n, haga clic en el botÃ³n Register Addon License.

![Administrador de Licencias de Issabel](/assets/register-addon-en.CL4VwWh2.webp)

En la ventana que se muestra, ingrese el cÃ³digo de su licencia en el campo Serial, y posteriormente haga clic en Register para completar el proceso.

![Registro de CÃ³digo](/assets/register-code-es.JJnuTsEY.webp)

![CÃ³digo registrado](/assets/code-registered-en.C2Uz0Zsh.webp)

Con esto, se pueden utilizar todas las funcionalidades disponibles en el mÃ³dulo de `Issabel Contact Center` de acuerdo con la licencia registrada.

TIP

Se recomienda seguir todos los pasos antes mencionados para no tener problemas durante el proceso de registro de una licencia de `Issabel Contact Center`.

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
