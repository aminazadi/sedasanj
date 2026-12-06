---
title: "Usuarios, Grupos y Permisos de Gruposâ\x80\x8B"
source: https://ccmanual.issabel.com/es/pbx-setup/user-groups-and-permissions.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Usuarios, Grupos y Permisos de Grupos [â](#usuarios-grupos-y-permisos-de-grupos)

  

Los `Usuarios`, `Grupos` y `Permisos de Grupo` en `Issabel PBX` son esenciales para administrar el acceso, mantener la seguridad y organizar los flujos de trabajo de manera eficiente dentro del sistema.

## Usuarios [â](#usuarios)

Representan cuentas individuales que pueden iniciar sesiÃ³n en el sistema Issabel PBX. La gestiÃ³n de usuarios es crucial para:   

- **Control de Acceso:** Es posible asignar permisos especÃ­ficos a cada usuario, asegurÃ¡ndose de que solo pueda interactuar con las partes del PBX que necesita para su funciÃ³n. Esto evita el acceso no autorizado a funciones confidenciales, como facturaciÃ³n, configuraciÃ³n de troncales o configuraciones administrativas.
- **PersonalizaciÃ³n:** Cada usuario puede configurar su cuenta (por ejemplo, preferencias de idioma, opciones de interfaz) para una experiencia mÃ¡s personalizada.
- **AuditorÃ­a y Responsabilidad:** Las cuentas de usuarios permiten realizarseguimiento de la actividad de estos dentro del sistema para identificar quiÃ©n realizÃ³ cambios especÃ­ficos o accediÃ³ a datos confidenciales.

## Grupos [â](#grupos)

  

Permiten organizar usuarios con responsabilidades similares en unidades manejables, simplificando la asignaciÃ³n de permisos y el control de acceso.   

- **GestiÃ³n simplificada:** En lugar de asignar permisos a cada usuario individualmente, es posible asignar permisos a un grupo y hacer que todos los miembros los hereden. Por ejemplo, todos los agentes de un centro de llamadas se pueden agregar a un grupo con permisos para ver colas e informes, pero no cambiar la configuraciÃ³n del sistema.
- **Control de acceso basado en roles (RBAC):** Es posible agrupar a los usuarios por sus roles o departamentos, como `Agentes`, `Supervisores`, `Administradores`, etc. Este enfoque mejora la seguridad al garantizar que los usuarios solo puedan realizar acciones relevantes para su grupo.
- **Eficiencia:** Agregar un nuevo usuario a un grupo le asigna automÃ¡ticamente todos los permisos y configuraciones de acceso de ese grupo, lo que reduce la sobrecarga administrativa.

  

## Permisos de grupo [â](#permisos-de-grupo)

  

Determinan quÃ© acciones pueden realizar los miembros de un grupo y a quÃ© Ã¡reas del sistema pueden acceder.   

- **Control de acceso granular:** Es posible definir el acceso a nivel de mÃ³dulo o funciÃ³n. Por ejemplo: Los `Supervisores` pueden tener acceso a informes de llamadas y herramientas de seguimiento. Los `Administradores` pueden tener acceso completo a la configuraciÃ³n del sistema.
- **AplicaciÃ³n de la seguridad:** Este tipo de permisos limitan el acceso a Ã¡reas sensibles (por ejemplo, troncales, facturaciÃ³n, grabaciones de llamadas) a grupos especÃ­ficos, reduciendo el riesgo de una mala configuraciÃ³n accidental o violaciones de datos.
- **Adaptabilidad:** Es posible modificar fÃ¡cilmente los permisos para un grupo completo si los roles o responsabilidades cambian dentro de la organizaciÃ³n.

  

## Aplicaciones PrÃ¡cticas en `Issabel Contact Center` [â](#aplicaciones-practicas-en-issabel-contact-center)

  

La gestiÃ³n de `usuarios`, `grupos` y `permisos de grupos` permite administrar casos de uso comunes como el siguiente ejemplo:

- Los agentes se agrupan para acceder Ãºnicamente a sus colas y llamadas.
- Los supervisores monitorean el desempeÃ±o y generan informes.
- Los administradores configuran todo el sistema PBX y del `Contact Center`.

  

## CreaciÃ³n de `Usuarios`, `Grupos` y `Permisos de Grupo` [â](#creacion-de-usuarios-grupos-y-permisos-de-grupo)

  

En el siguiente video se muestra la creaciÃ³n y configuraciÃ³n de `usuarios`, `grupos` y `permisos de grupo`:

  
  

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
