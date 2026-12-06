---
title: "Configuraciones Previas en Issabel PBXâ\x80\x8B"
source: https://ccmanual.issabel.com/es/contact-center-description/preliminary-configurations.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Configuraciones Previas en Issabel PBX [â](#configuraciones-previas-en-issabel-pbx)

  

Antes de implementar `Issabel Contact Center`, es crucial llevar a cabo una serie de configuraciones previas que aseguren un funcionamiento Ã³ptimo del sistema.   
 Una planificaciÃ³n cuidadosa y una implementaciÃ³n meticulosa aseguran que el sistema funcione de manera eficiente, proporcionando a los agentes y a los clientes una experiencia fluida y efectiva.   
 En los siguientes puntos se detallan los pasos esenciales para las configuraciones previas de `Issabel PBX`.

## InstalaciÃ³n de Issabel PBX [â](#instalacion-de-issabel-pbx)

### Requisitos del Sistema [â](#requisitos-del-sistema)

  

Verificar que el servidor cumpla con los requisitos mÃ­nimos de hardware y software. La instalaciÃ³n se puede realizar tanto en equipos fÃ­sicos como en mÃ¡quinas virtuales soportando la gran mayorÃ­a de proveedores de servicios en la nube.

### VersiÃ³n de Issabel Soportada [â](#version-de-issabel-soportada)

  

Descargar e instalar la versiÃ³n mÃ¡s reciente de `Issabel` 5, considerando que esta versiÃ³n ya cuenta con la actualizaciÃ³n del sistema operativo Rocky Linux 8, con soporte hasta el aÃ±o 2029. De igual forma se debe realizar la instalaciÃ³n de los paquetes necesarios para que `Issabel Contact Center` quede funcional en el servidor.

### Registro de la Instancia de Issabel [â](#registro-de-la-instancia-de-issabel)

  

Antes de poder agregar una licencia del Contact Center, es necesario que la instancia de `Issabel` estÃ© debidamente registrada.

## ConfiguraciÃ³n de Red [â](#configuracion-de-red)

### DirecciÃ³n IP EstÃ¡tica [â](#direccion-ip-estatica)

  

Se recomienda asignar una direcciÃ³n IP estÃ¡tica al servidor para garantizar la estabilidad en las conexiones, si el servidor va a estar publicado en la nube se tiene que asignar una IP pÃºblica la cual estÃ© disponible y accesible desde cualquier lugar o desde los lugares estipulados para la operaciÃ³n del `Contact Center`.

### ConfiguraciÃ³n de Firewall [â](#configuracion-de-firewall)

  

Ajustar las reglas del firewall para permitir el trÃ¡fico de voz y datos, asegurando que los puertos necesarios estÃ©n abiertos. Ajustar las reglas para permitir o denegar las conexiones desde ciertas direcciones IP de acuerdo a las necesidades de operaciÃ³n del `Contact Center`.   
 De igual forma se recomienda la configuraciÃ³n y adecuaciÃ³n de Fail2ban para el monitoreo de conexiones fallidas a travÃ©s de los puertos principales como SSH, Web y SIP, y que se realicen los bloqueos necesarios de forma automÃ¡tica en caso de ingresar datos incorrectos y asÃ­ evitar alguna intrusiÃ³n.

## CreaciÃ³n de Extensiones [â](#creacion-de-extensiones)

La creaciÃ³n de extensiones es un paso esencial para garantizar una comunicaciÃ³n efectiva entre agentes y clientes en el `Issabel Contact Center`.   
 Las extensiones permiten que los agentes realicen y reciban llamadas dentro de las operaciones del `Contact Center`. AdemÃ¡s, son la base que se utiliza en el mÃ³dulo de `Contact Center` para configurar los usuarios que interactÃºan directamente con la plataforma.   
`Issabel` permite crear extensiones utilizando dos drivers de `Asterisk`: **chan\_sip** y **pjsip**. Aunque **chan\_sip** ha sido el driver tradicional, **pjsip** es ahora el predeterminado en las versiones recientes de `Asterisk` debido a su mayor flexibilidad. `Issabel` 5 mantiene compatibilidad con ambos drivers, permitiendo al usuario decidir cuÃ¡l utilizar segÃºn sus necesidades especÃ­ficas.   
 En el caso del `Contact Center`, es posible usar extensiones configuradas con **pjsip**, aunque se recomienda evitar la combinaciÃ³n de ambos drivers (**chan\_sip** y **pjsip**) en el mismo sistema, ya que no pueden compartir el puerto 5060, lo que puede generar confusiÃ³n. Una de las principales ventajas de **pjsip** es que admite registros simultÃ¡neos de mÃºltiples dispositivos bajo una misma cuenta. Esto significa que, al recibir una llamada, pueden sonar al mismo tiempo un telÃ©fono fÃ­sico, un softphone y un webphone, ofreciendo mayor versatilidad en entornos modernos.   
 El proceso de creaciÃ³n de extensiones se realiza desde la interfaz de administraciÃ³n de `Issabel`, en **PBX Configuration**, en el menÃº **applications**.   
 Los campos necesarios son:

- **Tipo de ExtensiÃ³n:** Selecciona el tipo de extensiÃ³n (SIP en este caso).
- **NÃºmero de ExtensiÃ³n:** Asigna un nÃºmero Ãºnico a la extensiÃ³n, que serÃ¡ utilizado para realizar y recibir llamadas.
- **Nombre del Usuario:** Introduce el nombre del usuario o del departamento al que se le asigna la extensiÃ³n.
- **ContraseÃ±a:** Establece una contraseÃ±a segura para proteger el acceso a la extensiÃ³n.

Con estas configuraciones, podrÃ¡s aprovechar al mÃ¡ximo las capacidades de Issabel, garantizando una atenciÃ³n al cliente eficiente y adaptable a las necesidades de tu operaciÃ³n.

![CreaciÃ³n de extensiÃ³n 001](/assets/image001.526FHBJg.png)

![CreaciÃ³n de extensiÃ³n 002](/assets/image002.NXfOeQMJ.png)

## ConfiguraciÃ³n de Colas en Issabel Contact Center [â](#configuracion-de-colas-en-issabel-contact-center)

La configuraciÃ³n de colas en `Issabel Contact Center` es esencial para gestionar las llamadas entrantes y salientes de manera eficiente, asegurando que los clientes sean atendidos en el orden adecuado y por los agentes correctos. Este sistema permite organizar las interacciones de forma fluida y profesional, optimizando la experiencia tanto para los agentes como para los clientes.   
 En `Issabel Contact Center`, las colas son el medio a travÃ©s del cual se asocian grupos de trabajo con agentes a campaÃ±as de voz, ya sean entrantes o salientes (con marcaciÃ³n progresiva o marcaciÃ³n preview). La cola actÃºa como un intermediario que dirige las llamadas de la campaÃ±a hacia los agentes, asignÃ¡ndolas segÃºn la estrategia de marcado definida.

### Principales CaracterÃ­sticas de las Colas en Issabel [â](#principales-caracteristicas-de-las-colas-en-issabel)

  

- **1. DefiniciÃ³n de Grupos de Trabajo:** Las colas definen los grupos de trabajo dentro del `Contact Center`, estableciendo quÃ© agentes manejarÃ¡n las llamadas de una campaÃ±a especÃ­fica.
- **2. AsignaciÃ³n de Agentes:** Para agregar un agente a un grupo de trabajo, su extensiÃ³n debe ser asignada a la cola correspondiente. Esto asegura que las llamadas dirigidas a esa cola puedan ser gestionadas por los agentes adecuados.
- **3. Tipos de Agentes:**
  - **Agentes EstÃ¡ticos:** Permanecen siempre disponibles en la cola, independientemente de si han iniciado sesiÃ³n en su consola de trabajo. Esto puede ocasionar que el marcador les asigne llamadas incluso cuando no estÃ¡n activos.
  - **Agentes DinÃ¡micos:** Deben iniciar sesiÃ³n en la cola para estar disponibles, lo que los hace ideales para entornos donde los agentes no estÃ¡n activos de manera continua. Se recomienda priorizar agentes dinÃ¡micos, a menos que el comportamiento operativo requiere una disponibilidad constante (por ejemplo, un modelo de atenciÃ³n 24/7).

### Mejores PrÃ¡cticas para Configurar Colas [â](#mejores-practicas-para-configurar-colas)

  

- Asigna agentes de forma dinÃ¡mica para evitar problemas operativos, como asignaciones de llamadas a agentes inactivos.
- Define estrategias de marcado claras y alineadas con los objetivos de la campaÃ±a (por ejemplo, estrategias como "mÃ¡s largo en espera" o "rotaciÃ³n uniforme").
- Configura las colas de manera que reflejen las necesidades especÃ­ficas de tus campaÃ±as, asegurando que los agentes adecuados estÃ©n disponibles cuando sea necesario.

Siguiendo estas recomendaciones, las colas de `Issabel Contact Center` pueden configurarse para maximizar la eficiencia operativa y mejorar la experiencia del cliente.

### ParÃ¡metros a configurar [â](#parametros-a-configurar)

  

- **Nombre de la Cola** Asigna un nombre descriptivo para la cola, que facilite la identificaciÃ³n (por ejemplo, "Soporte TÃ©cnico").
- **NÃºmero de Cola** Establece un nÃºmero que identificarÃ¡ la cola.
- **Seleccionar Agentes** AÃ±ade los agentes que estarÃ¡n disponibles para atender las llamadas de esta cola. Esto se puede hacer seleccionando las extensiones previamente creadas.
- **Estrategia de DistribuciÃ³n** Selecciona la estrategia de distribuciÃ³n de llamadas (por ejemplo, "Rondas", "MÃ¡s Llamadas" o "Menor Tiempo de Espera").
- **NÃºmero MÃ¡ximo de Llamadas en Espera** Establece un lÃ­mite para las llamadas en espera para evitar la saturaciÃ³n de la cola.
- **Tiempo de Espera** Define un tiempo mÃ¡ximo que los clientes pueden esperar en la cola antes de que se les ofrezca la opciÃ³n de dejar un mensaje o ser redirigidos.
- **Mensajes de Bienvenida** Configura un mensaje que se reproducirÃ¡ cuando un cliente ingrese a la cola.
- **MÃºsica en Espera** Selecciona o carga una mÃºsica que se reproducirÃ¡ para los clientes mientras esperan ser atendidos.

![Detalle de configuraciÃ³n de la cola](/assets/image003.dOtIjP2E.png)

![Detalle de configuraciÃ³n de la cola](/assets/image004.2a1USP-C.png)

![Detalle de configuraciÃ³n de la cola](/assets/image005.1lRWYFuF.png)

## Otras Configuraciones Previas Requeridas [â](#otras-configuraciones-previas-requeridas)

INFO

**Nota:** Las siguientes configuraciones formar parte del entrenamiento ICA (Issabel Certified Advisor). No ahondaremos en configuraciones extensas, ya que el interesado puede revisar esa documentaciÃ³n.

## ConfiguraciÃ³n de Troncales [â](#configuracion-de-troncales)

La configuraciÃ³n de troncales SIP en `Issabel Contact Center` es esencial para permitir la comunicaciÃ³n entre el sistema de `Contact Center` y la red telefÃ³nica pÃºblica (PSTN). Al configurar las troncales en base a las mejores prÃ¡cticas, podrÃ¡s garantizar una comunicaciÃ³n fluida y de alta calidad tanto para llamadas internas como externas. A continuaciÃ³n, se mencionan los parÃ¡metros mÃ¡s importantes a considerar para crear y configurar troncales SIP de manera efectiva.

- **Nombre de la Troncal:** Asigna un nombre descriptivo que facilite la identificaciÃ³n (por ejemplo, "Troncal SIP Proveedor X").
- **Servidor SIP:** Introduce la direcciÃ³n del servidor SIP proporcionada por tu proveedor de servicios.
- **Puerto:** Generalmente es el 5060, a menos que tu proveedor indique lo contrario.
- **Usuario:** Proporciona el nombre de usuario (ID de extensiÃ³n) que te ha proporcionado el proveedor.
- **ContraseÃ±a:** Introduce la contraseÃ±a asociada a la cuenta SIP.

## ConfiguraciÃ³n de IVR (Respuesta de Voz Interactiva) [â](#configuracion-de-ivr-respuesta-de-voz-interactiva)

La configuraciÃ³n de un sistema de Respuesta de Voz Interactiva (IVR) en `Issabel Contact Center` es esencial para mejorar la experiencia del cliente y optimizar la gestiÃ³n de llamadas. Al dirigir las llamadas a colas especÃ­ficas, puedes asegurarte de que los clientes sean atendidos por los agentes adecuados de manera eficiente. A continuaciÃ³n, se muestra un flujo sencillo el cual puede ser funcional para la mayorÃ­a de las empresas.

- **Estructura del MenÃº:** DiseÃ±a un esquema de cÃ³mo fluirÃ¡n las llamadas a travÃ©s del IVR. Por ejemplo:
  - **OpciÃ³n 1:** Soporte tÃ©cnico
  - **OpciÃ³n 2:** Ventas
  - **OpciÃ³n 3:** Consultas generales
- **SubmenÃºs:** Si es necesario, incluye submenÃºs que permitan a los clientes acceder a opciones mÃ¡s especÃ­ficas.
- **DefiniciÃ³n de Opciones:** Para cada opciÃ³n, define la acciÃ³n correspondiente, como:
  - **Redirigir a Colas:** Selecciona la cola a la que debe ser dirigida la llamada segÃºn la opciÃ³n elegida.
  - **DesvÃ­o a un Agente:** Si es necesario, permite que ciertas opciones se dirijan directamente a agentes especÃ­ficos.
- **GrabaciÃ³n de Mensajes:**
  - **Mensajes de Bienvenida y Opciones:** Graba o sube mensajes que expliquen al cliente las opciones disponibles. AsegÃºrate de que sean claros y concisos.
  - **Instrucciones de NavegaciÃ³n:** Indica a los usuarios cÃ³mo navegar por el menÃº, como âPresione 1 para...â

## ConfiguraciÃ³n de Rutas de Entrada y Salida [â](#configuracion-de-rutas-de-entrada-y-salida)

La configuraciÃ³n de rutas de entrada y salida en Issabel PBX es esencial para gestionar el flujo de llamadas, tanto entrantes como salientes. Estas rutas determinan cÃ³mo se manejan las llamadas en funciÃ³n de su origen y destino, permitiendo un control eficiente del trÃ¡fico telefÃ³nico. En base a estas configuraciones podrÃ¡s establecer un sistema que optimice la comunicaciÃ³n tanto para los agentes como para los clientes, mejorando la eficiencia operativa en general. A continuaciÃ³n, se describen algunos parÃ¡metros para configurar ambas rutas.   
**ParÃ¡metros Rutas de Entrada**

- **DID (Direct Inward Dialing):** Introduce el nÃºmero que se utilizarÃ¡ para enrutar las llamadas. Esto puede ser un nÃºmero especÃ­fico o un patrÃ³n.
- **DescripciÃ³n:** Proporciona una descripciÃ³n para identificar la ruta.
- **Destino de la Llamada:** Selecciona a dÃ³nde se dirigirÃ¡n las llamadas que coincidan con la ruta (puede ser una cola, un IVR, una extensiÃ³n, etc.).

**ParÃ¡metros Rutas de Salida**

- **Nombre de la Ruta:** Asigna un nombre descriptivo que facilite la identificaciÃ³n.
- **DÃ­gitos a Marcar:** Define el patrÃ³n que se utilizarÃ¡ para las llamadas salientes. Esto puede incluir prefijos especÃ­ficos.
- **Seleccionar Troncales:** Asocia las troncales SIP que se utilizarÃ¡n para las llamadas que coincidan con esta ruta.

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)

Antes de implementar `Issabel Contact Center`, es crucial llevar a cabo una serie de configuraciones previas que aseguren un funcionamiento Ã³ptimo del sistema.   
 Una planificaciÃ³n cuidadosa y una implementaciÃ³n meticulosa aseguran que el sistema funcione de manera eficiente, proporcionando a los agentes y a los clientes una experiencia fluida y efectiva.   
 En los siguientes puntos se detallan los pasos esenciales para las configuraciones previas de `Issabel PBX`.

## InstalaciÃ³n de Issabel PBX [â](#instalacion-de-issabel-pbx-1)

### Requisitos del Sistema [â](#requisitos-del-sistema-1)

  

Verificar que el servidor cumpla con los requisitos mÃ­nimos de hardware y software. La instalaciÃ³n se puede realizar tanto en equipos fÃ­sicos como en mÃ¡quinas virtuales soportando la gran mayorÃ­a de proveedores de servicios en la nube.

### VersiÃ³n de Issabel Soportada [â](#version-de-issabel-soportada-1)

  

Descargar e instalar la versiÃ³n mÃ¡s reciente de `Issabel` 5, considerando que esta versiÃ³n ya cuenta con la actualizaciÃ³n del sistema operativo Rocky Linux 8, con soporte hasta el aÃ±o 2029. De igual forma se debe realizar la instalaciÃ³n de los paquetes necesarios para que `Issabel Contact Center` quede funcional en el servidor.

### Registro de la Instancia de Issabel [â](#registro-de-la-instancia-de-issabel-1)

  

Antes de poder agregar una licencia del Contact Center, es necesario que la instancia de `Issabel` estÃ© debidamente registrada.

## ConfiguraciÃ³n de Red [â](#configuracion-de-red-1)

### DirecciÃ³n IP EstÃ¡tica [â](#direccion-ip-estatica-1)

  

Se recomienda asignar una direcciÃ³n IP estÃ¡tica al servidor para garantizar la estabilidad en las conexiones, si el servidor va a estar publicado en la nube se tiene que asignar una IP pÃºblica la cual estÃ© disponible y accesible desde cualquier lugar o desde los lugares estipulados para la operaciÃ³n del `Contact Center`.

### ConfiguraciÃ³n de Firewall [â](#configuracion-de-firewall-1)

  

Ajustar las reglas del firewall para permitir el trÃ¡fico de voz y datos, asegurando que los puertos necesarios estÃ©n abiertos. Ajustar las reglas para permitir o denegar las conexiones desde ciertas direcciones IP de acuerdo a las necesidades de operaciÃ³n del `Contact Center`.   
 De igual forma se recomienda la configuraciÃ³n y adecuaciÃ³n de Fail2ban para el monitoreo de conexiones fallidas a travÃ©s de los puertos principales como SSH, Web y SIP, y que se realicen los bloqueos necesarios de forma automÃ¡tica en caso de ingresar datos incorrectos y asÃ­ evitar alguna intrusiÃ³n.

## CreaciÃ³n de Extensiones [â](#creacion-de-extensiones-1)

La creaciÃ³n de extensiones es un paso esencial para garantizar una comunicaciÃ³n efectiva entre agentes y clientes en el `Issabel Contact Center`.   
 Las extensiones permiten que los agentes realicen y reciban llamadas dentro de las operaciones del `Contact Center`. AdemÃ¡s, son la base que se utiliza en el mÃ³dulo de `Contact Center` para configurar los usuarios que interactÃºan directamente con la plataforma.   
`Issabel` permite crear extensiones utilizando dos drivers de `Asterisk`: **chan\_sip** y **pjsip**. Aunque **chan\_sip** ha sido el driver tradicional, **pjsip** es ahora el predeterminado en las versiones recientes de `Asterisk` debido a su mayor flexibilidad. `Issabel` 5 mantiene compatibilidad con ambos drivers, permitiendo al usuario decidir cuÃ¡l utilizar segÃºn sus necesidades especÃ­ficas.   
 En el caso del `Contact Center`, es posible usar extensiones configuradas con **pjsip**, aunque se recomienda evitar la combinaciÃ³n de ambos drivers (**chan\_sip** y **pjsip**) en el mismo sistema, ya que no pueden compartir el puerto 5060, lo que puede generar confusiÃ³n. Una de las principales ventajas de **pjsip** es que admite registros simultÃ¡neos de mÃºltiples dispositivos bajo una misma cuenta. Esto significa que, al recibir una llamada, pueden sonar al mismo tiempo un telÃ©fono fÃ­sico, un softphone y un webphone, ofreciendo mayor versatilidad en entornos modernos.   
 El proceso de creaciÃ³n de extensiones se realiza desde la interfaz de administraciÃ³n de `Issabel`, en **PBX Configuration**, en el menÃº **applications**.   
 Los campos necesarios son:

- **Tipo de ExtensiÃ³n:** Selecciona el tipo de extensiÃ³n (SIP en este caso).
- **NÃºmero de ExtensiÃ³n:** Asigna un nÃºmero Ãºnico a la extensiÃ³n, que serÃ¡ utilizado para realizar y recibir llamadas.
- **Nombre del Usuario:** Introduce el nombre del usuario o del departamento al que se le asigna la extensiÃ³n.
- **ContraseÃ±a:** Establece una contraseÃ±a segura para proteger el acceso a la extensiÃ³n.

Con estas configuraciones, podrÃ¡s aprovechar al mÃ¡ximo las capacidades de Issabel, garantizando una atenciÃ³n al cliente eficiente y adaptable a las necesidades de tu operaciÃ³n.

![CreaciÃ³n de extensiÃ³n 001](/assets/image001.526FHBJg.png)

![CreaciÃ³n de extensiÃ³n 002](/assets/image002.NXfOeQMJ.png)

## ConfiguraciÃ³n de Colas en Issabel Contact Center [â](#configuracion-de-colas-en-issabel-contact-center-1)

La configuraciÃ³n de colas en `Issabel Contact Center` es esencial para gestionar las llamadas entrantes y salientes de manera eficiente, asegurando que los clientes sean atendidos en el orden adecuado y por los agentes correctos. Este sistema permite organizar las interacciones de forma fluida y profesional, optimizando la experiencia tanto para los agentes como para los clientes.   
 En `Issabel Contact Center`, las colas son el medio a travÃ©s del cual se asocian grupos de trabajo con agentes a campaÃ±as de voz, ya sean entrantes o salientes (con marcaciÃ³n progresiva o marcaciÃ³n preview). La cola actÃºa como un intermediario que dirige las llamadas de la campaÃ±a hacia los agentes, asignÃ¡ndolas segÃºn la estrategia de marcado definida.

### Principales CaracterÃ­sticas de las Colas en Issabel [â](#principales-caracteristicas-de-las-colas-en-issabel-1)

  

- **1. DefiniciÃ³n de Grupos de Trabajo:** Las colas definen los grupos de trabajo dentro del `Contact Center`, estableciendo quÃ© agentes manejarÃ¡n las llamadas de una campaÃ±a especÃ­fica.
- **2. AsignaciÃ³n de Agentes:** Para agregar un agente a un grupo de trabajo, su extensiÃ³n debe ser asignada a la cola correspondiente. Esto asegura que las llamadas dirigidas a esa cola puedan ser gestionadas por los agentes adecuados.
- **3. Tipos de Agentes:**
  - **Agentes EstÃ¡ticos:** Permanecen siempre disponibles en la cola, independientemente de si han iniciado sesiÃ³n en su consola de trabajo. Esto puede ocasionar que el marcador les asigne llamadas incluso cuando no estÃ¡n activos.
  - **Agentes DinÃ¡micos:** Deben iniciar sesiÃ³n en la cola para estar disponibles, lo que los hace ideales para entornos donde los agentes no estÃ¡n activos de manera continua. Se recomienda priorizar agentes dinÃ¡micos, a menos que el comportamiento operativo requiere una disponibilidad constante (por ejemplo, un modelo de atenciÃ³n 24/7).

### Mejores PrÃ¡cticas para Configurar Colas [â](#mejores-practicas-para-configurar-colas-1)

  

- Asigna agentes de forma dinÃ¡mica para evitar problemas operativos, como asignaciones de llamadas a agentes inactivos.
- Define estrategias de marcado claras y alineadas con los objetivos de la campaÃ±a (por ejemplo, estrategias como "mÃ¡s largo en espera" o "rotaciÃ³n uniforme").
- Configura las colas de manera que reflejen las necesidades especÃ­ficas de tus campaÃ±as, asegurando que los agentes adecuados estÃ©n disponibles cuando sea necesario.

Siguiendo estas recomendaciones, las colas de `Issabel Contact Center` pueden configurarse para maximizar la eficiencia operativa y mejorar la experiencia del cliente.

### ParÃ¡metros a configurar [â](#parametros-a-configurar-1)

  

- **Nombre de la Cola** Asigna un nombre descriptivo para la cola, que facilite la identificaciÃ³n (por ejemplo, "Soporte TÃ©cnico").
- **NÃºmero de Cola** Establece un nÃºmero que identificarÃ¡ la cola.
- **Seleccionar Agentes** AÃ±ade los agentes que estarÃ¡n disponibles para atender las llamadas de esta cola. Esto se puede hacer seleccionando las extensiones previamente creadas.
- **Estrategia de DistribuciÃ³n** Selecciona la estrategia de distribuciÃ³n de llamadas (por ejemplo, "Rondas", "MÃ¡s Llamadas" o "Menor Tiempo de Espera").
- **NÃºmero MÃ¡ximo de Llamadas en Espera** Establece un lÃ­mite para las llamadas en espera para evitar la saturaciÃ³n de la cola.
- **Tiempo de Espera** Define un tiempo mÃ¡ximo que los clientes pueden esperar en la cola antes de que se les ofrezca la opciÃ³n de dejar un mensaje o ser redirigidos.
- **Mensajes de Bienvenida** Configura un mensaje que se reproducirÃ¡ cuando un cliente ingrese a la cola.
- **MÃºsica en Espera** Selecciona o carga una mÃºsica que se reproducirÃ¡ para los clientes mientras esperan ser atendidos.

![Detalle de configuraciÃ³n de la cola](/assets/image003.dOtIjP2E.png)

![Detalle de configuraciÃ³n de la cola](/assets/image004.2a1USP-C.png)

![Detalle de configuraciÃ³n de la cola](/assets/image005.1lRWYFuF.png)

## Otras Configuraciones Previas Requeridas [â](#otras-configuraciones-previas-requeridas-1)

INFO

**Nota:** Las siguientes configuraciones formar parte del entrenamiento ICA (Issabel Certified Advisor). No ahondaremos en configuraciones extensas, ya que el interesado puede revisar esa documentaciÃ³n.

## ConfiguraciÃ³n de Troncales [â](#configuracion-de-troncales-1)

La configuraciÃ³n de troncales SIP en `Issabel Contact Center` es esencial para permitir la comunicaciÃ³n entre el sistema de `Contact Center` y la red telefÃ³nica pÃºblica (PSTN). Al configurar las troncales en base a las mejores prÃ¡cticas, podrÃ¡s garantizar una comunicaciÃ³n fluida y de alta calidad tanto para llamadas internas como externas. A continuaciÃ³n, se mencionan los parÃ¡metros mÃ¡s importantes a considerar para crear y configurar troncales SIP de manera efectiva.

- **Nombre de la Troncal:** Asigna un nombre descriptivo que facilite la identificaciÃ³n (por ejemplo, "Troncal SIP Proveedor X").
- **Servidor SIP:** Introduce la direcciÃ³n del servidor SIP proporcionada por tu proveedor de servicios.
- **Puerto:** Generalmente es el 5060, a menos que tu proveedor indique lo contrario.
- **Usuario:** Proporciona el nombre de usuario (ID de extensiÃ³n) que te ha proporcionado el proveedor.
- **ContraseÃ±a:** Introduce la contraseÃ±a asociada a la cuenta SIP.

## ConfiguraciÃ³n de IVR (Respuesta de Voz Interactiva) [â](#configuracion-de-ivr-respuesta-de-voz-interactiva-1)

La configuraciÃ³n de un sistema de Respuesta de Voz Interactiva (IVR) en `Issabel Contact Center` es esencial para mejorar la experiencia del cliente y optimizar la gestiÃ³n de llamadas. Al dirigir las llamadas a colas especÃ­ficas, puedes asegurarte de que los clientes sean atendidos por los agentes adecuados de manera eficiente. A continuaciÃ³n, se muestra un flujo sencillo el cual puede ser funcional para la mayorÃ­a de las empresas.

- **Estructura del MenÃº:** DiseÃ±a un esquema de cÃ³mo fluirÃ¡n las llamadas a travÃ©s del IVR. Por ejemplo:
  - **OpciÃ³n 1:** Soporte tÃ©cnico
  - **OpciÃ³n 2:** Ventas
  - **OpciÃ³n 3:** Consultas generales
- **SubmenÃºs:** Si es necesario, incluye submenÃºs que permitan a los clientes acceder a opciones mÃ¡s especÃ­ficas.
- **DefiniciÃ³n de Opciones:** Para cada opciÃ³n, define la acciÃ³n correspondiente, como:
  - **Redirigir a Colas:** Selecciona la cola a la que debe ser dirigida la llamada segÃºn la opciÃ³n elegida.
  - **DesvÃ­o a un Agente:** Si es necesario, permite que ciertas opciones se dirijan directamente a agentes especÃ­ficos.
- **GrabaciÃ³n de Mensajes:**
  - **Mensajes de Bienvenida y Opciones:** Graba o sube mensajes que expliquen al cliente las opciones disponibles. AsegÃºrate de que sean claros y concisos.
  - **Instrucciones de NavegaciÃ³n:** Indica a los usuarios cÃ³mo navegar por el menÃº, como âPresione 1 para...â

## ConfiguraciÃ³n de Rutas de Entrada y Salida [â](#configuracion-de-rutas-de-entrada-y-salida-1)

La configuraciÃ³n de rutas de entrada y salida en Issabel PBX es esencial para gestionar el flujo de llamadas, tanto entrantes como salientes. Estas rutas determinan cÃ³mo se manejan las llamadas en funciÃ³n de su origen y destino, permitiendo un control eficiente del trÃ¡fico telefÃ³nico. En base a estas configuraciones podrÃ¡s establecer un sistema que optimice la comunicaciÃ³n tanto para los agentes como para los clientes, mejorando la eficiencia operativa en general. A continuaciÃ³n, se describen algunos parÃ¡metros para configurar ambas rutas.   
**ParÃ¡metros Rutas de Entrada**

- **DID (Direct Inward Dialing):** Introduce el nÃºmero que se utilizarÃ¡ para enrutar las llamadas. Esto puede ser un nÃºmero especÃ­fico o un patrÃ³n.
- **DescripciÃ³n:** Proporciona una descripciÃ³n para identificar la ruta.
- **Destino de la Llamada:** Selecciona a dÃ³nde se dirigirÃ¡n las llamadas que coincidan con la ruta (puede ser una cola, un IVR, una extensiÃ³n, etc.).

**ParÃ¡metros Rutas de Salida**

- **Nombre de la Ruta:** Asigna un nombre descriptivo que facilite la identificaciÃ³n.
- **DÃ­gitos a Marcar:** Define el patrÃ³n que se utilizarÃ¡ para las llamadas salientes. Esto puede incluir prefijos especÃ­ficos.
- **Seleccionar Troncales:** Asocia las troncales SIP que se utilizarÃ¡n para las llamadas que coincidan con esta ruta.

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
