# DataFlow

## Descripción general
DataFlow será una aplicación web para analizar ventas a partir de archivos CSV con datos ficticios.

## Problema
Los formatos inconsistentes y los registros incompletos dificultan el cálculo de indicadores de ventas. DataFlow busca detectar estos problemas antes del análisis.

## Objetivos
- Importar, validar y transformar los registros mediante un flujo ETL.
- Almacenar los datos procesados en PostgreSQL.
- Mostrar indicadores de ventas en un panel web.

## Estado actual
Fase 1, tarea 1.2. El proyecto cuenta con la estructura inicial, el paquete Python, las reglas de Git y un CSV de ejemplo. Todavía no se han implementado el lector de CSV, el flujo ETL, la base de datos ni la aplicación web.

## Datos de ejemplo
El archivo [data/sample/sales_sample.csv](data/sample/sales_sample.csv) contiene 20 ventas ficticias de enero a marzo de 2026. Cada fila representa una venta de uno o más ejemplares de un solo producto. Los precios están expresados en pesos chilenos (CLP).

| Columna | Significado | Ejemplo |
|---|---|---|
| `sale_id` | Identificador único de la venta | S001 |
| `date` | Fecha de venta (AAAA-MM-DD) | 2026-01-05 |
| `product` | Nombre del producto | Mouse Inalámbrico |
| `category` | Categoría del producto | Periféricos |
| `quantity` | Unidades vendidas | 3 |
| `unit_price` | Precio por unidad en CLP | 15000 |

## Tecnologías previstas
Python, Flask, Pandas, PostgreSQL, Psycopg, HTML, CSS, JavaScript, Git y Pytest.

## Estructura inicial
```text
dataflow/
├── .venv/              (local)
├── data/sample/
│   └── sales_sample.csv
├── dataflow/
│   └── __init__.py
├── tests/
│   └── .gitkeep
├── .gitignore
└── README.md
```

## Requisitos iniciales
Git y Python 3 con `venv` y `pip`. Se recomienda Python 3.11 o posterior. Esta etapa no requiere bibliotecas externas.

## Crear y activar el entorno virtual
Desde la raíz del proyecto, ejecuta la primera línea solo si falta `.venv`. Usa la segunda para activar el entorno en cada terminal nueva.

### Windows PowerShell
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Si el alias `python` falla y tienes Anaconda en tu carpeta de usuario, puedes crear el entorno con `& "$HOME\anaconda3\python.exe" -m venv .venv`.

### Linux y macOS
```bash
python3 -m venv .venv
source .venv/bin/activate
```

## Verificar la instalación
Con el entorno activo y desde la raíz, ejecuta

```shell
python --version
python -m pip --version
python -c "import dataflow; print(dataflow.__file__)"
```

Comprueba que la ruta de pip esté dentro de `.venv` y que la última línea apunte al archivo `dataflow/__init__.py` de este proyecto.
