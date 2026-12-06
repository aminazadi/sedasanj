---
title: "Troncales en Issabel PBX: Una VisiÃ³n General Integralâ\x80\x8B"
source: https://ccmanual.issabel.com/es/pbx-setup/trunks.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Troncales en Issabel PBX: Una VisiÃ³n General Integral [â](#troncales-en-issabel-pbx-una-vision-general-integral)

  

En `Issabel PBX`, una `troncal` es una vÃ­a de comunicaciÃ³n que conecta el sistema PBX a una red externa, como la Red TelefÃ³nica PÃºblica Conmutada (PSTN), proveedores de VoIP u otro sistema PBX. Las `troncales` son esenciales para habilitar llamadas entrantes y salientes y sirven como columna vertebral del enrutamiento de llamadas y la conectividad en el entorno PBX.   
 Para acceder al mÃ³dulo de `troncales`, es necesario ingresar a la interfaz de administraciÃ³n de `PBX` con una cuenta que tenga permisos administrativos. Dentro de la lista en la barra lateral, es necesario abrir el menÃº desplegable para: PBX, y seleccionar la opciÃ³n: ConfiguraciÃ³n de PBX.   
 Una vez allÃ­, dentro del menÃº de la barra de navegaciÃ³n superior, es necesario abrir el menÃº desplegable para: Conectividad, y seleccionar la opciÃ³n: `LÃ­neas troncales`.

![Acceso a Troncales](/assets/trunks_access_es.fZ5TkBJr.webp)

## DefiniciÃ³n de `Troncales` [â](#definicion-de-troncales)

Una `troncal` es esencialmente una configuraciÃ³n que define cÃ³mo `Issabel PBX` se comunica con sistemas externos o proveedores de servicios. ActÃºa como un puente para enviar y recibir trÃ¡fico de voz. Las `troncales` pueden ser fÃ­sicas (por ejemplo, lÃ­neas ISDN) o virtuales (por ejemplo, troncales SIP o IAX).

## Tipos de `Troncales` en Issabel PBX [â](#tipos-de-troncales-en-issabel-pbx)

`Issabel PBX` admite varios tipos de `troncales`, dependiendo del mÃ©todo de comunicaciÃ³n:

**1. `Troncales` SIP:**  

- Las `troncales` SIP (Protocolo de Inicio de SesiÃ³n) son el tipo mÃ¡s comÃºn utilizado en los sistemas VoIP modernos.
- Utilizan internet para transmitir trÃ¡fico de voz y son altamente escalables y rentables.
- Las `troncales` SIP se configuran con detalles como la direcciÃ³n del servidor SIP del proveedor, nombre de usuario, contraseÃ±a y detalles de registro.

**2. `Troncales` IAX:**  

- Las `troncales` IAX (Intercambio Inter-Asterisk) son una alternativa a SIP, a menudo utilizadas para sistemas basados en Asterisk.
- IAX es particularmente eficiente para atravesar NAT y puede multiplexar mÃºltiples llamadas en un solo flujo UDP.
- Ideal para conectar dos sistemas PBX basados en `Asterisk`.

**3. `Troncales` DAHDI/AnÃ¡logas:**  

- Estas `troncales` utilizan lÃ­neas analÃ³gicas fÃ­sicas o la Interfaz de Dispositivo HÃ­brido de Acceso Digital (DAHDI) para la conectividad.
- ComÃºnmente utilizadas con lÃ­neas PSTN o ISDN tradicionales.
- Requiere tarjetas de hardware compatibles instaladas en el servidor PBX.

**4. `Troncales` Personalizadas:**  

- Configuraciones personalizadas para configuraciones avanzadas o no estÃ¡ndar.
- Permite la integraciÃ³n con sistemas o protocolos especializados.

## ConfiguraciÃ³n de `Troncales` [â](#configuracion-de-troncales)

Configurar troncales SIP en `Issabel Contact Center` es esencial para permitir la comunicaciÃ³n entre el sistema del Centro de Contacto y la red telefÃ³nica pÃºblica (PSTN). Al configurar `troncales` basadas en las mejores prÃ¡cticas, puede asegurar una comunicaciÃ³n fluida y de alta calidad tanto para llamadas internas como externas. A continuaciÃ³n se presentan los parÃ¡metros mÃ¡s importantes a considerar para crear y configurar troncales SIP de manera efectiva, que son las mÃ¡s utilizadas.

AparecerÃ¡ un formulario para crear una `cola`. A continuaciÃ³n se presentan los parÃ¡metros mÃ¡s importantes para crear y configurar `colas` en `Issabel PBX`.

- **Nombre de la lÃ­nea `Troncal`:** Campo para la asignaciÃ³n de un nombre amigable para una fÃ¡cil identificaciÃ³n (por ejemplo, "Proveedor de Troncal SIP X").
- **Detalles del par:** Son los parÃ¡metros de conexiÃ³n con el proveedor de servicios. Estos pueden variar de acuerdo con el tipo de lÃ­nea `tronal` y las especificaciones recibidas por el proveedor.
- **Puerto:** Es el puerto de conexiÃ³n, generalmente es 5060, a menos que su proveedor indique lo contrario.
- **Detalles del usuario:** Campo para proporcionar los detalles del usuario (nombre de usuario, contraseÃ±a, entre otros) para la conexiÃ³n con el proveedor de servicios. El formato puede variar de acuerdo con el tipo de lÃ­nea `troncal` y el proveedor.

![ParÃ¡metros de Troncales 1](/assets/trunks_general_settings_es.Xr2m6XAr.webp)

![ParÃ¡metros de Troncales 2](/assets/trunks_parameters_2_es.dt_uY_e3.webp)

![ParÃ¡metros de Troncales 3](/assets/trunks_parameters_3_es.sxZPjT7L.webp)

## Tipos de `Troncales` en Issabel PBX [â](#tipos-de-troncales-en-issabel-pbx-1)

Las `troncales` se utilizan para habilitar la comunicaciÃ³n en varios escenarios:

**1. Llamadas Entrantes:**  

- Las `troncales` reciben llamadas de redes externas y las enrutan al sistema PBX.
- **Ejemplo:** Un cliente marca el nÃºmero de telÃ©fono pÃºblico de una empresa (a travÃ©s de una lÃ­nea PSTN o un DID SIP), y la llamada se enruta a una extensiÃ³n interna o cola.

**2. Llamadas Salientes:**  

- Las `troncales` permiten a los usuarios internos del PBX realizar llamadas externas.
- **Ejemplo:** Un empleado marca un nÃºmero externo, y la llamada se enruta a travÃ©s de la troncal SIP al destino.

**3. Conectividad PBX-a-PBX:**  

- Las `troncales` conectan mÃºltiples sistemas `PBX` para una comunicaciÃ³n fluida entre oficinas o sucursales.
- **Ejemplo:** Una troncal SIP conecta el PBX de la oficina principal con el PBX de una sucursal.

## Ventajas de las `Troncales` en `Issabel PBX` [â](#ventajas-de-las-troncales-en-issabel-pbx)

**1. Rentabilidad:**  

- Las troncales SIP reducen costos en comparaciÃ³n con las lÃ­neas PSTN tradicionales, especialmente para llamadas de larga distancia o internacionales.

**2. Escalabilidad:**  

- Las troncales virtuales como SIP o IAX pueden escalar fÃ¡cilmente para acomodar volÃºmenes de llamadas aumentados.

**3. Flexibilidad:**  

- Admite mÃºltiples tipos de `troncales`, lo que permite la integraciÃ³n con varios proveedores y sistemas.

**4. Confiabilidad:**  

- Las opciones de conmutaciÃ³n por error aseguran una comunicaciÃ³n ininterrumpida al cambiar automÃ¡ticamente a troncales de respaldo si la principal falla.

**5. CaracterÃ­sticas Avanzadas:**  

- Las troncales habilitan caracterÃ­sticas como DID (MarcaciÃ³n Directa Entrante), que permite enrutar llamadas a extensiones especÃ­ficas segÃºn el nÃºmero marcado.

## ConfiguraciÃ³n de `Troncales` en `Issabel PBX` [â](#configuracion-de-troncales-en-issabel-pbx)

Para configurar una `troncal` en `Issabel PBX`:

**1. Acceder a la ConfiguraciÃ³n de PBX:**  

- Inicie sesiÃ³n en la interfaz de administraciÃ³n de `Issabel PBX`.
- Navegue a `PBX` â `ConfiguraciÃ³n de PBX` â `Conectividad` â `LÃ­neas troncales`.
- Seleccione el tipo de `troncal` requerido (`SIP`, `PJSIP`, `DADHi`, `IAX2`, `ENUM`, `DUNDi`, `Personalizado`).

**2. Configurar Detalles de la `Troncal`:**  

- Complete los campos requeridos, incluyendo el nombre de la `troncal`, configuraciones de salida y detalles de registro.

**3. Probar la `Troncal`:**  

- Realice llamadas de prueba para asegurar que la `troncal` estÃ© configurada correctamente tanto para la comunicaciÃ³n entrante como saliente.

## Problemas Comunes y SoluciÃ³n de Problemas [â](#problemas-comunes-y-solucion-de-problemas)

**1. Problemas de Registro:**  

- Verifique el formato de la cadena de registro y las credenciales.
- Verifique la conectividad con el servidor del proveedor.

**2. Problemas de Calidad de Llamada:**  

- Ajuste las preferencias de cÃ³dec para que coincidan con los requisitos del proveedor.
- AsegÃºrese de tener suficiente ancho de banda para las llamadas VoIP.

**3. Fallos en Llamadas Salientes:**  

- Verifique los patrones de marcado en las rutas de salida.
- Compruebe si la troncal estÃ¡ correctamente seleccionada para las llamadas salientes.

**4. Fallos en Llamadas Entrantes:**  

- AsegÃºrese de que el enrutamiento DID estÃ© configurado correctamente.
- Verifique las configuraciones de entrada de la `troncal`.

Las `troncales` son una parte fundamental de `Issabel PBX`, permitiendo una comunicaciÃ³n fluida con redes y sistemas externos. Al comprender los diferentes tipos de `troncales` y sus configuraciones, los administradores pueden optimizar el enrutamiento de llamadas, mejorar la confiabilidad y reducir costos. Las `troncales` correctamente configuradas aseguran una soluciÃ³n de telefonÃ­a robusta y escalable para empresas de todos los tamaÃ±os.

  

Como el todos los mÃ³dulos de configuraciÃ³n pbx, en el de `troncales`, cada campo configurable tiene un signo de interrogaciÃ³n al lado derecho de su nombre, y al pasar el mouse o hacer clic sobre este signo, se muestra informaciÃ³n importante acerca del campo, la cual puede servir como guÃ­a para su configuraciÃ³n.

  

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
