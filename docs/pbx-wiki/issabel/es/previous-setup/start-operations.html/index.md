---
title: "Iniciando la operaciÃ³n de Call Centerâ\x80\x8B"
source: https://ccmanual.issabel.com/es/previous-setup/start-operations.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Iniciando la operaciÃ³n de Call Center [â](#iniciando-la-operacion-de-call-center)

  

Iniciar la operaciÃ³n en `Issabel Contact Center` implica configurar y sincronizar varios mÃ³dulos que trabajan juntos para garantizar el funcionamiento Ã³ptimo del sistema. A continuaciÃ³n, se detalla los pasos recomendados a seguir:

## ConfiguraciÃ³n Inicial del Entorno [â](#configuracion-inicial-del-entorno)

Para iniciar la operaciÃ³n, es esencial preparar el sistema y realizar configuraciones fundamentales en el servidor `Issabel PBX`:   

- **ConfiguraciÃ³n de la infraestructura de PBX:**
  - **Extensiones:** Cada agente debe tener una extensiÃ³n configurada en el mÃ³dulo correspondiente de la `PBX`. Estas extensiones permiten que el sistema enrute las llamadas hacia los agentes.   
    - Es importante asegurarse de definir:
      - El protocolo de la extensiÃ³n (SIP, PJSIP, IAX).
      - Las credenciales (usuario y contraseÃ±a).
      - Opciones de NAT, codecs permitidos (como ulaw, alaw, gsm), y otros ajustes tÃ©cnicos.
  - **Colas de llamadas:** Las colas deben crearse y configurarse para distribuir llamadas a los agentes. Es importante configurar:   
    - **Estrategia de distribuciÃ³n:** Round-robin, least recent, ring all, etc.
    - **Tiempo de espera mÃ¡ximo:** Definir cuÃ¡nto tiempo puede esperar un cliente en cola antes de ser transferido a otra opciÃ³n, como un buzÃ³n de voz.
    - **Anuncios en espera:** Usar grabaciones para mantener informado al cliente mientras espera.

## ConfiguraciÃ³n de Agentes [â](#configuracion-de-agentes)

Los agentes son usuarios que se encargan de gestionar las llamadas entrantes o salientes. Es crucial configurar correctamente a cada agente:   

- **CreaciÃ³n de perfiles de agente:** En el mÃ³dulo de `Contact Center`:
  - Asigna a cada agente:   
    - Usuario y contraseÃ±a para iniciar sesiÃ³n en el sistema.
    - ExtensiÃ³n que estarÃ¡ asociada al agente.
    - Permisos y roles: Define quÃ© campaÃ±as o funciones pueden gestionar.
  - Clasifica a los agentes en dinÃ¡micos o estÃ¡ticos segÃºn las necesidades operativas:   
    - **Agentes estÃ¡ticos:** Siempre estÃ¡n asignados a una cola especÃ­fica.
    - **Agentes dinÃ¡micos:** Pueden iniciar sesiÃ³n en cualquier cola cuando se necesite.
- **CapacitaciÃ³n y acceso:** Es importante asegurarse de que los agentes sepan cÃ³mo:   
  - Iniciar sesiÃ³n en el sistema.
  - Usar el panel de agente para gestionar llamadas y visualizar scripts.
  - Manejar herramientas complementarias como el Web Phone Pro para recibir llamadas desde el navegador.

## ConfiguraciÃ³n de CampaÃ±as [â](#configuracion-de-campanas)

Las campaÃ±as son el nÃºcleo operativo de cualquier `Call Center`. Estas pueden ser entrantes o salientes, y cada tipo requiere configuraciones especÃ­ficas:   

- **CampaÃ±as entrantes**
  - Estas campaÃ±as reciben llamadas de clientes que buscan soporte, informaciÃ³n o servicios.
  - ConfiguraciÃ³n:
    - Asignar una ruta entrante desde el mÃ³dulo PBX para redirigir las llamadas a las colas especÃ­ficas.
    - Asegurarse de que las colas asignadas tengan agentes disponibles.
- **CampaÃ±as salientes**
  - Estas campaÃ±as son iniciadas por el sistema o los agentes (como ventas o encuestas).
  - ConfiguraciÃ³n:
    - Importar una lista de nÃºmeros de contacto.
    - Configurar el dialer (manual, progresivo, predictivo o vista previa) para gestionar la velocidad y el tipo de marcaciÃ³n.
    - Establecer horarios permitidos para las llamadas.

## SupervisiÃ³n y OptimizaciÃ³n [â](#supervision-y-optimizacion)

La operaciÃ³n de un `Call Center` no estÃ¡ completa sin un monitoreo adecuado. `Issabel Contact Center` ofrece herramientas como el Dashboard, el Dashboard del Dialer, y otras herramientas analÃ­ticas en su `Panel Manager`.   

- **SupervisiÃ³n en tiempo real:** Es importante monitorear mÃ©tricas clave como:
  - Llamadas activas.
  - Tiempo promedio de espera.
  - Nivel de servicio y tasas de abandono.
  - Estado de campaÃ±as entrantes y salientes.
  - Es importante asegurarse de usar reportes histÃ³ricos para evaluar el rendimiento general.
- **Ajustes en tiempo real:**
  - Cambiar asignaciones de agentes entre colas segÃºn el volumen de llamadas.
  - Realizar ajustes en las campaÃ±as o scripts con base en los resultados observados.

## Pruebas y Lanzamiento [â](#pruebas-y-lanzamiento)

Antes de iniciar operaciones, realiza pruebas completas para asegurarte de que todo estÃ© funcionando como se espera:   

- Verificar que las llamadas entrantes y salientes se gestionen correctamente.
- Asegurarse de que los scripts se desplieguen de manera adecuada para los agentes.
- Confirmar que las mÃ©tricas y reportes del sistema sean precisos.

## Consideraciones adicionales [â](#consideraciones-adicionales)

Para iniciar la operaciÃ³n de un Call Center utilizando `Issabel Contact Center`, es importante seguir una serie de configuraciones y pasos detallados en el documento. A continuaciÃ³n se resumen los pasos mÃ¡s relevantes:   

- **ConfiguraciÃ³n del Dialer:** `Issabel Contact Center` incluye un componente de marcado para campaÃ±as salientes de forma automÃ¡tica, con modos de marcado disponibles como vista previa y progresivo. Para campaÃ±as entrantes, se pueden usar colas de atenciÃ³n directamente.
- **ConfiguraciÃ³n de Usuarios:** La configuraciÃ³n de usuarios se realiza en funciÃ³n de la informaciÃ³n almacenada en una base de datos administrada por el mÃ³dulo del usuarios del `Panel Manager`. Los usuarios nuevos pueden ser actualizados y gestionados desde este panel.
- **AsignaciÃ³n de Permisos y Grupos:** Los permisos y grupos se asignan para definir las acciones y botones que los usuarios pueden ver y utilizar en el panel de `Issabel Contact Center`. TambiÃ©n se pueden utilizar templates predefinidos para facilitar la configuraciÃ³n.
- **ConfiguraciÃ³n de CampaÃ±as:** Para la operaciÃ³n del Dialer, es necesario crear y configurar campaÃ±as, definiendo parÃ¡metros como nombre, destino, modo de operaciÃ³n, horario, y disposiciones. Las campaÃ±as pueden ser tanto de voz como digitales, incluyendo canales como WhatsApp.
- **Scripts y Formularios:** Configurar scripts en `Issabel Contact Center` puede ser Ãºtil para personalizar la atenciÃ³n de las llamadas y agregar caracterÃ­sticas especÃ­ficas para la gestiÃ³n de llamadas. Los scripts pueden cambiar de acuerdo a la respuesta del cliente.
- **ImportaciÃ³n y GestiÃ³n de NÃºmeros:** Los nÃºmeros de telÃ©fono se pueden importar mediante archivos CSV y asignar a campaÃ±as especÃ­ficas. TambiÃ©n se pueden gestionar y reciclar nÃºmeros desde el panel del dialer.
- **EstadÃ­sticas y Dashboard:** En el Dashboard se pueden iniciar o detener campaÃ±as, ver el estatus, llamadas activas, progreso y estadÃ­sticas15. Las estadÃ­sticas detallan el estatus de la marcaciÃ³n y la disposiciÃ³n de las llamadas.

Con todos estos elementos configurados, puedes iniciar la operaciÃ³n del Call Center con eficiencia, garantizando una atenciÃ³n consistente y profesional para los clientes.

  

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
