# <img src="dataflow/static/mark.svg" alt="" width="32"> DataFlow

[![CI](https://github.com/Jeipyy/dataflow/actions/workflows/ci.yml/badge.svg)](https://github.com/Jeipyy/dataflow/actions/workflows/ci.yml)

DataFlow convierte archivos CSV de ventas en un dashboard de ingresos en pesos chilenos. Permite revisar errores antes de guardar, separar duplicados y explorar los resultados en PostgreSQL.

![Dashboard de la demo con 1.000 ventas, 2.350 unidades y $106.510.000 de ingresos](docs/screenshots/dashboard-light.png)

[Docker](#inicio-rápido-con-docker) · [Demo sin Docker](#demostración-web-aislada) · [Arquitectura](docs/architecture.md) · [PostgreSQL](docs/database.md) · [Guía de aprendizaje](docs/learning_guide.md)

## Inicio rápido con Docker

Desde la raíz de un clon nuevo, con Docker Compose v2 y Python disponibles, genera las claves privadas una sola vez. El generador conserva cualquier `.env` existente. En ese caso revisa la [configuración](docs/docker.md) antes de continuar.

```powershell
python -m scripts.docker_env
docker compose up --build
```

Abre [DataFlow en localhost](http://127.0.0.1:8000/dashboard). La primera ejecución crea una base vacía. Para ver 1.000 ventas ficticias, ejecuta en otra terminal desde el mismo directorio y actualiza la página.

```powershell
docker compose exec web python -m dataflow data/sample/sales_demo.csv --save
```

La carga de referencia suma $106.510.000 CLP. Detén los servicios con `docker compose down`. Las ventas permanecen en el volumen. [Guía de Docker, alternativa sin Python y diagnóstico](docs/docker.md).

## Funcionalidades

- **Analizar** los ingresos mensuales, la participación de cada categoría y los productos líderes por unidades e ingresos. Las fechas son inclusivas. Los últimos 30 y 90 días y el año de referencia terminan en la última venta de toda la base.
- **Importar** un CSV por selección o arrastre, revisar las filas válidas y sus incidencias y confirmar una sola vez. El historial conserva los totales de cada lote.
- **Explorar** por producto, ID, período y categoría. Ordenar por fecha o importe y descargar todas las páginas filtradas. Consulta el [formato de exportación segura](docs/architecture.md#descarga-de-ventas) antes de reimportar.
- **Procesar desde la terminal** sin iniciar Flask ni conectarse a PostgreSQL, salvo al solicitar persistencia.

## Galería

| Tema oscuro | Vista previa con incidencias |
|---|---|
| [![Dashboard oscuro](docs/screenshots/dashboard-dark.png)](docs/screenshots/dashboard-dark.png) | [![Validación de un CSV mixto](docs/screenshots/import-preview.png)](docs/screenshots/import-preview.png) |

[Vista móvil](docs/screenshots/mobile-dashboard.png) · [Importar CSV](docs/screenshots/upload.png) · [Explorar ventas](docs/screenshots/sales.png) · [Historial](docs/screenshots/imports.png)

Las capturas proceden de la demo con datos ficticios. El historial muestra también las dos cargas de ejemplo realizadas después de abrir el dashboard.

## Tecnologías

Python, Flask, Jinja, Flask-WTF, Pandas, Psycopg 3, PostgreSQL y Pytest. La interfaz usa CSS, JavaScript y SVG propios. Los gráficos utilizan [Chart.js 4.5.1, licencia MIT](dataflow/static/vendor/chart-LICENSE.md) y la tipografía es [Inter variable, licencia SIL OFL 1.1](dataflow/static/vendor/inter-LICENSE.txt), distribuida por `@fontsource-variable/inter` 5.2.8. Ambos recursos se sirven localmente, sin CDN ni compilación de frontend.

## Instalación manual

Se recomienda Python 3.13 con `venv` y `pip`. CI comprueba también Python 3.11. Ejecuta desde la raíz del repositorio y omite la creación de `.venv` si ya existe.

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```

**Linux y macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

Para ejecutar sin las herramientas de prueba, instala `requirements.txt`.

## Demostración web aislada

Con los binarios de PostgreSQL disponibles, ejecuta desde PowerShell con el entorno activo:

```powershell
python -X utf8 -m scripts.demo --pg-bin "C:\Program Files\PostgreSQL\18\bin"
```

Abre [DataFlow local](http://127.0.0.1:5001). El comando crea una base temporal independiente, aplica el esquema, carga las 1.000 ventas ficticias y abre el servidor solo en la interfaz local. Para otro puerto añade `--port 5002`. En Linux o macOS puedes pasar `--pg-bin "$(pg_config --bindir)"` si tienes el servidor instalado.

Usa **Importar CSV** para descargar el ejemplo, procesarlo, revisar ventas e incidencias y confirmar o cancelar. **Dashboard** filtra los indicadores por fecha y categoría. **Ventas** permite buscar por producto e identificador, ordenar por importe o fecha y avanzar por páginas. **Importaciones** muestra totales por lote. Ctrl+C detiene la demo y descarta los datos temporales en un cierre normal.

## Arranque habitual de Flask

Para guardar de forma permanente, sigue [la configuración de PostgreSQL](docs/database.md). Define las variables en la terminal antes de iniciar la aplicación. No se carga un archivo `.env` automáticamente.

```powershell
python -X utf8 -m flask --app dataflow run --host 127.0.0.1 --port 5000
```

Visita [el dashboard](http://127.0.0.1:5000/dashboard). Si falta PostgreSQL, las consultas muestran un aviso. La [guía](http://127.0.0.1:5000/about), el formulario y la vista previa siguen disponibles. El arranque habitual no inserta ventas.

| Variable | Uso |
|---|---|
| `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` | Conexión exclusiva de DataFlow. |
| `SECRET_KEY` | Firma de sesión y CSRF. Si falta, se genera una clave aleatoria por proceso y reiniciar invalida las sesiones. |
| `MAX_CONTENT_LENGTH` | Tamaño HTTP en bytes. Por defecto 6 MiB para admitir un archivo de hasta 5 MiB y el envoltorio multipart. |
| `DATAFLOW_UPLOAD_DIR` | Directorio privado dedicado fuera de los archivos públicos. Predeterminado en el área temporal del sistema. |
| `UPLOAD_TTL` | Vida de la vista previa en segundos, 1800 por defecto. Limpieza al acceder a las rutas de carga. |

La vista previa conserva el archivo en el servidor y solo acepta una confirmación. Los importes del archivo pueden diferir de lo insertado si ya existen ventas. No hay autenticación ni despliegue público. Usa exclusivamente en localhost. [Arquitectura, rutas y límites](docs/architecture.md).

## Procesar ventas

```shell
python -X utf8 -m dataflow data/sample/sales_sample.csv
python -X utf8 -m dataflow data/sample/sales_invalid.csv
python -X utf8 -m dataflow data/sample/sales_demo.csv
```

Los tres archivos son ficticios. Sin `--save` el programa no se conecta a ninguna base ni crea informes en disco.

| Archivo | Recibidas | Válidas | Inválidas | Duplicadas | Conflictos | Ingresos CLP |
|---|---:|---:|---:|---:|---:|---:|
| [Referencia](data/sample/sales_sample.csv) | 20 | 20 | 0 | 0 | 0 | 2.000.000 |
| [Casos mixtos](data/sample/sales_invalid.csv) | 12 | 3 | 6 | 2 | 1 | 113.000 |
| [Demostración](data/sample/sales_demo.csv) | 1.000 | 1.000 | 0 | 0 | 0 | 106.510.000 |

Códigos de salida: `0` éxito, `2` uso o archivo incorrecto, `3` procesamiento con incidencias (esperado en el segundo ejemplo), `4` configuración o error de PostgreSQL. La terminal muestra las primeras diez incidencias. Para obtener todas en memoria usa `result.errors`.

```python
from dataflow.etl.pipeline import process_sales_csv

result = process_sales_csv("data/sample/sales_sample.csv")
print(result.records[0])
print(result.metrics["monthly_revenue"])
```

Para regenerar únicamente el archivo de demostración ejecuta `python scripts/generate_demo_data.py`. Usa el catálogo de referencia, semilla 2026 y un volumen mensual fijo.

## Contrato CSV

UTF-8 con o sin BOM, separado por comas. Se admiten comas y saltos de línea dentro de campos entrecomillados. Una venta representa uno o más ejemplares del mismo producto.

```csv
sale_id,date,product,category,quantity,unit_price
S001,2026-01-05,Mouse Inalámbrico,Periféricos,3,15000
```

| Campo | Regla | Tipo procesado |
|---|---|---|
| `sale_id` | Identificador de hasta 64 caracteres. Conserva ceros iniciales y mayúsculas. | `str` |
| `date` | Fecha real AAAA-MM-DD | `datetime.date` |
| `product` | Nombre del producto en Unicode | `str` |
| `category` | Categoría abierta, sin catálogo obligatorio | `str` |
| `quantity` | 1 a 1.000.000 unidades | `int` |
| `unit_price` | 1 a 100.000.000 CLP por unidad | `int` |

- Se recortan los extremos del encabezado y se exigen las seis claves exactas en cualquier orden. Columnas repetidas, ausentes o inesperadas, codificación incorrecta, sintaxis CSV ilegible y archivos sin ventas impiden procesar el archivo.
- Todos los valores son obligatorios. Se recortan los extremos y se compactan los espacios internos de producto y categoría. Las cifras solo admiten dígitos ASCII sin signos, separadores, decimales ni ceros iniciales. Los campos faltantes o sobrantes en una fila invalidan esa fila.
- Se conserva la primera aparición válida de cada ID. Tras normalizar, una repetición con los mismos datos es duplicada y una distinta es un conflicto. Se distingue entre mayúsculas y minúsculas. Una fila con varios errores solo cuenta una vez.
- Cada incidencia indica registro lógico (desde 1), línea física inicial, ID disponible, campo, código y mensaje. Los valores rechazados pueden contener datos del archivo y deben tratarse como privados.

## Arquitectura e indicadores

Monolito modular. La CLI y la web comparten el mismo ETL y solicitan la persistencia por separado.

```mermaid
flowchart LR
    U[Usuario] -->|CSV| W[Aplicación Flask]
    W -->|Vista previa| E[Pipeline ETL]
    E -->|Ventas e incidencias| W
    W -->|Confirmación| P[(PostgreSQL)]
    P -->|Consultas filtradas| W
    W --> D[Dashboard]
    W --> X[Exportación CSV]
    C[CLI] --> E
    C -->|Opción --save| P
```

```text
dataflow/
├── __main__.py                           Terminal
├── __init__.py, config.py                Fábrica y configuración web
├── web/                                  Rutas y ciclo de solicitudes
├── templates/, static/                   Jinja, CSS, JavaScript y recursos locales
├── csv_reader.py, sales_parser.py         Lectura educativa y conversión
├── metrics.py                            Indicadores en Python
├── etl/                                  Extracción, validación, limpieza, duplicados y tabla
└── database/                             Conexión, persistencia y consultas
data/sample/                              CSV ficticios
scripts/                                  Generador y demostración aislada
sql/                                      Esquema PostgreSQL
tests/                                    Pruebas unitarias y de integración
docs/                                     Guías de estudio y base de datos
docker/                                   Inicialización y permisos de Compose
.github/workflows/                        Integración continua
```

`read_sales_csv` y `parse_sales` permiten estudiar texto y conversión por separado. El ETL usa `csv.reader` para comprobar las cabeceras antes de crear diccionarios. Reutiliza `parse_sale`, conserva los originales y calcula `amount` con Pandas. Los textos como `NA` y las fechas de Python se mantienen como objetos.

El resumen incluye ventas, unidades, productos y categorías distintos, ingresos, ticket medio, rankings y meses AAAA-MM. Los ingresos son cantidad por precio, sin descontar costos. El promedio usa `Decimal` con dos decimales y mitades hacia arriba. Los empates se ordenan por nombre Unicode. Sin ventas válidas, totales y ticket son cero y las agrupaciones quedan vacías.

**Límites.** Procesamiento en memoria hasta 5 MiB y 50.000 registros, sujeto también al límite de campo de `csv`. Los máximos de cantidad, precio y filas acotan la suma a 5 × 10¹⁸ CLP, dentro de `int64`. El resumen de una carga corresponde al archivo y puede diferir del acumulado histórico.

## PostgreSQL, pruebas y calidad

Consulta la [configuración y el modelo](docs/database.md) antes de usar `--save`. Se requiere una base exclusiva de DataFlow con [el esquema](sql/schema.sql) aplicado y las cinco variables de [.env.example](.env.example) definidas en el proceso. El programa no carga archivos de secretos.

```shell
python -m dataflow data/sample/sales_sample.csv --save
python -m pytest
```

Sin `DATAFLOW_TEST_PG_BIN` se omiten las pruebas de integración. Para habilitarlas, indica el directorio de los binarios locales de PostgreSQL. La suite crea su propio clúster temporal.

```powershell
$env:DATAFLOW_TEST_PG_BIN = "C:\Program Files\PostgreSQL\18\bin"
python -m pytest -ra --cov --cov-report=term-missing
python -m ruff check
python -m ruff format --check
```

En Linux o macOS usa `export DATAFLOW_TEST_PG_BIN="$(pg_config --bindir)"` si tienes instalado el servidor. Ejecuta las pruebas como usuario normal.

El [workflow de CI](.github/workflows/ci.yml) comprueba dependencias, formato, pruebas y cobertura. Rechaza pruebas omitidas y verifica en otro trabajo el arranque de Compose, la persistencia y la reimportación.

## Limitaciones

Uso local en un equipo de confianza. No hay autenticación ni aislamiento de los datos guardados entre usuarios. Las cookies funcionan sobre HTTP local. No expongas el puerto a internet. El ETL procesa cada archivo en memoria. El historial conserva contadores, no el detalle de cada error. Los cambios de esquema sobre bases persistentes requieren planificación manual.

[Guía de aprendizaje con la venta S001](docs/learning_guide.md) · [Cambios del proyecto](CHANGELOG.md)
