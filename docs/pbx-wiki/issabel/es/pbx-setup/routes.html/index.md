---
title: "Rutasen Issabel PBXâ\x80\x8B"
source: https://ccmanual.issabel.com/es/pbx-setup/routes.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# `Rutas` en Issabel PBX [â](#rutas-en-issabel-pbx)

  

En `Issabel PBX`, las `rutas` son configuraciones esenciales que definen cÃ³mo se dirigen las llamadas dentro y fuera del sistema PBX. Las `rutas` aseguran que las llamadas lleguen a sus destinos previstos, ya sea que se originen desde extensiones internas, lÃ­neas telefÃ³nicas externas o llamadas entrantes desde la PSTN o proveedores de VoIP.

## DefiniciÃ³n de `Rutas` [â](#definicion-de-rutas)

Las `rutas` son configuraciones que definen cÃ³mo se dirigen las llamadas dentro del sistema. Especifican el camino que debe tomar una llamada para llegar a su destino, ya sea que la llamada se origine desde dentro de la `PBX` (una extensiÃ³n interna) o desde fuera (lÃ­neas externas o troncales). Las `rutas` aseguran que las llamadas se procesen correctamente segÃºn reglas predefinidas.   
 Las `rutas` son esenciales para:

- Gestionar llamadas entrantes desde nÃºmeros externos.
- Dirigir llamadas salientes de usuarios internos al mundo exterior.
- Organizar y priorizar los flujos de comunicaciÃ³n dentro de la `PBX`.

## Tipos de `Rutas` [â](#tipos-de-rutas)

**1. `Rutas` Entrantes:**  

- Manejan llamadas entrantes desde fuentes externas.
- Dirigen llamadas a destinos internos como extensiones, IVRs, colas o buzÃ³n de voz.
- ComÃºnmente asociadas con DIDs (MarcaciÃ³n Directa Entrante) y/o patrones de identificaciÃ³n de llamadas.

**2. `Rutas` Salientes:**  

- Gestionan llamadas salientes desde extensiones internas a nÃºmeros externos.
- Definen cÃ³mo se envÃ­an las llamadas a las lÃ­neas troncales (por ejemplo, PSTN, troncales SIP).
- A menudo se configuran con patrones de marcado para asegurar el enrutamiento adecuado segÃºn el nÃºmero marcado.

### ConfiguraciÃ³n de `Rutas` [â](#configuracion-de-rutas)

Configurar `rutas` entrantes y salientes en `Issabel PBX` es esencial para gestionar el flujo de llamadas, tanto entrantes como salientes. Estas `rutas` determinan cÃ³mo se manejan las llamadas segÃºn su origen y destino, permitiendo un control eficiente del trÃ¡fico telefÃ³nico. Basado en las configuraciones de `rutas`, es posible establecer un sistema que optimice la comunicaciÃ³n tanto para agentes como para clientes, mejorando la eficiencia operativa general.

## Rutas Entrantes [â](#rutas-entrantes)

Estas `rutas` gestionan cÃ³mo se manejan las llamadas provenientes del mundo exterior por la `PBX`. Son crÃ­ticas para enrutar llamadas entrantes a los destinos internos correctos, como IVRs, extensiones, colas o grupos de timbrado.   
 Para crear y configurar una `ruta` entrante, es necesario iniciar sesiÃ³n en la interfaz web del PBX con una cuenta que tenga permisos administrativos. Luego, navegue a `PBX` â `ConfiguraciÃ³n de PBX` â `Conectividad` â `Rutas Entrantes`.

![Acceso a rutas entrantes](/assets/inbound_routes_access_es.YCcmQ6Es.webp)

### ParÃ¡metros de Rutas Entrantes [â](#parametros-de-rutas-entrantes)

Se mostrarÃ¡ un formulario para crear una nueva ruta entrante. Los principales parÃ¡metros de este tipo de `rutas` se describen a continuaciÃ³n:

- **DescripciÃ³n:** Campo para proporcionar una descripciÃ³n para identificar la `ruta`.
- **NÃºmero DID (MarcaciÃ³n Directa Entrante):** Campo para ingresar el nÃºmero que se utilizarÃ¡ para enrutar llamadas. Esto puede ser un nÃºmero especÃ­fico o un patrÃ³n.
- **NÃºmero de IdentificaciÃ³n de Llamadas:** Permite enrutar segÃºn el nÃºmero de telÃ©fono del llamante entrante.
- **Ruta de Prioridad de IdentificaciÃ³n de Llamadas:** Esto afecta solo a las rutas de Caller ID donde no se especifica un nÃºmero DID. Si estÃ¡ marcado, las llamadas con este Caller ID se enrutarÃ¡n a la `ruta`, incluso si hay una `ruta` para el nÃºmero DID que se llamÃ³. El comportamiento normal es que la `ruta` del nÃºmero DID tome las llamadas. Si hay una `ruta` especÃ­fica de nÃºmero DID/Caller ID para el ID de llamada actual, esa `ruta` aÃºn tomarÃ¡ la llamada cuando se llame a ese nÃºmero DID.

![ParÃ¡metros de rutas entrantes 1](/assets/inbound_routes_parameters_1_es.0ojlzXPZ.webp)

![ParÃ¡metros de rutas entrantes 2](/assets/inbound_routes_parameters_2_es.Da0UcBq6.webp)

![ParÃ¡metros de rutas entrantes 3](/assets/inbound_routes_parameters_3_es.Ml560T99.webp)

## Rutas Salientes [â](#rutas-salientes)

Estas `rutas` gestionan llamadas iniciadas desde la PBX (extensiones internas) a nÃºmeros externos. Definen cÃ³mo se procesan estas llamadas y quÃ© troncal se utiliza.   
 Para crear y configurar una ruta saliente, es necesario iniciar sesiÃ³n en la interfaz web del PBX con una cuenta que tenga permisos administrativos. Luego, navegue a `PBX` â `ConfiguraciÃ³n de PBX` â `Conectividad` â `Rutas Salientes`.

![Acceso a rutas salientes](/assets/outbound_routes_access_es.8qOnd3dp.webp)

### ParÃ¡metros de Rutas Salientes [â](#parametros-de-rutas-salientes)

Se mostrarÃ¡ un formulario para crear una nueva `ruta` saliente. Los principales parÃ¡metros de este tipo de `rutas` se describen a continuaciÃ³n:

- **Nombre de `Ruta`:** Campo para asignar un nombre descriptivo que facilite la identificaciÃ³n.
- **Patrones de Marcado:**  
  - Definen el formato de los nÃºmeros que deben usar esta ruta.
  - Los patrones tÃ­picamente incluyen: Prefijos especÃ­ficos, cÃ³digos de Ã¡rea o cÃ³digos de paÃ­s, comodines para coincidir con mÃºltiples nÃºmeros, entre otros.
  - **Ejemplos de Patrones de Marcado:**  
    - **9|NXXXXXX** â Elimina el 9 y enruta nÃºmeros locales de 7 dÃ­gitos.
    - **1NXXNXXXXXX** â Coincide con nÃºmeros de larga distancia de 11 dÃ­gitos en EE.UU.
    - **011.** â Coincide con llamadas internacionales que comienzan con 011.
- **Secuencia de Troncales para `Rutas` Coincidentes:**  
  - Las `rutas` salientes definen quÃ© troncal (PSTN o proveedor de VoIP) manejarÃ¡ la llamada.
  - Las troncales se seleccionan en orden de prioridad. Si la primera troncal falla, el sistema intenta con la siguiente.
- **IdentificaciÃ³n de Llamadas de `Ruta`:** Caller ID opcional para ser utilizado para la `ruta`. Si se establece, esto anularÃ¡ todos los Caller IDs especificados excepto:   
  - Identificaciones de Llamadas de Emergencia de la extensiÃ³n/dispositivo si la `ruta` actual estÃ¡ marcada como una Ruta de Emergencia.
  - IdentificaciÃ³n de Llamadas de la troncal si la troncal estÃ¡ configurada para forzar su IdentificaciÃ³n de Llamadas.
  - Identificaciones de Llamadas de llamadas reenviadas (CF, SÃ­gueme, Grupos de Timbrado, etc.).
  - Identificaciones de Llamadas de ExtensiÃ³n/Usuario si estÃ¡ marcado.
- **ContraseÃ±a de `Ruta`:**  
  - Una `ruta` puede solicitar a los usuarios una contraseÃ±a antes de permitir que las llamadas progresen. Esto es Ãºtil para restringir llamadas a destinos internacionales o nÃºmeros 1-900.
  - Se puede usar una contraseÃ±a numÃ©rica o la `ruta` a un archivo de contraseÃ±a de autenticaciÃ³n.
  - Deje este campo en blanco para no solicitar contraseÃ±a.
- **Tipo de `Ruta`:**  
  - La opciÃ³n Emergencia harÃ¡ cumplir el uso de la configuraciÃ³n de IdentificaciÃ³n de Llamadas de Emergencia de un dispositivo (si estÃ¡ configurado). Seleccione esta opciÃ³n si la `ruta` actual se utiliza para llamadas de emergencia (es decir, 911).
  - La opciÃ³n Intra-CompaÃ±Ã­a tratarÃ¡ a la `ruta` actual como una conexiÃ³n intra-compaÃ±Ã­a, preservando la informaciÃ³n de IdentificaciÃ³n de Llamadas interna en lugar del Caller ID saliente de la extensiÃ³n o troncal.
- **PosiciÃ³n de la `Ruta`:** Especifica donde insertar la `ruta` actual o reubicarla en relaciÃ³n con otras `rutas`.
- **PIN:** Sirve para establecer un PIN para usar. Si usa esta opciÃ³n, deje el campo ContraseÃ±a de la `Ruta` en blanco.

![ParÃ¡metros de rutas salientes 1](/assets/outbound_routes_parameters_1_es.ZkWx6F7_.webp)

![ParÃ¡metros de rutas salientes 2](/assets/outbound_routes_parameters_2_es.3qO_wlwn.webp)

## Mejores PrÃ¡cticas para configurar `Rutas` [â](#mejores-practicas-para-configurar-rutas)

**1. Usar Patrones EspecÃ­ficos:** Evite patrones demasiado genÃ©ricos para evitar que las llamadas se enruten incorrectamente.

**2. Establecer Prioridades:** Evite patrones demasiado genÃ©ricos para evitar que las llamadas se enruten incorrectamente.

**3. Asegurar Rutas Salientes:** Restringir el acceso a rutas de alto costo (por ejemplo, internacionales) para prevenir el uso indebido o el fraude.

**4. Probar Regularmente:** Pruebe periÃ³dicamente las rutas entrantes y salientes para asegurar su correcto funcionamiento.

**5. Documentar Configuraciones:** Mantenga registros de las configuraciones de rutas para la resoluciÃ³n de problemas y actualizaciones.

## Casos de usos comunes para `Rutas` [â](#casos-de-usos-comunes-para-rutas)

**Rutas Entrantes:**  

- **Enrutamiento de Llamadas Multi-Departamento:** Use DIDs para enrutar llamadas a departamentos especÃ­ficos automÃ¡ticamente.
- **Enrutamiento VIP:** Enrutar llamadas de clientes especÃ­ficos a agentes prioritarios.
- **Enrutamiento Basado en el Tiempo:** Dirigir llamadas a agentes en vivo durante el horario laboral y al buzÃ³n de voz fuera del horario laboral.

**Rutas Salientes:**  

- **OptimizaciÃ³n de Costos:** Enrutar llamadas a la troncal disponible mÃ¡s barata segÃºn el tipo de llamada (local, nacional, internacional).
- **Enrutamiento de Respaldo:** Usar troncales secundarias para conmutaciÃ³n por error en caso de falla de la troncal principal.
- **PolÃ­ticas de RestricciÃ³n:** Restringir el acceso a troncales especÃ­ficas para ciertos usuarios o extensiones.

## Ventajas de una configuraciÃ³n adecuada de `Rutas` [â](#ventajas-de-una-configuracion-adecuada-de-rutas)

**1. Manejo Eficiente de Llamadas:** Asegura que las llamadas se dirijan rÃ¡pida y correctamente al destino adecuado.

**2. Ahorro de Costos:** Enruta las llamadas a travÃ©s de la troncal o proveedor mÃ¡s rentable.

**3. Confiabilidad:** Las opciones de conmutaciÃ³n por error proporcionan respaldo durante interrupciones.

**4. Mayor Seguridad:** Previene el uso no autorizado de rutas salientes de alto costo.

**5. Mejora en la Experiencia del Cliente:** Las `rutas` entrantes personalizadas aseguran que los llamantes lleguen al departamento deseado de manera eficiente.

  

Las `rutas` en `Issabel PBX` son fundamentales para gestionar tanto las llamadas entrantes como las salientes. Al configurar las `rutas` de manera efectiva, las empresas pueden optimizar el manejo de llamadas, reducir costos y mejorar la experiencia general de telefonÃ­a tanto para clientes como para empleados. El uso adecuado de patrones de marcado, la priorizaciÃ³n de troncales y el enrutamiento basado en el tiempo aseguran un sistema de comunicaciÃ³n flexible y confiable.

  

Como el todos los mÃ³dulos de configuraciÃ³n pbx, en el de `rutas`, cada campo configurable tiene un signo de interrogaciÃ³n al lado derecho de su nombre, y al pasar el mouse o hacer clic sobre este signo, se muestra informaciÃ³n importante acerca del campo, la cual puede servir como guÃ­a para su configuraciÃ³n.

  

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
