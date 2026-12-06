---
title: "ConfiguraciÃ³n de campaÃ±asâ\x80\x8B"
source: https://ccmanual.issabel.com/es/voice-campaigns/campaign-setup.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# ConfiguraciÃ³n de campaÃ±as [â](#configuracion-de-campanas)

  

Para la operaciÃ³n del Dialer es necesario tener `campaÃ±as` creadas, lo cual se puede realizar en la pestaÃ±a del mismo nombre, donde se configuran los parÃ¡metros como pueden ser el Nombre, Destino (IVR, Queues), Destino del AMD, Modo (Progresivo, Preview), Horario de operaciÃ³n de la campaÃ±a incluyendo dÃ­as de la semana, hora y fecha de inicio y fin, ParÃ¡metros de remarcaciÃ³n y Disposiciones tanto de entrada como de salida. En esta secciÃ³n se pueden crear o administrar `campaÃ±as` de dialer. Es posible crear tantas campaÃ±as como sea necesario para las operaciones.   
 Para acceder a las `campaÃ±as` dentro de Dialer, se debe navegar a: `Contact Center` â `Panel Manager` â `Dialer` â `CampaÃ±as`. Tambien es posible acceder mediante el url: `https://dominio_pbx/fop2/admin` â `Dialer` â `CampaÃ±as`. Al configurar una `campaÃ±a` se tiene un formulario con dividido en 4 secciones de acuerdo con el tipo de informaciÃ³n a configurar.

![Lista de campaÃ±as](/assets/campaigns_list_overview.SGHWCSiu.webp)

## SecciÃ³n de informaciÃ³n y modo [â](#seccion-de-informacion-y-modo)

Esta secciÃ³n permite ingresar informaciÃ³n bÃ¡sica de la `campaÃ±a`. Entre sus campos se tiene:   

- **Name:** Es el nombre descriptivo de la `campaÃ±a` y que sirve para la identificaciÃ³n de la misma.
- **Destination:** Es el destino donde se va a atender la llamada. Este es un componente clave de la configuraciÃ³n de la `campaÃ±a`. El Dialer originarÃ¡ una llamada y la enviarÃ¡ a la selecciÃ³n definida en este campo correspondiente al plan de marcado de `Issabel PBX`. El Dialer captarÃ¡ algunos destinos posibles automÃ¡ticamente desde `Issabel PBX` como: IVR, colas y destinos personalizados. Si se desea utilizar el Dialer como un marcador masivo utilizando el modo de marcador automÃ¡tico (sin agentes involucrados), se puede seleccionar un IVR como destino y crear un IVR en el sistema con solo algunos archivos de audio. Incluso se puede configurar el IVR para permitir que el usuario seleccione un nÃºmero para conectarse con un agente en vivo. Si se desea marcar llamadas y manejarlas a travÃ©s de agentes en vivo, hay que seleccionar una cola como destino. Si se opta por esta opciÃ³n, podrÃ¡ elegir los modos de **preview** o **progresivo**, y las llamadas solo se dispararÃ¡n cuando un agente estÃ© disponible en la cola especificada. TambiÃ©n se podrÃ¡n observar destinos personalizados que se pueden crear en `Issabel PBX` o que aparecerÃ¡n automÃ¡ticamente cuando se creen scripts telefÃ³nicos particulares con Scripter.   
   Para la configuraciÃ³n de `campaÃ±as` **entrantes**, en este campo se debe seleccionar una cola o ruta, la cual previamente haya sido configurada para recibir llamadas. El sistema direccionarÃ¡ las llamadas entrantes hacia este tipo de campaÃ±as las cuales se podrÃ¡n atender desde la [consola del agente](/es/agent-console/overview.html).
- **Destination AMD:** El Dialer puede detectar si una mÃ¡quina responde la llamada. En tales casos, es posible que se desee enviar la llamada a un destino diferente al que se le asignarÃ­a si la respondiera una persona. Por ejemplo, se puede reproducir una grabaciÃ³n especÃ­fica para las mÃ¡quinas y manejar las llamadas a una cola/agente si las responde una persona. De esta manera, se optimiza el tiempo del agente lidiando con las mÃ¡quinas contestadoras.
- **Mode:** Este es el modo en el que funcionara el Dialer o el tipo de `campaÃ±a`. Si el destino seleccionado es una cola, se puede seleccionar los modos **preview** o **progresivo**, donde la cantidad de llamadas simultÃ¡neas estarÃ¡ limitada por la cantidad de agentes disponibles en dicha cola. El modo **preview** permite que los agentes vean la informaciÃ³n de la prÃ³xima llamada en su pantalla de agente `Issabel Contact Center` y hagan clic en un botÃ³n para marcarla, mientras que el modo **progresivo** activarÃ¡ una llamada tan pronto como un agente estÃ© libre, sin requerir la intervenciÃ³n de ese agente para revisar la llamada. Si se desea automatizar aÃºn mÃ¡s el manejo de llamadas, es posible que se requiera configurar los telÃ©fonos de los agentes para que respondan automÃ¡ticamente, de modo que no tengan que atender la llamada que suena. Si el destino no es una cola, se puede elegir el modo **automÃ¡tico**, en el que el Dialer activarÃ¡ tantas llamadas simultÃ¡neamente como se haya configurado, sin verificar la disponibilidad del agente.   
   Para la configuraciÃ³n de `campaÃ±as` **entrantes** el valor de este campo no afecta a la `campaÃ±a` en sÃ­, solamente importa el destino seleccionado.
- **Initial Leg:** Esta configuraciÃ³n indica a quÃ© parte se debe marcar primero. Si se selecciona **remoto**, el nÃºmero externo se conectarÃ¡ primero y luego se conectarÃ¡ al destino configurado previamente, ya sea una cola, un IVR o una aplicaciÃ³n/script personalizado. Si selecciona **local**, la primera conexiÃ³n se realizarÃ¡ al tramo local, ya sea la cola, el IVR o la aplicaciÃ³n personalizada. El modo local tiene sentido si se utilizan colas/agentes y se desea asegurar que la parte a la que se llama se conecte con un agente tan pronto como se levante el telÃ©fono, sin interrupciones mientras se conecta la llamada. Para los anuncios automÃ¡ticos sin intervenciÃ³n humana, el modo local no tiene sentido, ya que se desea que la grabaciÃ³n se reproduzca cuando se responde la llamada, y no antes.
- **Dial Prefix:** Es el nÃºmero que se utilizarÃ¡ como prefijo antes de marcar los nÃºmeros almacenados en la base de datos del Dialer. Este prefijo va relacionado con los prefijos que se tengan configurados en las rutas salientes de `Issabel PBX`, dependiendo de este prefijo serÃ¡ la ruta de salida de Issabel PBX que use la `campaÃ±a`.

![Info & Mode](/assets/campaigns_info_and_mode.xB5IQAYV.webp)

## SecciÃ³n de fecha y hora [â](#seccion-de-fecha-y-hora)

Las `campaÃ±as` se pueden configurar para que se ejecuten en determinados horarios, fechas o dÃ­as. AquÃ­ se describirÃ¡ cada parÃ¡metro de configuraciÃ³n. En esta secciÃ³n se tienen los siguientes parÃ¡metros:   

- **Start Date:** Indica la fecha en la que comienza la campaÃ±a. No se realizarÃ¡n llamadas antes de esta fecha.
- **End Date:** Indica la fecha en la que finaliza la campaÃ±a. No se realizarÃ¡n llamadas despuÃ©s de esta fecha.
- **Start Hour:** Este parÃ¡metro indica la hora del dÃ­a en la que comienza la `campaÃ±a` cada dÃ­a. De esta forma, se puede ejecutar una `campaÃ±a` que comience a una hora determinada todos los dÃ­as.
- **End Hour:** Indica la hora del dÃ­a en la que finaliza la `campaÃ±a` cada dÃ­a.
- **Week Days:** DÃ­as de la semana en los que estarÃ¡ activa la `campaÃ±a`. Puede seleccionar dÃ­as especÃ­ficos, como de lunes a viernes.

![Date & Time](/assets/campaigns_date_and_time.92QtXqqm.webp)

## SecciÃ³n de concurrencia y reintentos [â](#seccion-de-concurrencia-y-reintentos)

En esta secciÃ³n, se puede configurar algunos modificadores en la `campaÃ±a` sobre cÃ³mo se deben manejar las llamadas. Se tienen los siguientes campos:   

- **Group by Name:** Para varios telÃ©fonos que comparten el mismo nombre, trÃ¡telos como un solo contacto. Por lo tanto, si una llamada a un nÃºmero en particular tiene Ã©xito, no marque el resto de los nÃºmeros, ya que el "contacto" se considerarÃ¡ realizado. Ãtil si se tienen varios telÃ©fonos para comunicarse con una persona y no se desea llamarla repetidamente si responde en uno de los nÃºmeros/telÃ©fonos.
- **Dial Attempts:** Este parÃ¡metro nos indica cuÃ¡ntos intentos de marcado se deben realizar si falla un marcado a cada nÃºmero.
- **Concurrent Calls:** NÃºmero mÃ¡ximo de llamadas concurrentes que se pueden tener, solo se respeta cuando se configura el modo de marcado automÃ¡tico.
- **Retry Minutes:** Este parÃ¡metro nos indica cuÃ¡ntos minutos se debe esperar entre reintentos a un mismo nÃºmero.

![Concurrency & Retries](/assets/campaigns_concurrency_and_retry.s-FuuPmH.webp)

## SecciÃ³n de entradas [â](#seccion-de-entradas)

El Dialer acepta interacciÃ³n tanto de la parte a la que se llama como del agente. Es posible configurar el comportamiento de la interacciÃ³n en esta secciÃ³n, con lo siguientes campos:   

- **Valid DTMF:** Siempre que la parte a la que se llama presione un dÃ­gito, si este digito figura en la lista de DTMF vÃ¡lidos como se especifica en este campo, se registrarÃ¡ en los informes del Dialer. Esto se puede utilizar para mÃ©tricas/estadÃ­sticas simples sobre llamadas
- **Script:** Si se tiene instalado Scripter, se puede elegir un script para adjuntar a la `campaÃ±a`, de modo que cada vez que se realice una llamada y suene, la consola del agente de `Issabel Contact Center` mostrarÃ¡ el script. Esto, en combinaciÃ³n con las variables de Dialer y `Asterisk`, es una herramienta muy poderosa.
- **Dispositions inbound:** Si se tiene una `campaÃ±a` que tiene el mismo nombre que una cola del sistema y el agente recibe una llamada de esa cola, cuando esa llamada finaliza, el sistema leerÃ¡ las posibles disposiciones de llamadas de este campo y se las presentarÃ¡ al agente para que pueda etiquetar la llamada y seÃ±alar el resultado final.
- **Dispositions outbound:** Siempre que el Dialer origine una llamada y esta finalice, se le presentarÃ¡ al agente un cuadro de selecciÃ³n que enumera todas las disposiciones disponibles en este campo.

![Input](/assets/campaigns_input.NdGBusua.webp)

DespuÃ©s de configurar todos los parÃ¡metros de las secciones correspondientes en una `campaÃ±a` se debe guardar los cambios y esta estarÃ¡ disponible para ser activada en el dashboard o para realizar configuraciones posteriores de asignaciÃ³n de grupos y nÃºmeros en las pestaÃ±as correspondientes segÃºn corresponda.

  

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
