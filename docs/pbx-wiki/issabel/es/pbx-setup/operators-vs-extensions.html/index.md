---
title: "Agentes vs Extensionesâ\x80\x8B"
source: https://ccmanual.issabel.com/es/pbx-setup/operators-vs-extensions.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Agentes vs Extensiones [â](#agentes-vs-extensiones)

  

En `Issabel PBX`, los Agentes y las Extensiones estÃ¡n relacionados pero tienen propÃ³sitos diferentes dentro del sistema. Se utilizan principalmente en configuraciones de un `Contact Center`, pero se pueden aprovechar en configuraciones de PBX mÃ¡s amplias. AquÃ­ hay un desglose de sus diferencias y roles:

## Extensiones [â](#extensiones)

  

Las `extensiones` representan endpoints de telefonÃ­a. Son identificadores Ãºnicos asignados a dispositivos para administrar llamadas en un sistema PBX. Son fundamentales para la comunicaciÃ³n interna y externa en el entorno PBX y sirven como puntos finales centrales para realizar y recibir llamadas.

### CaracterÃ­sticas clave: [â](#caracteristicas-clave)

- **ComunicaciÃ³n Interna:**  
  - Las extensiones permiten a los usuarios llamarse entre sÃ­ dentro del sistema PBX utilizando nÃºmeros cortos (por ejemplo, 101, 102).
  - Proporcionan una forma sencilla de conectar a los usuarios de la misma organizaciÃ³n sin necesidad de nÃºmeros de telÃ©fono externos.
- **AsociaciÃ³n de dispositivo o usuario/agente:**  
  - Las extensiones se pueden asociar con un dispositivo fÃ­sico (como un telÃ©fono de escritorio), un telÃ©fono basado en software (softphone) o una cuenta de usuario.
  - Cada extensiÃ³n estÃ¡ configurada con configuraciones Ãºnicas, como correo de voz, desvÃ­o de llamadas y permisos.
- **IntegraciÃ³n de correo de voz:** Las extensiones a menudo vienen con capacidades de correo de voz, lo que permite a las personas que llaman dejar mensajes cuando el usuario no estÃ¡ disponible.
- **MarcaciÃ³n interna directa (Direct Inward Dialing DID):** Las extensiones se pueden vincular a nÃºmeros de telÃ©fono externos a travÃ©s de DID, lo que permite enrutar las llamadas directamente a una extensiÃ³n especÃ­fica desde fuera de la organizaciÃ³n.
- **Funciones personalizables:**  
  - DesvÃ­o de llamadas.
  - Llamada en espera.
  - Modo no molestar.
  - Estrategias de timbre para gestionar llamadas entrantes.
- **Registro y autenticaciÃ³n:** Las extensiones estÃ¡n protegidas con credenciales para garantizar que solo los dispositivos o usuarios autorizados puedan registrarse y utilizarlas.

Las extensiones en `Issabel PBX` son la columna vertebral de la comunicaciÃ³n, permitiendo llamadas internas, administrando conexiones externas y brindando una soluciÃ³n de telefonÃ­a flexible y escalable. Sirven como puntos finales para usuarios y dispositivos, lo que los convierte en una parte esencial de cualquier configuraciÃ³n de `Issabel PBX`.

## Agentes [â](#agentes)

Son usuarios con cuentas individuales dentro de un grupo con permisos determinados que pueden iniciar sesiÃ³n en el sistema `PBX`. Representan al personal del un `Contact Center` o cuentas diseÃ±adas especÃ­ficamente para su uso en escenarios de manejo de llamadas basadas en colas o estructuras similares.

### CaracterÃ­sticas clave [â](#caracteristicas-clave-1)

  

- **PropÃ³sito:** Gestionar y distribuir llamadas de forma estructurada, principalmente en un `Contact Center`.
- **Comportamiento:** Pueden estar o no vinculados con una extensiÃ³n especÃ­fica.
- **Iniciar/Cerrar sesiÃ³n:** Los agentes inician y cierran sesiÃ³n en el sistema de cola manualmente (mediante cÃ³digos de funciÃ³n o dinÃ¡micamente a travÃ©s de la interfaz PBX).
- **InteracciÃ³n con extensiones:**  
  - Un agente puede usar una extensiÃ³n para iniciar sesiÃ³n y gestionar llamadas, pero es independiente de la extensiÃ³n misma (TambiÃ©n puede estar asignado a esta).
  - Dependiendo de su configuraciÃ³n. Varios agentes pueden compartir la misma extensiÃ³n si iniciando y cerrando sesiÃ³n cuando la utilicen.
- **Uso:** Los usuarios/agentes marcan extensiones para comunicaciÃ³n interna, se conectan a nÃºmeros externos o reciben llamadas entrantes.

## Principales diferencias entre Agentes y Extensiones [â](#principales-diferencias-entre-agentes-y-extensiones)

| Criterio | Extensiones | Agentes |
| --- | --- | --- |
| PropÃ³sito | TelefonÃ­a general y comunicaciÃ³n directa. | Operaciones de `Contact Center` y manejo de llamadas generalmente basado en colas. |
| AsociaciÃ³n | Fijado a un dispositivo o endpoint. | DinÃ¡mico y puede iniciar sesiÃ³n en cualquier extensiÃ³n. |
| Flujo de comunicaciÃ³n | Direccionamiento de llamadas entrantes/salientes hacia/desde la extensiÃ³n. | Llamadas enrutadas a travÃ©s de colas segÃºn la disponibilidad del agente. |
| AutenticaciÃ³n | Una vez registrada estÃ¡ activa en el dispositivo correspondiente. | Requiere inicio/cierre de sesiÃ³n manual para participar en colas. |
| GestiÃ³n de roles | Gestionado como parte del sistema de extensiones de la `PBX`. | Gestionado a travÃ©s del `Contact center` y mÃ³dulos de cola. |

## Casos de uso [â](#casos-de-uso)

- **Llamada interna:** Un agente asignado a una extensiÃ³n especÃ­fica (ej: 101) llama a otro asignado a otra extensiÃ³n (ej: 102). La llamada se realiza dentro del sistema `PBX`. Los agentes registran las extensiones en sus dispositivos y pueden realizar las llamadas sin necesidad de nÃºmero externos.
- **Llamada Externa y desvÃ­o de llamadas:** Un cliente llama al nÃºmero principal de una empresa que tiene un sistema `PBX`. La llamada se dirige a la extensiÃ³n 1003 (recepcionista) a travÃ©s de un DID.  
  La recepcionista desvÃ­a la llamada a la extensiÃ³n a una cola donde los agentes pueden responder segÃºn su disponibilidad.

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
