---
title: "Acerca de agentes estÃ¡ticos y miembros dinÃ¡micosâ\x80\x8B"
source: https://ccmanual.issabel.com/es/pbx-setup/about-static-and-dynamic-agents.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Acerca de agentes estÃ¡ticos y miembros dinÃ¡micos [â](#acerca-de-agentes-estaticos-y-miembros-dinamicos)

  

En `Issabel PBX`, la distinciÃ³n entre miembros estÃ¡ticos y dinÃ¡micos en `colas` es un aspecto importante de la configuraciÃ³n de colas y la distribuciÃ³n de llamadas. Ambos tipos de agentes tienen casos de uso especÃ­ficos dependiendo de las necesidades del centro de llamadas u organizaciÃ³n. Esto se puede configurar en el Ã¡rea de `Miembros de la Cola` de la vista de configuraciÃ³n de una `cola`.

![Miembros de la Cola](/assets/queue_members_es.DjsTitdP.webp)

A continuaciÃ³n se presenta una explicaciÃ³n detallada de cada tipo:

## Agentes EstÃ¡ticos [â](#agentes-estaticos)

Los agentes estÃ¡ticos estÃ¡n asignados permanentemente a una `cola`. Sus extensiones siempre estÃ¡n incluidas en la configuraciÃ³n de la cola, y no necesitan iniciar o cerrar sesiÃ³n manualmente para recibir llamadas. Estos agentes son ideales para situaciones donde se espera que ciertos miembros del personal manejen siempre las llamadas de una `cola` especÃ­fica.   
  
 Los agentes estÃ¡ticos son extensiones que se asume estÃ¡n siempre disponibles en una `cola`. Estos agentes no necesitan iniciar ni cerrar sesiÃ³n en la `cola`, pues estÃ¡n siempre disponibles.   
  
 Se pueden listar las extensiones que desee reciban llamados de esta `cola` siempre, una por lÃ­nea.   
  
 AdemÃ¡s, se puede incluir extensiones de sistemas remotos o nÃºmeros externos (debe existir una ruta saliente vÃ¡lida para esos nÃºmeros externos). Puede colocar una penalidad luego del nÃºmero de agente agregando una "," seguida del nÃºmero de penalidad.   
  
 TambiÃ©n se puede usar el modo avanzado de miembros prefijando el nÃºmero de extensiÃ³n con la letra S, P, X, Z, D o A. Esto forzarÃ¡ a que el miembro de `cola` sea marcado a su dispositivo como estÃ© definido en Asterisk: SIP, PJSIP, IAX2, ZAP, DAHDI o Agent. Este modo es para usuarios avanzados y estarÃ¡ pasando por alto el plan de marcado estandar de Issabel. Si las restricciones de agente no estÃ¡n configuradas a 'Extensiones Solamente' tendrÃ¡ probelmas con las transferencias a voicemail. Tenga en cuenta tambiÃ©n que el canal Agent ha sido deprecado en `Asterisk 11` y no existe mÃ¡s en `Asterisk 13` o superior.

### CaracterÃ­sticas clave de los Agentes EstÃ¡ticos [â](#caracteristicas-clave-de-los-agentes-estaticos)

  

**1. Siempre Disponibles:**  

- Los agentes estÃ¡ticos se consideran siempre activos para la `cola` mientras su telÃ©fono o extensiÃ³n estÃ© registrado y disponible.
- Si su telÃ©fono estÃ¡ fuera de lÃ­nea o no disponible, la `cola` aÃºn intentarÃ¡ enrutar llamadas a su extensiÃ³n, lo que podrÃ­a resultar en llamadas fallidas si no se configura correctamente.

**2. Definidos en la ConfiguraciÃ³n de la Cola:**  

- Los agentes estÃ¡ticos se agregan directamente a la configuraciÃ³n de la `cola` en la secciÃ³n "Lista de Agentes" durante la configuraciÃ³n de la cola.
- Ejemplo de asignaciÃ³n de un agente estÃ¡tico:
`SIP/101Â   
Â SIP/102Â   
Â SIP/103`

**3. Sin Inicio/Cierre de SesiÃ³n Manual:**  

- Los agentes estÃ¡ticos no tienen la capacidad ni la necesidad de iniciar o cerrar sesiÃ³n en la `cola` dinÃ¡micamente. Siempre se consideran participantes activos de la `cola`.

**4. Caso de Uso:**  

- Ideal para roles fijos como personal de soporte a tiempo completo, representantes de ventas o agentes de servicio al cliente que manejan llamadas de manera constante durante el horario laboral.

**5. Manejo de Llamadas:**  

- Las llamadas se enrutan a los agentes estÃ¡ticos segÃºn la estrategia de timbrado configurada en la `cola` (por ejemplo, timbrar a todos, el menos reciente, en rotaciÃ³n, etc).

### ConfiguraciÃ³n de Agentes EstÃ¡ticos [â](#configuracion-de-agentes-estaticos)

- Navegue a `PBX` â `ConfiguraciÃ³n de PBX` â `Aplicaciones` â `Colas`.
- En la secciÃ³n `Miembros de la Cola`: Agregue las extensiones de los agentes en el campo de lista de `Agentes EstÃ¡ticos` (por ejemplo, `SIP/101`).

### Ventajas de los Agentes EstÃ¡ticos [â](#ventajas-de-los-agentes-estaticos)

- **Simplicidad:** No es necesario que los agentes inicien o cierren sesiÃ³n; siempre son parte de la `cola`.
- **Previsibilidad:** Los administradores pueden confiar en que ciertas extensiones siempre estarÃ¡n disponibles para la `cola`.
- **Facilidad de ConfiguraciÃ³n:** Una vez configurados, los agentes son parte permanente de la `cola` sin requerir acciones adicionales.

### Limitaciones de los Agentes EstÃ¡ticos [â](#limitaciones-de-los-agentes-estaticos)

- Si un agente estÃ¡tico no estÃ¡ disponible (por ejemplo, no estÃ¡ en su escritorio o estÃ¡ fuera de lÃ­nea), las llamadas a la extensiÃ³n de ese agente pueden fallar a menos que la cola estÃ© configurada con reintentos o destinos de respaldo.
- Si un agente estÃ¡tico no estÃ¡ disponible (por ejemplo, no estÃ¡ en su escritorio o estÃ¡ fuera de lÃ­nea), las llamadas a la extensiÃ³n de ese agente pueden fallar a menos que la cola estÃ© configurada con reintentos o destinos de respaldo.

## Miembros DinÃ¡micos [â](#miembros-dinamicos)

Los miembros dinÃ¡micos no estÃ¡n asignados permanentemente a una `cola`. En su lugar, deben iniciar y cerrar sesiÃ³n manualmente en la cola utilizando cÃ³digos de funciÃ³n o acciones especÃ­ficas dentro de `Issabel PBX`. Este tipo de agente es Ãºtil para situaciones donde los agentes no siempre estÃ¡n disponibles o donde su participaciÃ³n en una cola es flexible.   
  
 Los miembros dinÃ¡micos son extensiones o nÃºmeros de callback que pueden iniciar y cerrar sesiÃ³n en la `cola`. Cuando un miembro inicia sesiÃ³n, lo harÃ¡ con la penalidad indicada aquÃ­ (especificada luego del nÃºmero de extensiÃ³n, separado por coma). Las extensiones que agregue aquÃ­ NO iniciarÃ¡n sesiÃ³n en la `cola` de forma automÃ¡tica.

### CaracterÃ­sticas clave de los Agentes EstÃ¡ticos [â](#caracteristicas-clave-de-los-agentes-estaticos-1)

  

**1. Inicio/Cierre de SesiÃ³n Manual:**  

- Los agentes pueden iniciar o cerrar sesiÃ³n en una `cola` segÃºn sea necesario, generalmente utilizando un cÃ³digo de funciÃ³n (por ejemplo, \*45).
- Ejemplo de cÃ³digos de funciÃ³n:   
  - `*45` para alternar el inicio/cierre de sesiÃ³n para todas las `colas`.
  - `*45<nÃºmero_de_cola>` para iniciar o cerrar sesiÃ³n en una cola especÃ­fica.

**2. Flexibilidad:**  

- Los miembros dinÃ¡micos pueden decidir cuÃ¡ndo estÃ¡n disponibles para recibir llamadas. Por ejemplo, el personal a tiempo parcial o los empleados que manejan mÃºltiples responsabilidades pueden iniciar sesiÃ³n solo cuando estÃ©n listos para recibir llamadas.

**3. Definidos Temporalmente:**  

- Los miembros dinÃ¡micos no estÃ¡n listados permanentemente en la configuraciÃ³n de la cola. En su lugar, su participaciÃ³n se determina por su estado de inicio de sesiÃ³n.

**4. Caso de Uso:**  

- Ideal para agentes a tiempo parcial, trabajadores remotos o empleados que manejan llamadas solo durante ciertos momentos del dÃ­a.
- Adecuado para empleados con mÃºltiples roles que pueden necesitar gestionar otras tareas cuando no estÃ¡n registrados en la `cola`.

**5. Manejo de Llamadas:**  

- Las llamadas se enrutan solo a los agentes registrados, asegurando que los agentes no disponibles no se incluyan en el proceso de distribuciÃ³n.

### ConfiguraciÃ³n de Miembros DinÃ¡micos [â](#configuracion-de-miembros-dinamicos)

- Navegue a `PBX` â `ConfiguraciÃ³n de PBX` â `Aplicaciones` â `Colas`.
- En la secciÃ³n `Miembros de la Cola`: Agregue las extensiones de los agentes en el campo de lista de `Miembros DinÃ¡micos` (por ejemplo, `SIP/101`).
- Proporcione la contraseÃ±a de la `cola` si los agentes necesitarÃ¡n iniciar sesiÃ³n para ingresar a esa `cola`

### Ventajas de los Miembros DinÃ¡micos [â](#ventajas-de-los-miembros-dinamicos)

- **Flexibilidad:** Los agentes pueden gestionar su disponibilidad, haciendo que este enfoque sea ideal para horarios variables.
- **Eficiencia:** Las llamadas solo se enrutan a los agentes que estÃ¡n activamente registrados, reduciendo el riesgo de llamadas no contestadas.
- **Escalabilidad:** Los miembros dinÃ¡micos permiten una participaciÃ³n temporal o bajo demanda, lo cual es Ãºtil para manejar volÃºmenes de llamadas pico.

### Limitaciones de los Miembros DinÃ¡micos [â](#limitaciones-de-los-miembros-dinamicos)

- **Dependencia de las Acciones del Agente:** Si los agentes olvidan iniciar o cerrar sesiÃ³n, puede afectar el manejo de llamadas y el rendimiento de la cola.
- **GestiÃ³n Adicional:** Requiere mÃ¡s monitoreo para asegurar que los agentes inicien y cierren sesiÃ³n segÃºn sea necesario.

## Agentes EstÃ¡ticos vs Miembros DinÃ¡micos [â](#agentes-estaticos-vs-miembros-dinamicos)

| Aspecto | Agentes EstÃ¡ticos | Miembros DinÃ¡micos |
| --- | --- | --- |
| Flexibilidad | Fijo; siempre activo. | Flexible; los agentes controlan la disponibilidad. |
| Inicio/Cierre de SesiÃ³n | No requerido. | Requerido usando la contraseÃ±a de la `cola` u otras herramientas. |
| Caso de Uso | Manejadores de llamadas a tiempo completo o dedicados. | Manejadores de llamadas a tiempo parcial o bajo demanda. |
| ConfiguraciÃ³n | Agregado directamente en la configuraciÃ³n de la cola. | Gestionado dinÃ¡micamente por los agentes. |
| Riesgo de Llamadas Perdidas | Mayor si los telÃ©fonos de los agentes no estÃ¡n disponibles. | Menor ya que solo se llama a los agentes activos. |

## Casos de Uso para Agentes EstÃ¡ticos y Miembros DinÃ¡micos [â](#casos-de-uso-para-agentes-estaticos-y-miembros-dinamicos)

- **Agentes EstÃ¡ticos:**  
  - Un equipo de soporte al cliente a tiempo completo siempre listo para responder llamadas.
  - Departamentos de ventas donde los agentes siempre estÃ¡n en sus escritorios durante el horario laboral.
- **Miembros DinÃ¡micos:**  
  - Trabajadores remotos que inician sesiÃ³n durante turnos especÃ­ficos.
  - Empleados que manejan mÃºltiples roles y solo toman llamadas ocasionalmente.
  - Personal temporal durante perÃ­odos de alta demanda.

  

La elecciÃ³n entre agentes estÃ¡ticos y miembros dinÃ¡micos depende de las necesidades operativas de su organizaciÃ³n. Los agentes estÃ¡ticos son confiables para el manejo constante de llamadas, mientras que los miembros dinÃ¡micos ofrecen flexibilidad para la participaciÃ³n bajo demanda. El sistema de colas de Issabel PBX admite ambas configuraciones, lo que permite a los administradores crear una soluciÃ³n de gestiÃ³n de llamadas robusta y escalable.

  

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
