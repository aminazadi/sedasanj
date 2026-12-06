---
title: "CreaciÃ³n y asignaciÃ³n de templatesâ\x80\x8B"
source: https://ccmanual.issabel.com/es/groups-setup/template-implementation.html
system: issabel
component: es
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# CreaciÃ³n y asignaciÃ³n de templates [â](#creacion-y-asignacion-de-templates)

  

Un `template` en `Issabel Contact Center` es un conjunto de permisos, grupos y plugins que se pueden asignar a los usuarios en un solo paso, facilitando asÃ­ la administraciÃ³n de usuarios de manera rÃ¡pida y eficiente. Los `templates` permiten definir configuraciones predefinidas que se pueden aplicar a mÃºltiples usuarios sin tener que configurar cada parÃ¡metro individualmente.

## DefiniciÃ³n y PropÃ³sito de los `templates` [â](#definicion-y-proposito-de-los-templates)

- **1. EstandarizaciÃ³n de Configuraciones:**  
  - Los `templates` permiten definir configuraciones estandarizadas que incluyen permisos, grupos y plugins.
  - Estos `templates` pueden asignarse rÃ¡pidamente a los usuarios, eliminando la necesidad de configurar cada parÃ¡metro manualmente.
- **2. AsignaciÃ³n AutomÃ¡tica y Manual:**  
  - Es posible marcar un `template` como predeterminado (Default). Esto asegura que cualquier usuario nuevo creado automÃ¡ticamente herede el `template`, evitando configuraciones adicionales.
  - TambiÃ©n se pueden asignar manualmente a usuarios especÃ­ficos desde el menÃº de usuarios.

## CreaciÃ³n de `templates` [â](#creacion-de-templates)

Para crear un template, sigue estos pasos:   

- **1. Acceso al `Panel Manager`:** En la interfaz de administraciÃ³n de la `PBX` navegar a: `Contact Center` â `Panel Manager` â `Templates`. TambiÃ©n es posible ingresar mediante el url: `https://dominio_pbx/fop2/admin/`, y acceder al menÃº de `templates`.
- **2. DefiniciÃ³n del `template`:** Definir los `grupos` de botones que se desean crear. Esto incluye seleccionar los botones y funcionalidades que estarÃ¡n disponibles para los usuarios asignados al `grupo` actual. Incluye el conjunto de permisos y grupos a los que el usuario tendrÃ¡ acceso y los plugins que podrÃ¡n utilizar. Estos elementos aseguran que los usuarios tengan las herramientas y accesos necesarios para desempeÃ±ar sus funciones.
- **3. Guardado del `template`:** Guardar el `template` con un nombre descriptivo que facilite su identificaciÃ³n y uso posterior.

![CreaciÃ³n de templates](/assets/panel_manager_templates_es.HlSyv79A.webp)

## AsignaciÃ³n de `templates` [â](#asignacion-de-templates)

Una vez creado el template, se puede asignar a los usuarios de manera sencilla.   

- **1. Acceso al `Panel Manager`:** En la interfaz de administraciÃ³n de la `PBX` navegar a: `Contact Center` â `Panel Manager` â Usuarios. TambiÃ©n es posible ingresar mediante el url: `https://dominio_pbx/fop2/admin/`, y acceder al menÃº de usuarios.
- **2. SelecciÃ³n del Usuario:** Seleccionar el usuario al que deseas asignar el template.
- **3. AsignaciÃ³n del `template`:** En la parte de configuraciÃ³n del usuario, buscar la secciÃ³n de `templates` y seleccionar el template deseado. Esto aplicarÃ¡ automÃ¡ticamente todos los permisos, grupos y plugins definidos en el template al usuario seleccionado.
- **4. `Template` por Defecto:** TambiÃ©n es posible marcar un `template` como default para que se asigne automÃ¡ticamente a los usuarios que se vayan creando. Esto asegura que todos los nuevos usuarios tengan una configuraciÃ³n estÃ¡ndar sin necesidad de configurarlos manualmente.

## Beneficios de usar `templates` [â](#beneficios-de-usar-templates)

- **Eficiencia en la AdministraciÃ³n:** Facilita la configuraciÃ³n inicial y los ajustes posteriores para grandes cantidades de usuarios.
- **ReducciÃ³n de Errores:** Minimiza la posibilidad de errores humanos al definir manualmente parÃ¡metros en mÃºltiples usuarios.
- **Consistencia:** Asegura que todos los usuarios con roles similares tengan configuraciones uniformes, reduciendo problemas operativos.

Esta funcionalidad es esencial para un `Contact Center` con muchos usuarios, donde la administraciÃ³n eficiente del tiempo y la consistencia en las configuraciones son prioritarias

  

Si hay alguna informaciÃ³n errÃ³nea o incompleta, o es necesario generar informaciÃ³n adicional, escribir a [isscc@issabel.com](mailto:isscc@issabel.com)
