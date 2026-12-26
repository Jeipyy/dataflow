# <img src="dataflow/static/mark.svg" alt="" width="32"> DataFlow

[![CI](https://github.com/Jeipyy/dataflow/actions/workflows/ci.yml/badge.svg)](https://github.com/Jeipyy/dataflow/actions/workflows/ci.yml)

DataFlow convierte archivos CSV de ventas en un dashboard de ingresos en pesos chilenos. Antes de guardar, identifica filas inválidas, ventas repetidas y conflictos de identificadores. Puedes revisar cada lote y exportar las ventas que coinciden con tus filtros.

[Recorrido de cuatro minutos](docs/demo.md) · [Docker](#inicio-rápido-con-docker) · [Demo con PostgreSQL temporal](#demostración-web-aislada) · [Demo estática](docs/public_demo.md) · [Pruebas](#pruebas-y-calidad) · [Arquitectura](docs/architecture.md)

![Dashboard de la demo con 1.000 ventas, 2.350 unidades y $106.510.000 de ingresos](docs/screenshots/dashboard-light.png)

## Funcionalidades

- **Importar** un CSV por selección o arrastre. La vista previa separa filas válidas e incidencias. Solo la confirmación guarda ventas y el historial conserva los totales de cada lote.
- **Analizar** ingresos mensuales, participación por categoría y rankings de productos por unidades e ingresos. Los períodos rápidos terminan en la última venta disponible.
- **Explorar y exportar** por producto, ID, fechas y categoría. La descarga incluye todas las páginas filtradas y aplica [protección frente a fórmulas](docs/architecture.md#descarga-de-ventas).
- **Procesar desde la terminal** sin iniciar un servidor. La CLI solo consulta PostgreSQL si solicitas guardar con `--save`.

## Galería

| Tema oscuro | Vista previa con incidencias |
|---|---|
| [![Dashboard oscuro](docs/screenshots/dashboard-dark.png)](docs/screenshots/dashboard-dark.png) | [![Validación de un CSV mixto](docs/screenshots/import-preview.png)](docs/screenshots/import-preview.png) |

[Vista móvil](docs/screenshots/mobile-dashboard.png) · [Importar CSV](docs/screenshots/upload.png) · [Explorar ventas](docs/screenshots/sales.png) · [Historial](docs/screenshots/imports.png)

Las capturas proceden de la demo con datos ficticios. El historial muestra también las dos cargas de ejemplo realizadas después de abrir el dashboard.

## Tecnologías

Python, Flask, Jinja, Flask-WTF, Pandas, Psycopg 3, PostgreSQL y Pytest. La interfaz usa CSS, JavaScript y SVG propios. Los gráficos utilizan [Chart.js 4.5.1, licencia MIT](dataflow/static/vendor/chart-LICENSE.md) y la tipografía es [Inter variable, licencia SIL OFL 1.1](dataflow/static/vendor/inter-LICENSE.txt), distribuida por `@fontsource-variable/inter` 5.2.8. Ambos recursos se sirven localmente, sin CDN ni compilación de frontend.

## Inicio rápido con Docker

Requiere Docker Compose v2 con contenedores Linux. Desde la raíz del repositorio, genera las claves privadas una sola vez con Python. En Linux o macOS usa `python3` si corresponde. Si ya tienes un archivo `.env`, el generador lo conserva. Revisa la [configuración de Compose](docs/docker.md) antes de continuar.

```powershell
python -m scripts.docker_env
docker compose up --build
```

Abre [DataFlow en localhost](http://127.0.0.1:8000/dashboard). La primera ejecución crea una base vacía. Para ver 1.000 ventas ficticias, ejecuta en otra terminal desde el mismo directorio y actualiza la página.

```powershell
docker compose exec web python -m dataflow data/sample/sales_demo.csv --save
```

La carga de referencia suma $106.510.000 CLP. Detén los servicios con `docker compose down`. Las ventas permanecen en el volumen. [Guía de Docker, alternativa sin Python y diagnóstico](docs/docker.md).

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

Para ejecutar solo la aplicación puedes sustituir `requirements-dev.txt` por `requirements.txt`. Si PowerShell bloquea la activación, omite esa línea y usa `.\.venv\Scripts\python.exe` en lugar de `python` a partir de la instalación de dependencias.

## Demostración estática interactiva

Para explorar los ejemplos sin iniciar Flask ni PostgreSQL, usa el entorno Python de la instalación manual y ejecuta desde la raíz del repositorio

```shell
python -m scripts.build_public_demo
python -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Abre [la demo estática local](http://127.0.0.1:8000/dataflow/). Filtra el dashboard, exporta las ventas o prueba una importación. El ETL prepara tres archivos ficticios durante la construcción. Las confirmaciones quedan en memoria hasta recargar. Consulta la [guía de pruebas y publicación en Pages](docs/public_demo.md).

La aplicación completa permite cargar archivos propios y guardar datos en PostgreSQL. Para probar ese flujo con una base desechable sigue la sección siguiente.

## Demostración web aislada

Con el entorno activo, indica la carpeta de los binarios del servidor PostgreSQL. La demo necesita `initdb`, `pg_ctl` y `postgres`. Ajusta la versión de la ruta si corresponde y ejecuta como usuario normal.

```powershell
python -X utf8 -m scripts.demo --pg-bin "C:\Program Files\PostgreSQL\18\bin"
```

En Linux o macOS, si `pg_config` apunta a la instalación del servidor, usa el siguiente comando.

```bash
python -X utf8 -m scripts.demo --pg-bin "$(pg_config --bindir)"
```

Abre [el dashboard temporal](http://127.0.0.1:5001/dashboard) con 1.000 ventas ficticias y sigue el [recorrido guiado](docs/demo.md). Para otro puerto añade `--port 5002`. Ctrl+C detiene la demo y descarta la base en un cierre normal.

### Flask con una base persistente

Prepara una [base exclusiva de DataFlow](docs/database.md) y define las [variables de conexión y sesión](docs/architecture.md#configuración-local-de-flask) en la terminal. El arranque manual no carga `.env` ni inserta ventas.

```shell
python -X utf8 -m flask --app dataflow run --host 127.0.0.1 --port 5000
```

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
demo/                                     Plantillas y módulos de la demo estática
scripts/                                  Generadores y demostración aislada
sql/                                      Esquema PostgreSQL
tests/                                    Pruebas unitarias y de integración
docs/                                     Guías de estudio y base de datos
docker/                                   Inicialización y permisos de Compose
.github/workflows/                        Integración continua y construcción de Pages
```

El servidor calcula los importes en CLP a partir de cantidad y precio. El ticket promedio divide los ingresos por el número de ventas y se redondea a dos decimales. La [guía de aprendizaje](docs/learning_guide.md) sigue una venta desde la lectura del CSV hasta el gráfico mensual.

## Pruebas y calidad

Con las dependencias de desarrollo instaladas, define `DATAFLOW_TEST_PG_BIN` antes de ejecutar Pytest. Además del servidor, las pruebas de permisos necesitan `psql`. Sin esa variable se omiten las pruebas que requieren PostgreSQL.

```powershell
$env:DATAFLOW_TEST_PG_BIN = "C:\Program Files\PostgreSQL\18\bin"
```

En Linux o macOS usa `export DATAFLOW_TEST_PG_BIN="$(pg_config --bindir)"`. Después ejecuta los mismos comandos en ambos sistemas.

```shell
python -m pip check
python -m ruff check
python -m ruff format --check
python -m pytest -ra --cov --cov-report=term-missing
```

El [workflow de CI](.github/workflows/ci.yml) comprueba Python 3.11 y 3.13, rechaza omisiones y prueba el arranque de Compose, la persistencia y la reimportación.

## Limitaciones

- Uso local en un equipo de confianza. No hay autenticación ni separación entre usuarios de las ventas almacenadas. No expongas el puerto a internet.
- El ETL procesa en memoria hasta 5 MiB y 50.000 registros por archivo. También se aplica el límite de longitud de campo del lector CSV.
- El historial conserva contadores. Las incidencias individuales se consultan en la vista previa. Los cambios de esquema en bases persistentes requieren planificación manual.

[Documentación de PostgreSQL](docs/database.md) · [Cambios del proyecto](CHANGELOG.md)
