<div align="center">

<h1><img src="https://raw.githubusercontent.com/alejandro-meza/logolith/main/docs/img/logo.svg" width="520" alt="logolith"></h1>

**Logos ASCII en color para CLIs de terminal: se comparan juntos, se elige uno y se exporta como código.**

[![CI](https://github.com/alejandro-meza/logolith/actions/workflows/ci.yml/badge.svg)](https://github.com/alejandro-meza/logolith/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![Licencia: MIT](https://img.shields.io/badge/licencia-MIT-green)](https://github.com/alejandro-meza/logolith/blob/main/LICENSE)

[English](https://github.com/alejandro-meza/logolith/blob/main/README.md) · **Español**

[Instalación](#instalación) ·
[Primeros pasos](#primeros-pasos) ·
[Guía de uso](https://github.com/alejandro-meza/logolith/blob/main/docs/guia.md) ·
[Cambios](https://github.com/alejandro-meza/logolith/blob/main/CHANGELOG.md)

<img src="https://raw.githubusercontent.com/alejandro-meza/logolith/main/docs/img/sample-sheet.png" width="640" alt="El asistente de logolith, en inglés: el texto my-program en los cinco modos de gradiente, de naranja a violeta, y el menú para elegir uno">

</div>

Elegir el logo de una CLI es combinar fuente, paleta y gradiente, y esas decisiones
no se pueden evaluar de a una. `logolith` imprime todas las combinaciones juntas y
numeradas. La respuesta pasa a ser un número, y ese número se convierte en archivos
listos para integrar en el proyecto.

## Características

- **Comparación directa.** Una hoja numerada con cada combinación de fuente, paleta y
  modo, dibujada en la terminal donde se va a usar.
- **Catálogo completo.** Más de 500 fuentes de FIGlet, medidas para el texto elegido y
  filtrables por ancho o por ASCII puro.
- **Colores del proyecto.** Detecta los colores que el proyecto ya usa, o acepta los que
  se indiquen. Nunca propone una paleta propia.
- **Exportación sin ataduras.** Exporta a Python, Bash, Rust, JavaScript, TypeScript, Go,
  C/C++, C# y PowerShell, o a JSON para cualquier otro lenguaje. El proyecto destino no
  necesita logolith.
- **Resultado fiel.** Lo que muestra la hoja es lo que imprime la CLI: ambas usan el mismo
  cálculo de color.
- **Automatizable.** Cada paso tiene un subcomando determinista, sin preguntas, y una skill
  les enseña a los agentes de código a usarlos.

La interfaz está en inglés y en español: `logolith language en` la cambia. El código exportado
siempre queda en inglés.

## Instalación

Requiere Python 3.10 o posterior.

```bash
pipx install logolith
```

También con `uv`:

```bash
uv tool install logolith
```

La [guía de instalación](https://github.com/alejandro-meza/logolith/blob/main/docs/instalacion.md)
explica cómo instalar desde un clon, actualizar, desinstalar y resolver instalaciones
duplicadas.

## Primeros pasos

### Con el asistente

Desde la raíz del proyecto que necesita el logo:

```bash
logolith
```

El asistente guía la elección de texto, fuente, colores y gradiente, con una vista previa
en cada paso. No exporta nada sin confirmación.

### Con comandos

```bash
# 1. Comparar las variantes, con los colores que ya usa el proyecto
logolith sheet "mi-cli" --project . --mode all --manifest variantes.json

# 2. Exportar la elegida; en este ejemplo, la 7
logolith eject --manifest variantes.json --pick 7 --package mi_cli \
    -o mi_cli/logo/__init__.py \
    --resource-out mi_cli/logo/logo.txt \
    --readme-out mi_cli/logo/README.md
```

Si el proyecto todavía no tiene colores propios, se puede usar `--color "#2563eb"` en
lugar de `--project`.

En el código de la CLI alcanza con una llamada al arrancar:

```python
from mi_cli.logo import render_logo

render_logo()
```

## Formatos de exportación

| Destino | Opción | Genera | Requiere |
|---|---|---|---|
| Python | por defecto | módulo con `render_logo()` | `rich` |
| Python configurable | `--runtime` | lo mismo, con fuente y modo intercambiables | `rich`; logolith es opcional |
| Bash | `--format bash` | script con `print_logo` | Bash 3.2 o posterior |
| Rust | `--format rust` | módulo con `print_logo()` y el arte con sus colores | Rust 1.70 o posterior |
| JavaScript | `--format javascript` | módulo ES con `printLogo()` y el arte con sus colores | Node 20 o posterior |
| TypeScript | `--format typescript` | lo mismo, con tipos | Node 20 o posterior |
| Go | `--format go` | paquete con `logo.Print()` y el arte con sus colores | Go 1.21 o posterior |
| C y C++ | `--format c` | encabezado único con `logo_print()` y el arte con sus colores | C99 o C++11 o posterior |
| C# | `--format csharp` | clase `Logo` con `Logo.Print()` y el arte con sus colores | .NET 8 o posterior (C# 9 o posterior) |
| PowerShell | `--format powershell` | script con `Show-Logo` y `Get-Logo` | Windows PowerShell 5.1 o PowerShell 7.4 o posterior |
| Otros | `--format json` | el arte y sus colores, como datos | un lector de JSON |

Si se pide, cada exportación escribe también el arte en `logo.txt` y una guía de integración. El
código generado queda en inglés. La
[guía de uso](https://github.com/alejandro-meza/logolith/blob/main/docs/guia.md#exportar)
detalla cada formato.

## Comandos

| Comando | Función |
|---|---|
| `logolith` | abre el asistente |
| `logolith sheet` | imprime la hoja de muestras numerada |
| `logolith preview` | muestra una sola variante |
| `logolith fonts` | recorre y mide el catálogo de fuentes |
| `logolith palette` | detecta los colores de un proyecto |
| `logolith modes` | lista los modos de gradiente |
| `logolith gen` | genera el arte sin color |
| `logolith eject` | exporta la variante elegida |
| `logolith language` | muestra o cambia el idioma de la interfaz |
| `logolith skill` | instala la skill para agentes de código |

`logolith <comando> --help` muestra todas las opciones.

## Documentación

- [Guía de uso](https://github.com/alejandro-meza/logolith/blob/main/docs/guia.md): fuentes,
  colores, gradientes, exportación y automatización.
- [Instalación](https://github.com/alejandro-meza/logolith/blob/main/docs/instalacion.md):
  métodos, versiones y desinstalación.
- [Manual en PDF](https://github.com/alejandro-meza/logolith/blob/main/docs/output/manual/logolith-manual-es.pdf):
  las dos guías en un solo documento.
- [Rendimiento](https://github.com/alejandro-meza/logolith/blob/main/benchmarks/README.md)
  (en inglés): mediciones de la lectura del catálogo.

## Contribuir

[CONTRIBUTING.md](https://github.com/alejandro-meza/logolith/blob/main/CONTRIBUTING.md)
(en inglés) explica cómo preparar el entorno, la estructura del código y las reglas del proyecto. Los
errores y las propuestas se reciben en
[Issues](https://github.com/alejandro-meza/logolith/issues).

## Licencia

[MIT](https://github.com/alejandro-meza/logolith/blob/main/LICENSE) © Alejandro Meza
