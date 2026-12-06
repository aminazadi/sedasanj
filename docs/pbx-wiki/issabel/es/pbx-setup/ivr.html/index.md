---
title: "Respuesta de Voz Interactiva (IVR)â\x80\x8B"
source: https://ccmanual.issabel.com/es/pbx-setup/ivr.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Respuesta de Voz Interactiva (IVR) [â](#respuesta-de-voz-interactiva-ivr)

  

Un sistema de Respuesta de Voz Interactiva (`IVR`) en `Issabel PBX` es un sistema de menÃº telefÃ³nico automatizado que interactÃºa con los llamantes, recopila informaciÃ³n y enruta las llamadas al destino apropiado sin necesidad de un operador humano. Los `IVRs` juegan un papel crÃ­tico en la gestiÃ³n eficiente del flujo de llamadas, mejorando la experiencia del cliente y reduciendo los costos operativos.

## Â¿QuÃ© es un `IVR`? [â](#Â¿que-es-un-ivr)

Un `IVR` es un sistema preconfigurado que utiliza mensajes de audio grabados y tonos DTMF (Dual Tone Multi-Frequency) del teclado del telÃ©fono del llamante para determinar el propÃ³sito de la llamada y enrutarla en consecuencia. En configuraciones mÃ¡s avanzadas, los `IVRs` tambiÃ©n pueden trabajar con reconocimiento de voz para permitir que los llamantes interactÃºen usando su voz.

## CÃ³mo funcionan los `IVRs` en `Issabel PBX` [â](#como-funcionan-los-ivrs-en-issabel-pbx)

**1. Entrada de Llamada:**  

- Un llamante marca un nÃºmero asociado con la `PBX`.
- La llamada se enruta al `IVR` segÃºn las reglas de enrutamiento entrante.

**2. InteracciÃ³n:**  

- El `IVR` reproduce mensajes grabados, como "Presione 1 para Ventas, Presione 2 para Soporte."
- El llamante ingresa su elecciÃ³n usando el teclado de su telÃ©fono (o voz, si el reconocimiento de voz estÃ¡ habilitado).

**3. Enrutamiento:**  

- Basado en la entrada, el `IVR` enruta la llamada al destino apropiado, como una extensiÃ³n, cola, grupo de timbrado o incluso otro `IVR`.

## Componentes Clave del `IVR` en `Issabel PBX` [â](#componentes-clave-del-ivr-en-issabel-pbx)

**1. Mensajes de Audio:**  

- Mensajes pregrabados que guÃ­an a los llamantes a travÃ©s de las opciones del menÃº.
- Pueden ser subidos o grabados directamente a travÃ©s de la interfaz de la `PBX`.

**2. Opciones de MenÃº:**  

- Las opciones presentadas a los llamantes (por ejemplo, "Presione 1 para FacturaciÃ³n").
- Cada opciÃ³n corresponde a una acciÃ³n o destino especÃ­fico.

**3. Entrada DTMF:**  

- La entrada del llamante (por ejemplo, presionar teclas en su telÃ©fono) se utiliza para navegar por el menÃº del `IVR`.

**4. Destinos:**  

- Los puntos finales donde el IVR enruta la llamada, tales como:
  - Extensiones
  - Colas
  - Grupos de timbrado
  - BuzÃ³n de voz
  - Otros `IVRs`
  - NÃºmeros externos

**5. Tiempos de Espera e Entradas InvÃ¡lidas:**  

- Acciones configurables si el llamante no ingresa nada o ingresa una opciÃ³n invÃ¡lida.
- Las opciones incluyen reproducir el menÃº nuevamente, enrutar a un operador o desconectar la llamada.

## ConfiguraciÃ³n del `IVR` [â](#configuracion-del-ivr)

Configurar un sistema de Respuesta de Voz Interactiva (`IVR`) para `Issabel Contact Center` es esencial para mejorar la experiencia del cliente y optimizar la gestiÃ³n de llamadas. Al dirigir las llamadas a colas especÃ­ficas, puede asegurarse de que los clientes sean atendidos por los agentes adecuados de manera eficiente. A continuaciÃ³n se presenta un flujo simple que puede ser funcional para la mayorÃ­a de las empresas.   

- Inicie sesiÃ³n en la interfaz web de Issabel con una cuenta que tenga permisos de administraciÃ³n.
- Navegue a `PBX` â `ConfiguraciÃ³n de PBX` â `Aplicaciones` â `IVR`.

![Acceso al IVR](/assets/ivr_access_es.cSaJ1RMf.webp)

Se mostrarÃ¡ un formulario para configurar un nuevo `IVR`. Sus principales parÃ¡metros se describen a continuaciÃ³n:   

- **Nombre del `IVR`:** El nombre del `IVR` a crear.
- **DescripciÃ³n del `IVR`:** Detalle descriptivo del `IVR`.
- **Anuncio:** GrabaciÃ³n de saludo que se reproducirÃ¡ al ingresar al `IVR`.
- **MarcaciÃ³n Directa:** Proporciona opciones para que los llamantes marquen directamente una extensiÃ³n. La marcaciÃ³n directa puede ser:   
  - Totalmente deshabilitada.
  - Habilitada para todas las extensiones en un sistema.
- **Tiempo de Espera:** Cantidad de tiempo para ser considerado un tiempo de espera.
- **GrabaciÃ³n InvÃ¡lida:** Mensaje que se reproducirÃ¡ antes de enviar al llamante a un destino alternativo debido a que presionÃ³ 0 o recibiÃ³ la cantidad mÃ¡xima de respuestas invÃ¡lidas/no coincidentes (segÃºn lo determinado por Reintentos InvÃ¡lidos).
- **Destino InvÃ¡lido:** Destino al que se enviarÃ¡ la llamada despuÃ©s de que se reproduzca la GrabaciÃ³n InvÃ¡lida.
- **Entradas del `IVR`:**  
  - **Ext:** Cualquier selecciÃ³n de dÃ­gitos se guardarÃ¡ en la variable de canal IVR\_DIGIT\_PRESSED.
  - **Destino:** El destino de la entrada una vez que se presiona el dÃ­gito correspondiente. Los destinos pueden ser el mismo `IVR`, otro `IVR`, colas, anuncios, extensiones, entre otros.

![ParÃ¡metros del IVR 1](/assets/ivr_parameters_1_es.u7iy3ehS.webp)

![ParÃ¡metros del IVR 2](/assets/ivr_parameters_2_es.WdHavQQw.webp)

## ConfiguraciÃ³n Avanzada del `IVR` [â](#configuracion-avanzada-del-ivr)

**1. `IVRs` Anidados:**  

- Crear menÃºs jerÃ¡rquicos vinculando `IVRs` entre sÃ­.
- **Ejemplo:** DespuÃ©s de seleccionar "Presione 1 para Ventas," el llamante escucha otro menÃº para opciones especÃ­ficas de la regiÃ³n.

**2. `IVRs` Basados en el Tiempo:**  

- Enrutar llamadas a diferentes `IVRs` segÃºn la hora del dÃ­a.
- **Ejemplo:** Usar un `IVR` separado para llamadas fuera del horario laboral.

**3. Soporte MultilingÃ¼e:**  

- Ofrecer menÃºs `IVR` en diferentes idiomas reproduciendo mensajes especÃ­ficos segÃºn la selecciÃ³n del llamante o el DID.

**4. Enrutamiento Basado en el ID del Llamante:**  

- Enrutar llamadas dinÃ¡micamente segÃºn el nÃºmero de telÃ©fono del llamante (por ejemplo, priorizar clientes VIP).

**5. IntegraciÃ³n con Bases de Datos:**  

- Utilizar bases de datos externas para validar la entrada del llamante, como nÃºmeros de cuenta o PINs.

**6. GrabaciÃ³n y Reportes:**  

- Grabar llamadas y generar reportes para monitorear el rendimiento del `IVR` y optimizar el flujo de llamadas.

## Beneficios de Usar `IVR` en `Issabel PBX` [â](#beneficios-de-usar-ivr-en-issabel-pbx)

**1. Mejora en la GestiÃ³n de Llamadas:**  

- Maneja altos volÃºmenes de llamadas de manera eficiente al enrutar a los llamantes sin intervenciÃ³n humana.

**2. Mejora en la Experiencia del Cliente:**  

- Proporciona asistencia automatizada las 24 horas y asegura que los llamantes lleguen al departamento correcto rÃ¡pidamente.

**3. Ahorro de Costos:**  

- Reduce la necesidad de personal adicional para manejar llamadas.

**4. Escalabilidad:**  

- Se adapta fÃ¡cilmente a las necesidades cambiantes del negocio actualizando los menÃºs y opciones del `IVR`.

**5. Profesionalismo:**  

- Presenta una imagen pulida y organizada a los llamantes.

**6. Flexibilidad:**  

- Admite escenarios de enrutamiento complejos e integraciones.

## Casos de Uso Comunes para `IVRs` [â](#casos-de-uso-comunes-para-ivrs)

**1. Servicio al Cliente:**  

- Enrutar llamadas al departamento de soporte adecuado segÃºn la naturaleza de la consulta.

**2. Ventas:**  

- Dirigir a los prospectos a equipos de ventas o agentes especÃ­ficos segÃºn su regiÃ³n o interÃ©s en el producto.

**3. Soporte Fuera de Horario:**  

- Proporcionar mensajes grabados o enrutar llamadas al buzÃ³n de voz cuando la oficina estÃ¡ cerrada.

**4. Autoservicio:**  

- Permitir a los clientes verificar saldos de cuentas, estados de pagos o horarios de citas.

**5. Encuestas:**  

- Utilizar `IVRs` para recopilar comentarios de los clientes a travÃ©s de encuestas automatizadas.

## DesafÃ­os y Mejores PrÃ¡cticas [â](#desafios-y-mejores-practicas)

**DesafÃ­os:**  

- MenÃºs complejos pueden frustrar a los llamantes.
- Mensajes mal grabados o instrucciones poco claras pueden causar confusiÃ³n.
- La dependencia excesiva en la automatizaciÃ³n puede alienar a los clientes que prefieren la interacciÃ³n humana.

**Mejores PrÃ¡cticas:**  
**1. Mantener los MenÃºs Simples:**

- Limitar las opciones a un nÃºmero manejable (por ejemplo, 3-5 opciones por nivel).

**2. Usar Mensajes Claros y Profesionales:**

- Asegurarse de que el audio sea de alta calidad y fÃ¡cil de entender.

**3. Proporcionar una Forma de Hablar con un Humano:**

- Siempre incluir una opciÃ³n para comunicarse con un operador en vivo.

**4. Probar Regularmente:**

- Verificar que el IVR funcione como se espera y actualizarlo segÃºn sea necesario.

**5. Analizar los Datos de las Llamadas:**

- Utilizar informes de llamadas para identificar cuellos de botella y optimizar el IVR.

Los `IVRs` en `Issabel PBX` son una herramienta poderosa para gestionar llamadas de manera eficiente y mejorar la experiencia del cliente. Con una configuraciÃ³n adecuada, pueden agilizar las operaciones, reducir costos y proporcionar una interfaz profesional para los llamantes. Al seguir las mejores prÃ¡cticas y aprovechar las funciones avanzadas, las empresas pueden maximizar el valor de sus sistemas `IVR`.

  

Como el todos los mÃ³dulos de configuraciÃ³n pbx, en el de `IVR`, cada campo configurable tiene un signo de interrogaciÃ³n al lado derecho de su nombre, y al pasar el mouse o hacer clic sobre este signo, se muestra informaciÃ³n importante acerca del campo, la cual puede servir como guÃ­a para su configuraciÃ³n.

  

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
