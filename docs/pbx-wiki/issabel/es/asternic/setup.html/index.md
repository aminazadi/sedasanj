---
title: "ConfiguraciÃ³nâ\x80\x8B"
source: https://ccmanual.issabel.com/es/asternic/setup.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# ConfiguraciÃ³n [â](#configuracion)

  

El menÃº ConfiguraciÃ³n de `Asternic Call Center Stats` es el panel de control administrativo. Es donde se define la estructura y el acceso a todos los informes y paneles de datos. Permite a los administradores del sistema realizar acciones como:

- Conectarse al sistema PBX (mediante AMI)
- Administrar quÃ© datos ven los usuarios
- Agrupar y etiquetar colas/agentes para generar informes claros
- Personalizar la interfaz de usuario y el comportamiento de los informes
- Automatizar y programar informes
- Aplicar traducciones y preferencias especÃ­ficas del usuario

El menÃº de configuraciÃ³n cuenta con las secciones detalladas a continuaciÃ³n:

| SecciÃ³n | PropÃ³sito y funciones clave | Consideraciones |
| --- | --- | --- |
| Servidores AMI | - Agrega servidores PBX mediante la interfaz de Asterisk Manager - Obtiene datos histÃ³ricos y en tiempo real de las llamadas en cola | Es la fuente principal de datos. Sin ella, Asternic no puede recopilar ni mostrar la actividad de llamadas |
| Control de acceso | Asigna permisos de visibilidad a los los niveles de usuarios para colas, agentes y pestaÃ±as de informes. | Ayuda a aislar el acceso por departamento, equipo o nivel de gestiÃ³n (por ejemplo, supervisores vs. administradores). |
| Grupos de agentes | Crea etiquetas lÃ³gicas para los agentes (por ejemplo, Equipo de soporte, Turno de maÃ±ana). | Se utiliza para filtrar y agrupar en informes. Permite una mejor legibilidad y organizaciÃ³n de los datos. |
| Agentes | Administra la lista de agentes y permite habilitarlos o deshabilitarlos. |
| Licencia | Muestra informaciÃ³n de la licencia: tipo, nÃºmero de agentes permitidos, vencimiento. | Garantiza el cumplimiento de las licencias de uso. Fundamental al expandir las operaciones. Permite actualizar a una licencia mayor |
| Plugins | Muestra una lista de complementos disponibles Agrega caracterÃ­sticas opcionales: widgets de panel, integraciones de CRM, informes extendidos para agregar funcionalidades adicionales de reporterÃ­a. | Extends system functionality without modifying core. |
| Preferencias | Configuraciones globales del sistema, como zona horaria, objetivos de SLA, formato (por ejemplo, fechas, decimales), respaldo de idioma. Se puede configurar a nivel global (campo **parameter** vacÃ­o) o por usuario (campo **parameter** por con el nombre de usuario). En la parte inferior hay una lista descriptiva de los parÃ¡metros configurables. | Importante para alinear el sistema a sus reglas y expectativas de negocio. |
| Grupos de colas | Agrupa varias colas para facilitar el filtrado de informes y las mÃ©tricas de alto nivel. | Ayuda cuando los departamentos tienen mÃºltiples colas tÃ©cnicas (por ejemplo, para diferentes idiomas). |
| DiseÃ±ador de reportes | Le permite modificar las columnas de los reportes existentes con filtros, columnas y estilos preestablecidos. Desde la interfaz no es posible crear nuevos reportes. Para hacerlo se debe modificar directamente la base de datos desde la lÃ­nea de comandos. | Ahorra tiempo al personalizar reportes para mostrar solamente la informaciÃ³n necesaria. |
| Horarios/Alertas | Automatiza la entrega de informes por correo electrÃ³nico/SMTP y alertas en tiempo real segÃºn el SLA o el rendimiento. Para enviar su correcta configuraciÃ³n se debe ejecutar el comando`* * * * * /usr/bin/php /var/www/html/stats/sched_check.php` desde la lÃ­nea de comandos del servidor de la `PBX`, y conectar con un servicio de un servicio **SMTP** funcional. | Garantiza que la administraciÃ³n siempre obtenga los datos que necesita sin exportaciones manuales. |
| Traducciones | Permite personalizar las etiquetas de los informes y el texto de la interfaz de usuario para diferentes idiomas o terminologÃ­a interna (por ejemplo, âAgenteâ â âRepresentanteâ). | Clave para entornos multilingÃ¼es o nombres especÃ­ficos de marca. |
| Usuarios | Permite agregar y administrar cuentas de usuario para la interfaz web de `Asternic` con acceso basado en roles. | Permite controlar quiÃ©n puede generar o ver datos especÃ­ficos. Es fundamental para la gobernanza de datos. |

![Setup AMI Servers](/assets/setup_ami_servers_edit.BiLp3Xxu.webp)

![Setup Control de acceso](/assets/setup_access_control.jmjbta11.webp)

![Setup grupos de agentes](/assets/setup_groups.h0_1V4jU.webp)

![Setup Agentes](/assets/setup_agents.qRtb-48q.webp)

![Setup Plugins](/assets/setup_plugins.pKqvsNL_.webp)

![Setup Preferencias](/assets/setup_preferences.O3QqbXr_.webp)

![Setup grupos de colas](/assets/setup_queue_groups.pn8V3FKb.webp)

![Setup DiseÃ±ador de reportes](/assets/setup_report_designer.lGn6hWDM.webp)

![Setup horarios y alertas](/assets/setup_schedule_detail_email_setup.-pixIOmT.webp)

![Setup traducciones](/assets/setup_translations.UksCsupc.webp)

![Setup users](/assets/setup_users.F71f2BXz.webp)

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
