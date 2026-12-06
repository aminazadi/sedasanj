---
title: "CreaciÃ³n de troncales para Twilioâ\x80\x8B"
source: https://ccmanual.issabel.com/es/pbx-setup/twilio-trunks.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# CreaciÃ³n de troncales para Twilio [â](#creacion-de-troncales-para-twilio)

  

Cada proveedor puede tener una manera personalizada de realizar la configuraciÃ³n para conectar una `troncal` con una `PBX`. En esta secciÃ³n, se detalla el procedimiento para conectar `troncales` de `Twilio` con `Issabel PBX`.

## CreaciÃ³n y configuraciÃ³n de troncales en `Twilio` [â](#creacion-y-configuracion-de-troncales-en-twilio)

En primer lugar, es necesario ingresar a la cuenta de `Twilio` en la que se desea conectar la `troncal` y navegar a `Desarrollo` â `CanalizaciÃ³n SIP estÃ¡tica` â `Administrar` â `Troncales`. AquÃ­ se mostrarÃ¡ una lista de las `troncales` disponibles en `Twilio`. Si no se tienes `troncales` disponibles, es posible crear una nueva.

![Acceso a Troncales en Twilio](/assets/create_trunk_access_twilio.hfDjvTg-.webp)

![Crear nueva troncal en Twilio](/assets/create_sip_trunk_twilio.F_b2n8ap.webp)

## ConfiguraciÃ³n de `troncal` en `Twilio` [â](#configuracion-de-troncal-en-twilio)

Una `troncal` en `Twilio` tiene 4 secciones de configuraciÃ³n: **General**, **TerminaciÃ³n**, **Origen**, y **NÃºmeros**.

### ConfiguraciÃ³n General de `troncal` en `Twilio` [â](#configuracion-general-de-troncal-en-twilio)

En esta secciÃ³n se pueden configurar parÃ¡metros globales de la `troncal`, entre los cuales se tienen:   

- **Nombre:** Se refiere a un nombre descriptivo para identificar a la `troncal`. El **SID** de `troncal` es el identificador Ãºnico de esta y se asigna automÃ¡ticamente.
- **GrabaciÃ³n de llamadas:** Cuando esta opciÃ³n estÃ¡ habilitada, se graban todas las llamadas (tanto el trÃ¡fico de origen como el de finalizaciÃ³n) en un modelo de consumo de pago por uso.
- **CanalizaciÃ³n segura:** Se permite habilitar esta opciÃ³n para proteger las comunicaciones distribuidas a travÃ©s de Internet pÃºblico cifrando la seÃ±alizaciÃ³n con **Seguridad de la capa de transporte (TLS)** y cifrando los medios con el **Protocolo de transporte seguro en tiempo real (SRTP)**.
- **Transferencia de llamadas (SIP REFER):** Este parÃ¡metro permite transferir una llamada activa de un terminal a otra. Una llamada puede transferirse a otro terminal **SIP** a la **PSTN**.
- **Funciones adicionales:** Existen parÃ¡metros adicionales que se pueden configurar y habilitar, como por ejemplo: informaciÃ³n de voz, bÃºsqueda CNAM, Permisos GeogrÃ¡ficos, y llamadas de emergencia.

![ConfiguraciÃ³n general de troncales en Twilio 1](/assets/twilio_trunk_general_settings_1.S85RGgpP.webp)

![ConfiguraciÃ³n general de troncales en Twilio 2](/assets/twilio_trunk_general_settings_2.HnRWaZCi.webp)

![ConfiguraciÃ³n general de troncales en Twilio funciones adicionales](/assets/twilio_trunk_general_settings_additional_features.27MZLx1j.webp)

### ConfiguraciÃ³n de terminaciÃ³n de `troncal` en `Twilio` [â](#configuracion-de-terminacion-de-troncal-en-twilio)

En esta secciÃ³n se configura el trÃ¡fico saliente desde la infraestructura de comunicaciones hacia la **RTPC**. Para usar una `troncal` para la terminaciÃ³n, debe tener un **SIP URI** de terminaciÃ³n y al menos un esquema de autenticaciÃ³n (Listas de Control de Acceso IP (**ACL de IP**) o **Listas de Credenciales**), las cuales se utilizarÃ¡n para autenticar la **INVITACIÃN** para las llamadas de terminaciÃ³n entrantes a Twilio. La direcciÃ³n IP a utilizar, generalmente serÃ¡ la que corresponda a la `PBX` que se desea conectar a la `troncal`.

![ConfiguraciÃ³n de terminaciÃ³n de troncales en twilio](/assets/twilio_trunk_termination_sip_uri_credentails_control_lists.DipIWnmT.webp)

Para crear una nueva **ACL de IP** se deben ingresar los siguientes parÃ¡metros:   

- **Propiedades:**
  - **Nombre amigable:** Un nombre descriptivo sin caracteres especiales, espacios, ni mayÃºsculas, hasta 64 caracteres de longitud.
- **Rango de direcciones IP:**
  - **DirecciÃ³n de red CIDR:** **CIDR** significa enrutamiento interdominio sin clases, tambiÃ©n conocido como **red de barra**. Permite asignar y especificar las direcciones de Internet utilizadas en el enrutador interdominio con mayor flexibilidad que con el sistema original de clases de direcciones del protocolo de Internet. Si se desea agregar solo una direcciÃ³n IP a la lista de control de acceso, simplemente se debe seleccionar la opciÃ³n /32.
  - **Nombre amigable:** Un nombre descriptivo sin caracteres especiales, espacios, ni mayÃºsculas, hasta 64 caracteres de longitud.

![ConfiguraciÃ³n de ACL de troncales en Twilio](/assets/twilio_trunk_termination_new_access_control_list.lI6xMRZv.webp)

Para crear una nueva **Lista de credenciale** se deben ingresar los siguientes parÃ¡metros:   

- **Propiedades:**
  - **Nombre amigable:** Un nombre descriptivo sin caracteres especiales, espacios, ni mayÃºsculas, hasta 64 caracteres de longitud.
- **Rango de direcciones IP:**
  - **Nombre de usuario:** Este parÃ¡metro se utilizarÃ¡ para autenticar las solicitudes **SIP**, y debe enviarse en respuesta al desafÃ­o de `Twilio` de la invitaciÃ³n inicial. Puede tener hasta 32 caracteres.
  - **ContraseÃ±a:** Es la contraseÃ±a que usarÃ¡ el usuario para autenticar las solicitudes **SIP**. Debe tener al menos 12 caracteres, al menos un dÃ­gito y usar mayÃºsculas y minÃºsculas.

![ConfiguraciÃ³n de lista de credenciales de troncales en Twilio](/assets/twilio_trunk_termination_new_credential_list.8JTn-3wL.webp)

TambiÃ©n se tiene informaciÃ³n importante acerca de otras acciones posibles como el nÃºmero de llamadas por segundo, la manipulaciÃ³n de **header** e instrucciones sobre llamadas de prueba.

![Configuraciones adicionales de terminaciÃ³n de troncales en Twilio 1](/assets/twilio_trunk_termination_calls_per_second.2LdV6J0J.webp)

![Configuraciones adicionales de terminaciÃ³n de troncales en Twilio 2](/assets/twilio_trunk_termination_header_manipulation_make_call.UkFeAJYu.webp)

### ConfiguraciÃ³n de origen de `troncal` en `Twilio` [â](#configuracion-de-origen-de-troncal-en-twilio)

Esta secciÃ³n permite configurar trÃ¡fico entrante a infraestructura de comunicaciones desde la `PSTN`. Se pueden configurar los siguientes parÃ¡metros:

- **URI de origen:** Permiten configurar la direcciÃ³n IP (o FQDN) del punto de entrada del elemento de red en la infraestructura de comunicaciones `(PBX)`. Es posible configurar mÃºltiples **URI** de origen con diferentes prioridades y ponderaciones. El campo de **prioridad** determina la precedencia de uso de la **URI**. `Twilio` siempre usarÃ¡ primero la **URI** con la prioridad mÃ¡s baja y recurrirÃ¡ a otras **URI** de igual o mayor valor si la sesiÃ³n falla. Si un servicio tiene varias **URI** de origen con la misma prioridad, `Twilio` usarÃ¡ el campo de **ponderaciÃ³n** para determinar quÃ© **URI** usar. La **ponderaciÃ³n** solo es relevante en relaciÃ³n con otras **URI** con la misma prioridad. Generalmente, se debe agregar por lo menos la direcciÃ³n IP o dominio de la `PBX` a la cual se va a conectar a la `troncal`.
- TambiÃ©n se pueden configurar otros parÃ¡metros como la bÃºsqueda de CNAM, recuperaciÃ³n ante desastres, manipulaciÃ³n de **header** y realizar llamadas de prueba.

![ConfiguraciÃ³n de origen twilio 1](/assets/twilio_trunk_origination_origination_uris_cnam_lookup.Rp3H92wx.webp)

![ConfiguraciÃ³n de origen twilio 2](/assets/twilio_trunk_origination_add_origination_url.2McEUZCn.webp)

![ConfiguraciÃ³n de origen twilio 3](/assets/twilio_trunk_origination_additional_features.2daQxXbh.webp)

### ConfiguraciÃ³n de origen de `troncal` en `Twilio` [â](#configuracion-de-origen-de-troncal-en-twilio-1)

Esta sectiÃ³n permite vincular un nÃºmero de telÃ©fono para realizar y recibir las llamadas correspondientes. Para esto, es necesario tener un nÃºmero comprado o importado a la cuenta de `Twilio`. En la lista de nÃºmero disponibles, se debe seleccionar el que se desea asignar a la `troncal`, y vinvularlo a la misma.

![NÃºmeros de troncal en Twilio](/assets/twilio_trunk_numbers_list.GI5844p7.webp)

## ConfiguraciÃ³n de troncales en `Issabel PBX` [â](#configuracion-de-troncales-en-issabel-pbx)

Una vez que se tiene una `troncal` creada y configurada en `Twilio`. Es necesario crear las `troncales` **SIP** correspondientes en la `PBX`. Para la entrada, se deben crear 4 `troncales` en `Issabel PBX`, tomando en cuenta las 4 direcciÃ³n IP de `Twilio`, mediante las cuales se puede direcciÃ³n el trÃ¡fico correspondiente. En cada `troncal` de entrada se deben configurar sus nombres descriptivos tanto en la secciÃ³n de **configuraciÃ³n general**, como en la **configuraciÃ³n saliente**. Dentro de esta Ãºltima, en el campo de **detalles del par**. se debe agregar lo siguiente:

bash

```
type=peer
host=54.172.60.0
transport=udp
port=5060
insecure=port,invite
allow=ulaw
qualify=yes
context=from-pstn-e164-us
```

En cada una de las `troncales` de trÃ¡fico de entrada, se debe implementar una configuraciÃ³n idÃ©ntica, con excepciÃ³n del parÃ¡metro **host**, dentro del campo **detalles del par**, que debe apuntar a las 4 direcciones IP de `Twilio`, las cuales son: **54.172.60.0**, **54.172.60.1**, **54.172.60.2**, y **54.172.60.3**, respectivamente.

TambiÃ©n es necesario crear una `troncal` **SIP** saliente en `Issabel PBX`, y configurar los siguientes campos:

- **Configuraciones generales:**
  - **Nombre de `troncal`:** Nombre descriptivo para la troncal.
  - **Identificador de llamadas salientes:** Identificador de llamadas realizadas en esta `troncal`. Formato: <#######>. TambiÃ©n se puede usar el formato "hidden" <#######> para ocultar el identificador de llamadas enviado a travÃ©s de lÃ­neas digitales si es compatible con E1/T1/J1/BRI/SIP/IAX.
- **Configuraciones Salientes:**
  - **Nombre de `troncal`:** Nombre descriptivo para la troncal. Debe ser Ãºnico

En el campo **detalles del par**, se debe ingresar lo siguiente:

bash

```
host=your-sip-uri.pstn.twilio.com
type=peer
dtmfmode=rfc2833
canreinvite=no
disallow=all
allow=ulaw
insecure=port,invite
username=your-username
secret=your-secret
qualify=yes
```

Donde, el parÃ¡metro **host**, se refiere al **SIP URI** configurado en la secciÃ³n de **terminaciÃ³n** de `troncal` en `Twilio`. AdemÃ¡s, los parÃ¡metros **username** y **secret**, deben ser incluidos de manera obligatorio si se ha agregado una **lista de credenciales** en la configuraciÃ³n de **terminaciÃ³n** de la `troncal` en `Twilio`. En caso, de no tener **listas de credenciales** configuradas, la IP de la `PBX` en la **lista de control de acceso (ACL)** de la configuraciÃ³n de la `troncal` en `Twilio`.  
 Para la `troncal` saliente, se debe configurar tambiÃ©n una **ruta saliente** que la utilice. De igual manera, se pueden configurar rutas entrantes para redireccionar el trÃ¡fico de las `troncales` entrantes creadas. Ver mÃ¡s sobre configuraciÃ³n de [troncales](/es/pbx-setup/trunks.html) y [rutas](/es/pbx-setup/routes.html).  
 Ver mÃ¡s informaciÃ³n sobre `troncales` en `Twilio`

  

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
