---
title: "Colasâ\x80\x8B"
source: https://ccmanual.issabel.com/es/pbx-setup/queues.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Colas [â](#colas)

  

En `Issabel PBX`, una `cola` es una funciÃ³n del sistema que se utiliza para administrar y distribuir llamadas entrantes de manera eficiente a un grupo de agentes o extensiones. Es un componente vital para `Contact Centers` de llamadas o cualquier organizaciÃ³n que maneje un gran volumen de llamadas entrantes, ya que garantiza que las personas que llaman sean enrutadas a los agentes adecuados de manera estructurada y organizada.

## Â¿CÃ³mo funcionan las `colas` en `Issabel PBX`? [â](#Â¿como-funcionan-las-colas-en-issabel-pbx)

**1. Flujo de llamadas:**  

- Una persona que llama marca un nÃºmero enrutado a una `cola` (a travÃ©s de una ruta entrante o IVR).
- La persona que llama se coloca en la `cola` si no hay agentes disponibles inmediatamente.
- SegÃºn la configuraciÃ³n de la `cola`, el sistema determina quÃ© agente manejarÃ¡ la llamada.

**2. Anuncios de `cola`:**  

- Los anuncios periÃ³dicos pueden mantener a las personas que llaman informadas sobre su posiciÃ³n en la `cola` o proporcionar tiempos de espera estimados.
- Estos anuncios pueden ser mensajes grabados personalizados.

**3. AsignaciÃ³n de agente:**  

- Los agentes se pueden asignar a varias colas y las llamadas se enrutan a ellas segÃºn la estrategia de la `cola`.

## ConfiguraciÃ³n de `colas` [â](#configuracion-de-colas)

La configuraciÃ³n de `colas` es fundamental para un uso adecuado de `Issabel Contact Center`, ya que ayuda a gestionar las llamadas tanto entrantes como salientes de manera eficiente, asegurando que los clientes sean atendidos en el orden adecuado y por los agentes correctos. AdemÃ¡s, podrÃ¡s crear un sistema que garantice que las llamadas se gestionen de manera fluida y profesional.

  

En primer lugar es necesario ingresar a la interfaz de administraciÃ³n de la `PBX` con una cuenta que tenga permisos de administraciÃ³n. En la lista de la barra lateral es necesario abrir al menÃº desplegable de `PBX` y seleccionar la opciÃ³n de `ConfiguraciÃ³n PBX`.   
 Una vez ahÃ­, dentro de los menÃºs de la barra superior, se debe desplegar la opciÃ³n `Aplicaciones` y seleccionar la opciÃ³n `Colas`.

![Acceso al mÃ³dulo de colas](/assets/queue_access_es.RDVUGeTz.webp)

## ParÃ¡metros principales: [â](#parametros-principales)

AparecerÃ¡ un formulario para la creaciÃ³n de una `cola`. A continuaciÃ³n, se muestran los parÃ¡metros mÃ¡s importantes para crear y configurar `colas` en `Issabel PBX`.

- **Nombre de la `Cola`:** Se refiere a un nombre descriptivo para la `cola`, que facilite la identificaciÃ³n (por ejemplo, "Soporte TÃ©cnico").
- **NÃºmero de `Cola`:** Establece un nÃºmero que identificarÃ¡ la `cola`.
- **DescripciÃ³n:** Es un breve detalle que explique la funciÃ³n de la `cola`.
- **Seleccionar Agentes:** Se pueden aÃ±adir los agentes que estarÃ¡n disponibles para atender las llamadas de la `cola` a crear. Esto se puede hacer seleccionando las extensiones previamente creadas. Es posible asignar agentes de manera estÃ¡tica y dinÃ¡mica.
- **Estrategia de DistribuciÃ³n:** ParÃ¡metro en el cual se puede seleccionar la estrategia de distribuciÃ³n de llamadas (por ejemplo, "Rondas", "MÃ¡s Llamadas" o "Menor Tiempo de Espera").
- **NÃºmero MÃ¡ximo de Llamadas en Espera:** Es posible establecer un lÃ­mite para las llamadas en espera para evitar la saturaciÃ³n de la `cola`.
- **Tiempo de Espera:** Define un tiempo mÃ¡ximo que las llamadas pueden esperar en la `cola` antes de que se les ofrezca la opciÃ³n de dejar un mensaje o ser redirigidos.
- **Mensajes de Bienvenida:** GrabaciÃ³n con un mensaje que se reproducirÃ¡ cuando una llamadas ingrese a la `cola`.
- **MÃºsica en Espera:** Es posible seleccionar o cargar mÃºsica que se reproducirÃ¡ para las llamadas mientras esperan ser atendidas por un agente de la `cola`.

![ParÃ¡metros de Colas 1](/assets/queue_parameters_1_es.OCWIgxTl.webp)

![ParÃ¡metros de Colas 1](/assets/queue_parameters_2_es.IBJ_vdKW.webp)

![ParÃ¡metros de Colas 1](/assets/queue_parameters_3_es.kb163Eaz.webp)

## Casos de uso para `colas` en `Issabel PBX`: [â](#casos-de-uso-para-colas-en-issabel-pbx)

- **AtenciÃ³n al cliente:** Se puede agregar una `cola` dedicada para llamadas de soporte garantiza que los clientes sean dirigidos a los agentes de soporte adecuados.
- **Departamentos de Ventas:** TambiÃ©n es posible agregar mÃºltiples `colas` para diferentes productos o servicios, cada una con agentes especializados.
- **Soporte multi lenguaje:** Asimismo, es muy Ãºtil tener `colas` separadas para diferentes idiomas, cada una atendida por agentes que dominan el idioma respectivo.
- **GestiÃ³n de alto volumen de llamadas:** Se pueden crear mÃºltiples `colas` para un mismo propÃ³sito, las cuales son esenciales para el manejo eficiente los momentos pico de llamadas sin abrumar a los agentes.

## Beneficios de la `Colas`: [â](#beneficios-de-la-colas)

- **Mayor satisfacciÃ³n del cliente:** El manejo organizado de llamadas minimiza los tiempos de espera y garantiza que los clientes estÃ©n conectados con los agentes adecuados.
- **Mayor productividad de los agentes:** Las llamadas se distribuyen de manera eficiente, evitando la sobrecarga de agentes o el tiempo de inactividad.
- **Escalabilidad:** Las `colas` pueden crecer con la organizaciÃ³n, dando cabida a mÃ¡s agentes o `colas` adicionales segÃºn sea necesario.
- **Informes detallados:** Los informes histÃ³ricos y de monitoreo en tiempo real brindan informaciÃ³n sobre el volumen de llamadas, el rendimiento de los agentes y la eficiencia de las `colas`.
- **Flexibilidad:** Las configuraciones personalizables permiten a las organizaciones adaptar las `colas` a sus necesidades especÃ­ficas.

## Ejemplo del mundo real: [â](#ejemplo-del-mundo-real)

- **Escenario:** Una empresa tiene un departamento de ventas y soporte.
  - **`Cola` de ventas:** Las llamadas se distribuyen mediante la estrategia Ring All para garantizar que cada agente tenga la oportunidad de responder.
  - **`Cola` de soporte** Utiliza la estrategia Menos reciente para distribuir las llamadas de manera justa entre los agentes de soporte.
- Si todos los agentes estÃ¡n ocupados en la cola de soporte, las llamadas se redirigen a un IVR que brinda opciones de autoservicio o recibe un mensaje de correo de voz.

Las `colas` en `Issabel PBX` son una poderosa herramienta para gestionar y distribuir llamadas de manera eficiente en cualquier organizaciÃ³n. Ya sea que estÃ© ejecutando un pequeÃ±o servicio de asistencia tÃ©cnica o un gran centro de llamadas, las `colas` pueden optimizar sus operaciones, mejorar la experiencia del cliente y maximizar la productividad de los agentes. Al aprovechar las amplias opciones de personalizaciÃ³n disponibles, es posible adaptar el sistema para satisfacer los requisitos especÃ­ficos de su organizaciÃ³n.

  

Como el todos los mÃ³dulos de configuraciÃ³n pbx, en el de `colas`, cada campo configurable tiene un signo de interrogaciÃ³n al lado derecho de su nombre, y al pasar el mouse o hacer clic sobre este signo, se muestra informaciÃ³n importante acerca del campo, la cual puede servir como guÃ­a para su configuraciÃ³n.

  

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
