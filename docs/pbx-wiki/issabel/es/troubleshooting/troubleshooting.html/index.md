---
title: "SoluciÃ³n de problemasâ\x80\x8B"
source: https://ccmanual.issabel.com/es/troubleshooting/troubleshooting.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# SoluciÃ³n de problemas [â](#solucion-de-problemas)

  

Esta secciÃ³n incluye las soluciones a los problemas comunes dentro de la configuraciÃ³n de `Issabel Contact Center`.

## Fallo en la conexiÃ³n del Dialer en el Panel Manager de `Issabel Contact Center` [â](#fallo-en-la-conexion-del-dialer-en-el-panel-manager-de-issabel-contact-center)

Al intentar ingresar al **Dialer** dentro de **Panel Manager** de `Issabel Contact Center`, es posible que aparezcan errores de conexiÃ³n que no permitan acceder a esta secciÃ³n ni crear o configurar campaÃ±as, grupos, nÃºmeros, disposiciones, entre otras. Ante este tipo de errores, en la mayorÃ­a de los casos, la causa puede estar relacionada con las variables de canal (**channelvars**) de la configuraciÃ³n de `Asterisk` de la `PBX`. Para verificar esta causal, se debe ingresar a la `PBX` a travÃ©s de **SSH** y ejecutar el siguiente comando:

bash

```
  grep channelvar /etc/asterisk/manager*
```

Se deberÃ­a obtener lo siguiente:

bash

```
  /etc/asterisk/manager.conf:channelvars=DIALERID,DIALERVAR
```

Si no se observan los valores `DIALERID` y `DIALERVAR`, confirma que esta es la causa del problema. Sin embargo, la mejor manera de solucionarlo no es modificando directamente el archivo de configuraciÃ³n de `Asterisk`, sino a travÃ©s de la interfaz de la `PBX`.  
 Para eso, es necesario acceder a la interfaz de administraciÃ³n de la `PBX` con una cuenta que tenga permisos de administraciÃ³n y navegar a `ConfiguraciÃ³n PBX` â `Configuraciones` â `ConfiguraciÃ³n del administrador de Asterisk`. AhÃ­, en el campo **Variables del canal**, se debe agregar los valores: `DIALERID` y `DIALERVAR`, como se muestra a continuaciÃ³n:

![Agregar valores de Dialer a configuraciÃ³n de Asterisk](/assets/channelvars_asterisk_manager_troubleshooting.tAQXU_SW.webp)

En la mayorÃ­a de los casos esto solucionarÃ¡ el problema de conexiÃ³n con el **Dialer**.

## System is not available right now [â](#system-is-not-available-right-now)

Al intentar conectarse a la consola de agente al `Panel Manager`, es posible que se arroje el error: "System is no available right now". Este error puede estar causado por varios motivos, desde el puerto **tcp/4445** cerrado en algun [firewall](/es/previous-requirements/firewall-setup.html), o que el servicio de **fop2** no esta corriendo (**fop2 server** detenido), o a mas alto nivel que el certificado **ssl** no esta configurado en **fop2**. Para verificar temas de certificados, se puede ejecutar el siguiente comando:

bash

```
  /usr/local/fop2/setSSL.sh
```

y luego:

bash

```
  service fop2 restart
```

TambiÃ©n es posible verificar las rutas de los certificados desde el archivo de configuraciÃ³n de **fop2** con el siguiente comando:

bash

```
  sudo cat /usr/local/fop2/fop2.cfg
```

Dentro del contenido de este archivo de configuraciÃ³n se encontrarÃ¡n las rutas del archivo y llave correspondientes al certificado de seguridad.

bash

```
  ...
  ; If you access fop2 via https, browsers will try to use wss (Secure 
  ; web sockets) and for that it requires a certificate file and key file,
  ; the same ones you have in your web server configuration. Be sure to
  ; specify the correct certificates, the defaults are the ones for a 
  ; regular Centos installation:
  ;
  ssl_certificate_file=/etc/pki/tls/certs/localhost.crt
  ssl_certificate_key_file=/etc/pki/tls/private/localhost.key
  ...
```

La variable que guarda la ruta para el archivo del certificado de seguridad **SSL** es: **ssl\_certificate\_file**, y su ruta predeterminada es: **/etc/pki/tls/certs/localhost.crt**. La variable que guarda la ruta para la llave del certificado de seguridad **SSL** es: **ssl\_certificate\_key\_file**, y su ruta predeterminada es: **/etc/pki/tls/private/localhost.key**. Estas rutas apuntan al certificado autofirmado generado durante la instalaciÃ³n de `Issabel`. Es necesario cambiar el contenido de estas variables con las rutas del archivo y llave del certificado de seguridad **SSL**, cuya ubicaciÃ³n dependerÃ¡ del proveedor del certificado instalado. Para modificar el archivo de configuraciÃ³n de FOP2 se debe ejecutar el siguiente comando:

bash

```
  sudo vim /usr/local/fop2/fop2.cfg
```

Y modificar:

bash

```
  ssl_certificate_file=/<ruta_de_archivo_de_certificado_ssl>
  ssl_certificate_key_file=/<ruta_de_llave_de_certificado_ssl>
```

Posteriormente, es necesario reiniciar el servicio de FOP2:

bash

```
  service fop2 restart
```

De igual manera, es posible verificar y modificar las reglas y restricciones del [firewall](/es/previous-requirements/firewall-setup.html) segÃºn corresponda.

  

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
