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
Fase 1, tarea 1.4. DataFlow permite leer ventas desde un CSV y convertir las fechas, cantidades y precios a tipos de Python. Todavía no se han implementado el flujo ETL completo, la base de datos ni la aplicación web.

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

## Lectura de ventas
La función `read_sales_csv` de [dataflow/csv_reader.py](dataflow/csv_reader.py) acepta una ruta como texto o como `pathlib.Path`. Lee archivos UTF-8 con o sin BOM y devuelve una lista de diccionarios en el orden del archivo. Usa el encabezado como claves y conserva los valores como texto, incluidas las fechas, cantidades y precios.

Para mostrar la primera venta, ejecuta este comando desde la raíz del proyecto con el entorno virtual activo.

```shell
python -X utf8 -c "from dataflow.csv_reader import read_sales_csv; print(read_sales_csv('data/sample/sales_sample.csv')[0])"
```

El lector no valida el esquema ni las reglas comerciales. Si faltan campos, `DictReader` asigna `None` a las claves correspondientes. Si sobran, los agrupa en una lista bajo la clave `None`.

## Conversión de tipos
En [dataflow/sales_parser.py](dataflow/sales_parser.py), `parse_sale` convierte una venta en un nuevo diccionario. `parse_sales` aplica esa conversión a cada venta y devuelve una nueva lista en el orden original. Ambas funciones conservan intactos los datos de entrada.

| Campos | Tras la lectura | Tras la conversión |
|---|---|---|
| `sale_id`, `product`, `category` | `str` | `str` |
| `date` | `str` | `datetime.date` |
| `quantity`, `unit_price` | `str` | `int` |

Desde la raíz del proyecto, ejecuta este ejemplo en Python con el entorno virtual activo.

```python
from dataflow.csv_reader import read_sales_csv
from dataflow.sales_parser import parse_sales

rows = read_sales_csv("data/sample/sales_sample.csv")
sales = parse_sales(rows)
print(rows[0])
print(sales[0])
```

La conversión todavía no aplica reglas comerciales. Por ejemplo, `"0"` y `"-2"` se convierten en enteros aunque una futura validación pueda rechazarlos.

## Indicadores
`dataflow.metrics.summarize(sales)` calcula ventas, unidades, ingresos en CLP, ticket medio y clasificaciones sobre ventas convertidas. Los importes son enteros y el promedio usa `Decimal` con dos decimales y mitades hacia arriba. Los empates se ordenan por nombre Unicode. Sin ventas, los totales son cero y las agrupaciones quedan vacías.

## Entrada del ETL
El extractor admite UTF-8 con o sin BOM, coma y hasta 5 MiB o 50.000 registros (se aplican ambos límites). Recorta los encabezados y exige las seis columnas exactas, sin duplicados y en cualquier orden. Cada fila conserva su número lógico y su línea física inicial.

La validación admite identificadores de hasta 64 caracteres, fechas reales AAAA-MM-DD y enteros positivos sin signos ni ceros iniciales. Los máximos son 1.000.000 de unidades y 100.000.000 CLP por unidad. Se recortan los extremos y se compactan los espacios internos de productos y categorías.

`dataflow.etl.pipeline.process_sales_csv(path)` devuelve ventas procesadas, indicadores y errores en memoria. Conserva la primera aparición válida de cada identificador recortado y distingue mayúsculas. Una repetición idéntica es un duplicado y una diferente es un conflicto. Ambas quedan fuera de los indicadores.

## Tecnologías previstas
Python, Flask, Pandas, PostgreSQL, Psycopg, HTML, CSS, JavaScript, Git y Pytest.

## Estructura inicial
```text
dataflow/
├── .venv/              (local)
├── data/sample/
│   └── sales_sample.csv
├── dataflow/
│   ├── __init__.py
│   ├── csv_reader.py
│   └── sales_parser.py
├── tests/
│   └── .gitkeep
├── .gitignore
└── README.md
```

## Requisitos iniciales
Git y Python 3.10 o posterior con `venv` y `pip`. Se recomienda Python 3.11 o posterior. Instala Pandas con `python -m pip install -r requirements.txt` en el entorno activo. La tabla conserva textos literales y fechas de Python y calcula importes en enteros de 64 bits.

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

## Pruebas
Instala las dependencias de desarrollo con `python -m pip install -r requirements-dev.txt` y ejecuta `python -m pytest` desde la raíz.

## Verificar la instalación
Con el entorno activo y desde la raíz, ejecuta

```shell
python --version
python -m pip --version
python -c "import dataflow; print(dataflow.__file__)"
```

Comprueba que la ruta de pip esté dentro de `.venv` y que la última línea apunte al archivo `dataflow/__init__.py` de este proyecto.
