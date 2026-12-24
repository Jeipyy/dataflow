# DataFlow

Procesamiento de ventas en pesos chilenos (CLP) desde archivos CSV. DataFlow detecta problemas de formato, separa ventas repetidas y calcula indicadores sobre las filas aceptadas. Puede guardar las ventas en PostgreSQL bajo petición.

La aplicación de terminal funciona sin servidor. Quedan pendientes la aplicación web y el dashboard.

## Instalación

Usa Python 3.10 o posterior con `venv` y `pip` (probado con 3.13), desde la raíz del repositorio. Omite la creación de `.venv` si ya existe.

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

Para ejecutar sin las herramientas de prueba, instala `requirements.txt`. El proyecto utiliza Python, Pandas, Psycopg 3, PostgreSQL opcional y Pytest para pruebas.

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

Monolito modular. La CLI coordina el procesamiento y solicita la persistencia por separado.

```text
dataflow/
├── __main__.py                           Terminal
├── csv_reader.py, sales_parser.py         Lectura educativa y conversión
├── metrics.py                            Indicadores en Python
├── etl/                                  Extracción, validación, limpieza, duplicados y tabla
└── database/                             Conexión, persistencia y consultas
data/sample/                              CSV ficticios
scripts/                                  Generador reproducible
sql/                                      Esquema PostgreSQL
tests/                                    Pruebas unitarias y de integración
docs/                                     Guías de estudio y base de datos
```

`read_sales_csv` y `parse_sales` permiten estudiar texto y conversión por separado. El ETL usa `csv.reader` para comprobar las cabeceras antes de crear diccionarios. Reutiliza `parse_sale`, conserva los originales y calcula `amount` con Pandas. Los textos como `NA` y las fechas de Python se mantienen como objetos.

El resumen incluye ventas, unidades, productos y categorías distintos, ingresos, ticket medio, rankings y meses AAAA-MM. Los ingresos son cantidad por precio, sin descontar costos. El promedio usa `Decimal` con dos decimales y mitades hacia arriba. Los empates se ordenan por nombre Unicode. Sin ventas válidas, totales y ticket son cero y las agrupaciones quedan vacías.

**Límites.** Procesamiento en memoria hasta 5 MiB y 50.000 registros, sujeto también al límite de campo de `csv`. Los máximos de cantidad, precio y filas acotan la suma a 5 × 10¹⁸ CLP, dentro de `int64`. El resumen de una carga corresponde al archivo y puede diferir del acumulado histórico.

## PostgreSQL opcional y pruebas

Consulta la [configuración y el modelo](docs/database.md) antes de usar `--save`. Se requiere una base exclusiva de DataFlow con [el esquema](sql/schema.sql) aplicado y las cinco variables de [.env.example](.env.example) definidas en el proceso. El programa no carga archivos de secretos.

```shell
python -m dataflow data/sample/sales_sample.csv --save
python -m pytest
```

Sin `DATAFLOW_TEST_PG_BIN` se omiten las pruebas de integración. Para habilitarlas, indica el directorio de los binarios locales de PostgreSQL. La suite crea su propio clúster temporal.

```powershell
$env:DATAFLOW_TEST_PG_BIN = "C:\Program Files\PostgreSQL\18\bin"
python -m pytest
```

En Linux o macOS usa `export DATAFLOW_TEST_PG_BIN="$(pg_config --bindir)"` si tienes instalado el servidor. Ejecuta las pruebas como usuario normal.

[Guía de aprendizaje con la venta S001](docs/learning_guide.md)
