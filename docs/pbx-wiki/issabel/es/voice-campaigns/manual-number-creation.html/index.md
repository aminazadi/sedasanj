---
title: "CreaciÃ³n manual de un nÃºmeroâ\x80\x8B"
source: https://ccmanual.issabel.com/es/voice-campaigns/manual-number-creation.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# CreaciÃ³n manual de un nÃºmero [â](#creacion-manual-de-un-numero)

  

Una vez que haya creado sus grupos y al menos una campaÃ±a, es posible agregar nÃºmeros a los grupos a una de las campaÃ±as. Una vez que se agreguen a la campaÃ±a, esa campaÃ±a tendrÃ¡ datos reales para procesar y comenzar a funcionar.   
 Se mostrarÃ¡ una section al lado derecho en la pestaÃ±a de grupos del Dialer, con campos para agregar un nÃºmero. En esta secciÃ³n es posible agregar todos los nÃºmero de un determinado grupo a una campaÃ±a.   
 TambiÃ©n es posible especificar quÃ© **Caller Id** usar, si el registro en particular tiene el campo Caller Id vacÃ­o, entonces se completarÃ¡ con el que se ingrese durante este proceso. Por otro lado, si el registro individual ya tiene un Caller Id configurado, permanecerÃ¡ igual sin importar lo que ingrese en este campo. AdemÃ¡s, se puede especificar una **prioridad**; los nÃºmeros con mayor prioridad se intentarÃ¡n primero.   
 Una vez que se haya seleccionado el grupo de llamadas, la campaÃ±a y completado los campos restantes, se debe hacer clic en el botÃ³n **Proceder** para agregar todos esos nÃºmeros a la campaÃ±a. Si estÃ¡ en ejecuciÃ³n y activo, el Dialer comenzarÃ¡ a marcar todos esos nÃºmeros en ese momento.

![Asignar nÃºmero de grupo a campaÃ±a](/assets/add_numbers_group.lzp_ZR5x.webp)

## NÃºmeros [â](#numeros)

En esta pestaÃ±a del Dialer, es posible observar el resultado de las llamadas realizadas a los nÃºmeros que integraban los Grupos de llamadas, aquÃ­ se puede observar fecha y hora de la Ãºltima actualizaciÃ³n del registro, la campaÃ±a, el destino y estatus de la llamada. De igual forma desde esta opciÃ³n es posible reciclar reciclar los nÃºmeros que nosotros segÃºn sea necesario.   
 En esta secciÃ³n tambiÃ©n se muestran los nÃºmeros reales asignados a las campaÃ±as y su progreso. Es una lista sin procesar de todos los nÃºmeros, variables y actividad del marcador y disposiciÃ³n para esa llamada. Desde aquÃ­ tambiÃ©n es posible reciclar una selecciÃ³n de nÃºmeros (generalmente se hace cuando se desea intentar llamadas fallidas mÃ¡s de la cantidad de reintentos configurada).   
 Los campos adicionales que se muestran al agregar o modificar un registro son:

- **Last Update:** Muestra la fecha y hora en que el Dialer intentÃ³ llamar por Ãºltima vez en particular
- **Name:** El nombre de la persona o contacto. Esta variable estarÃ¡ disponible en el modo de vista previa, asÃ­ como en el script o formulario del agente, si lo hubiera.
- **Disposition:** La disposiciÃ³n real de la llamada.
- **Dial Status:** El estado de marcado segÃºn lo informado por el comando Originate de `Asterisk`.
- **Dial Attempts:** La cantidad de intentos de marcar este registro.
- **Agent:** Agente que tomÃ³ la llamada (en caso de que la campaÃ±a tenga una cola configurada como su destino).

![Lista de nÃºmeros](/assets/numbers_list.9x8s2WBb.webp)

![Administrar nÃºmero](/assets/manage_number_dialer.OOQ5F21n.webp)

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
