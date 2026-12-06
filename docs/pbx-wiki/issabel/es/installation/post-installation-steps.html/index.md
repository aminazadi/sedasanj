---
title: "Consideraciones post instalaciÃ³nâ\x80\x8B"
source: https://ccmanual.issabel.com/es/installation/post-installation-steps.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Consideraciones post instalaciÃ³n [â](#consideraciones-post-instalacion)

  

Una vez que se ha instalado existosamente el mÃ³dulo de `Issabel Contact Center`, y se ha registrado una licencia vÃ¡lida, es necesario realizar algunas verificaciones para comprobar que el mÃ³dulo estÃ© funcionando correctamente.

## VerificaciÃ³n de funcionamiento de `Panel` de operador de `Issabel Contact Center` [â](#verificacion-de-funcionamiento-de-panel-de-operador-de-issabel-contact-center)

Para verificar el funcionamiento de la secciÃ³n de `Panel` de Operador, se debe ingresar a la interfaz de administraciÃ³n de la PBX mediante un navegador con una cuenta que tenga permisos de administraciÃ³n. Una vez ahÃ­, es necesario ubicar el mÃ³dulo de `Contact Center` situado en la lista de la barra lateral:

![MÃ³dulo de Contact Center](/assets/contact_center_sidebar_panel_es.3X0zX9QO.webp)

La primera secciÃ³n que requiere verificaciÃ³n es la del `Panel`, la cual estÃ¡ ubicada como primera opciÃ³n dentro del submenÃº de `Contact Center`.

![SecciÃ³n de Panel de operador en mÃ³dulo de Issabel Contact Center](/assets/panel_access_es.TsGmFo_w.webp)

Al ingresar a esta secciÃ³n, el navegeador intentarÃ¡ conectarse al puerto 4445 a travÃ©s del protocolo `xmlsockets` del servidor. TambiÃ©n es posible ingresar a secciÃ³n con el url: `dominio_PBX/fop2`.

![Intento de conexiÃ³n de navegador por el puerto 4445 FOP2](/assets/fop2_panel_connect_attemp_es.XSWHSxIc.webp)

## ConexiÃ³n existosa de `Panel` de operador [â](#conexion-existosa-de-panel-de-operador)

Si la conexiÃ³n es exitosa, se mostrarÃ¡ un formulario de inicio de sesiÃ³n para ingresar como agente.

![ConexiÃ³n exitosa panel de operador FOP2](/assets/panel-fop2-connected-successfully_es.1OO6ckUQ.webp)

## ConexiÃ³n fallida de `Panel` de Opeardor [â](#conexion-fallida-de-panel-de-opeardor)

Si despuÃ©s de varios intentos la conexiÃ³n falla, se mostrarÃ¡ un mensaje correspondiente en la pantalla. Esto puede estar causado por diversas razones. MÃ¡s adelante se revisan las mÃ¡s comunes.

![ConexiÃ³n fallida de panel de operador FOP2](/assets/unable_to_connect_panel_fop2_es.F5pr2KFs.webp)

## VerificaciÃ³n de ruta de certificado de seguridad en configuraciÃ³n de `FOP2` [â](#verificacion-de-ruta-de-certificado-de-seguridad-en-configuracion-de-fop2)

La principal causa de la falla de conexiÃ³n del `Panel` de Operador del mÃ³dulo de `Contact Center` puede ser un error en la ruta del certificado de seguridad en la configuraciÃ³n de `FOP2`. Como se ha mencionado en otra secciÃ³n de esta documentaciÃ³n, para la correcta instalaciÃ³n del mÃ³dulo de `Contact Center` es necesario haber instalado un certificado de seguridad `SSL` en el servidor de la PBX. Sin embargo, a pesar de haber instalado un certificado `SSL` vÃ¡lido, es posible que la configuraciÃ³n de `FOP2` no actualice la ruta a dicho certificado en su configuraciÃ³n y continue intentando establecer la conexiÃ³n a travÃ©s del uso del certificado autofirmado que se incluye en la instalaciÃ³n de `Issabel`.   
 Para verificar la configuraciÃ³n de `FOP2`, es necesario conectarse al servidor de la PBX a travÃ©s de una lÃ­nea de comandos o terimnal, y verificar el contenido del archivo de configuraciÃ³n de `FOP2` con el siguiente comando:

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

La variable que guarda la ruta para el archivo del certificado de seguridad `SSL` es: `ssl_certificate_file`, y su ruta predeterminada es: `/etc/pki/tls/certs/localhost.crt`. La variable que guarda la ruta para la llave del certificado de seguridad `SSL` es: `ssl_certificate_key_file`, y su ruta predeterminada es: `/etc/pki/tls/private/localhost.key`. Estas rutas apuntan al certificado autofirmado generado durante la instalaciÃ³n de `Issabel`.   
 Es necesario cambiar el contenido de estas variables con las rutas del archivo y llave del certificado de seguridad `SSL`, cuya ubicaciÃ³n dependerÃ¡ del proveedor del certificado instalado. Para modificar el archivo de configuraciÃ³n de `FOP2` se debe ejecutar el siguiente comando:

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

Posteriormente, es necesario reiniciar el servicio de `FOP2`:

bash

```
service fop2 restart
```

A diferencia de los pasos mencionados correspondientes a los mÃ³dulos de `Red`, `Firewall`, y `Fail2ban`, el archivo de configuraciÃ³n de `FOP2` no se actualiza automÃ¡ticamente con las rutas del archivo y llave correspondientes al certificado de seguridad `SSL` durante la instalaciÃ³n del mismo. En la mayorÃ­a de los casos, es necesario modificar el archivo `/usr/local/fop2/fop2.cfg` manualmente.

Una vez, realizados todos estos pasos de verificaciÃ³n, al ingresar nuevamente a la secciÃ³n de `Panel` de Operador dentro del mÃ³dulo de `Contact Center` a travÃ©s de un navegador, la conexiÃ³n deberÃ­a ser exitosa, y se deberÃ­a mostrar el formulario de inicio de sesiÃ³n.

![ConexiÃ³n exitosa panel de operador FOP2](/assets/panel-fop2-connected-successfully_es.1OO6ckUQ.webp)

## VerificaciÃ³n de funcionamiento de `Panel Manager` de `Issabel Contact Center` [â](#verificacion-de-funcionamiento-de-panel-manager-de-issabel-contact-center)

Para verificar el funcionamiento de la secciÃ³n de `Panel Manager`, se debe ingresar a la interfaz de administraciÃ³n de la PBX mediante un navegador con una cuenta que tenga permisos de administraciÃ³n. Una vez ahÃ­, es necesario ubicar el mÃ³dulo de `Contact Center` situado en la lista de la barra lateral, y seleccionar la opciÃ³n `Panel Manager`.

![Acceso a Panel Manager](/assets/panel_manager_access_es.-pKS5Hk7.webp)

SÃ­ se observa un tablero similar al de la imagen mostrada, significa que esta secciÃ³n estÃ¡ funcionando correctamente. Al ser una secciÃ³n de administraciÃ³n, generalmente no suele presentar problemas de conexiÃ³n. TambiÃ©n es posible acceder a esta secciÃ³n con el url: `dominio_PBX/fop2/admin`.

## VerificaciÃ³n de funcionamiento de `Reportes` de `Issabel Contact Center` [â](#verificacion-de-funcionamiento-de-reportes-de-issabel-contact-center)

Para verificar el funcionamiento de la secciÃ³n de `Reportes`, se debe ingresar a la interfaz de administraciÃ³n de la PBX mediante un navegador con una cuenta que tenga permisos de administraciÃ³n. Una vez ahÃ­, es necesario ubicar el mÃ³dulo de `Contact Center` situado en la lista de la barra lateral, y seleccionar la opciÃ³n `Reportes`.

![Acceso a Reportes](/assets/reports_fop2_es.4flUZVJl.webp)

SÃ­ se observa un formulario de inicio de sesiÃ³n para acceder a los reportes, significa que esta secciÃ³n estÃ¡ funcionando correctamente.   
 El funcionamiento de cada una de las secciones del mÃ³dulo de `Issabel Contact Center` (`Panel`, `Panel Manager`, y `Reportes`), se revisan detalladamente en una secciÃ³n posterior de esta documentaciÃ³n.

TIP

Se recomienda seguir los pasos post instalaciÃ³n del mÃ³dulo de `Contact Center` revisados en esta pÃ¡gina para evitar problemas de funcionamiento del mÃ³dulo

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
