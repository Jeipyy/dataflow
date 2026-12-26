# Seguir la venta S001 por DataFlow

Esta guía sigue una operación real del archivo ficticio. El dato de partida está en la segunda línea de [sales_sample.csv](../data/sample/sales_sample.csv).

```csv
sale_id,date,product,category,quantity,unit_price
S001,2026-01-05,Mouse Inalámbrico,Periféricos,3,15000
```

## 1. Orden de lectura

### Vocabulario para leer el código

Una variable da nombre a un valor. Su tipo determina qué operaciones tienen sentido. El archivo contiene texto. Para calcular el importe de S001 hay que obtener enteros.

```python
from dataflow.csv_reader import read_sales_csv
from dataflow.etl.pipeline import process_sales_csv

path = "data/sample/sales_sample.csv"
rows = read_sales_csv(path)
original = rows[0]
result = process_sales_csv(path)
sale = result.records[0]
print(original["quantity"], type(original["quantity"]))  # 3, str
print(sale["quantity"], type(sale["quantity"]))  # 3, int
print(sale["amount"])  # 45000
```

`rows` es una lista ordenada. `rows[0]` es su primer diccionario, que asocia nombres de columnas con valores. La expresión `"3" * 2` repite texto y da `"33"`. En cambio, `3 * 2` da el entero `6`. Separar la lectura y la conversión evita confundir ambas operaciones.

Un módulo es un archivo Python. Con `from ... import ...` se obtiene una función definida en otro módulo. Cada llamada recibe argumentos y devuelve un valor mediante `return`. Aquí los dos lectores abren el mismo archivo por separado para comparar resultados. En el flujo normal basta con llamar a `process_sales_csv`.

Empieza por [csv_reader.py](../dataflow/csv_reader.py), [sales_parser.py](../dataflow/sales_parser.py) y [metrics.py](../dataflow/metrics.py). Permiten estudiar una venta sin ocuparse todavía de la base de datos. Después sigue [el coordinador](../dataflow/etl/pipeline.py) y abre los módulos que llama. Termina con la terminal, la base de datos y las pruebas de integración.

La terminal sigue otro orden. Al ejecutar `python -m dataflow data/sample/sales_sample.csv`, Python abre [__main__.py](../dataflow/__main__.py). La función `main` obtiene la ruta con `argparse` y llama al coordinador.

```python
result = process_sales_csv(args.file)
```

Aquí `args.file` es el argumento concreto. En la definición de la función el parámetro que recibe ese valor se llama `file_path`. El resultado de la llamada queda asociado al nombre `result`. Importar el módulo no ejecuta la CLI porque la llamada a `main()` está protegida por la condición `if __name__ == "__main__"`.

## 2. Del texto al diccionario

El lector educativo abre el archivo dentro de un bloque que lo cierra incluso si ocurre un error.

```python
with open(file_path, "r", encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file, strict=True)
    return list(reader)
```

`utf-8-sig` admite una marca BOM inicial. El módulo CSV interpreta las comillas, comas y saltos de línea. `DictReader` usa el encabezado como claves. Para S001, `rows[0]["quantity"]` es el texto `"3"`. El índice cero selecciona la primera venta y la clave selecciona un dato dentro de ella.

El ETL abre el archivo en [extract.py](../dataflow/etl/extract.py). Lee una cantidad limitada de bytes y decodifica en UTF-8. Usa `csv.reader` para revisar el encabezado antes de formar diccionarios. Si dos columnas se llamaran `product`, un diccionario solo podría guardar un valor con esa clave. Por eso un encabezado repetido detiene el archivo.

Un `SourceRow` guarda valores, ancho, número de registro y línea de inicio. S001 es el registro 1 en la línea 2. Un nombre entrecomillado puede ocupar varias líneas físicas y seguir siendo un único campo.

## 3. Validar, limpiar y convertir

En [validate.py](../dataflow/etl/validate.py), `validate(row)` devuelve una lista de problemas. S001 produce `[]`. Si una fila tiene fecha imposible y precio vacío, habrá dos incidencias y una sola fila inválida. El ciclo de procesamiento agrega los detalles y usa `continue` para pasar a la siguiente fila.

En [transform.py](../dataflow/etl/transform.py) se construye otro diccionario y se recortan espacios. `parse_sale` recibe valores de texto y construye un nuevo diccionario con expresiones como estas.

```python
"date": date.fromisoformat(_text(sale, "date")),
"quantity": int(_text(sale, "quantity")),
"unit_price": int(_text(sale, "unit_price")),
```

El identificador sigue siendo `"S001"`. La fecha representa el 5 de enero y permite restar fechas. Cantidad y precio pasan a ser los enteros 3 y 15000. La expresión `int("-2")` también produce un entero. La regla de positividad pertenece a la validación del ETL.

El conversor educativo permite ver cómo se recorre una lista.

```python
parsed_sales = []
for sale in sales:
    parsed_sales.append(parse_sale(sale))
return parsed_sales
```

En cada vuelta, `sale` representa una venta. `append` agrega el diccionario devuelto al final de la lista nueva. Si se editara directamente `sale["quantity"]`, también cambiaría el diccionario original. Crear uno nuevo evita ese efecto. El ETL usa `parse_sale` individualmente para conservar las coordenadas de origen.

## 4. Identificadores y Pandas

[duplicates.py](../dataflow/etl/duplicates.py) consulta un diccionario llamado `accepted`. Su clave es el identificador. La primera S001 válida queda guardada. Otra S001 por tres unidades con los demás datos iguales es duplicada. Una S001 por cuatro unidades genera conflicto. La ubicación en el CSV no participa en esa comparación.

[table.py](../dataflow/etl/table.py) convierte las filas aceptadas en un DataFrame. Cada columna reúne el mismo campo de todas las ventas. Los valores de texto como `"NA"` conservan su significado. Las dos columnas numéricas usan enteros de 64 bits dentro de los límites comprobados.

```python
frame["amount"] = frame["quantity"] * frame["unit_price"]
```

Pandas realiza la multiplicación fila por fila en una sola expresión. Para S001 el resultado es 45.000 CLP. `add_amounts` devuelve diccionarios nuevos con ese importe y la trazabilidad. Los registros originales siguen disponibles para diagnóstico.

## 5. Acumuladores e indicadores

```python
totals[name] = totals.get(name, 0) + sale["quantity"]
```

Un acumulador conserva un resultado parcial entre vueltas de un ciclo. La primera vez que aparece Mouse Inalámbrico, `get` utiliza cero. S001 aporta 3 y las siguientes ventas aportan 5, 4 y 2. El resultado es 14 unidades.

`sale_amount` multiplica cantidad por precio con Python. `total_revenue` suma los importes y `average_ticket` divide por el número de ventas. Para la referencia son 2.000.000 / 20 = 100.000 CLP. Los meses incluyen el año para separar eneros de años distintos. El resumen de Python permite comprobar los resultados de Pandas y SQL de forma independiente.

## 6. Comunicación entre módulos y errores

El coordinador devuelve un `ImportResult`. La CLI lee `records`, `metrics`, `errors` y contadores sin tener que conocer la sintaxis del CSV. Un error como una fecha imposible se comunica con un objeto `Issue`. Un archivo ilegible genera `FileError` porque no puede recorrerse de forma fiable. La terminal captura esa excepción y devuelve el código 2. Los errores inesperados de programación siguen visibles.

## 7. Persistencia opcional

Solo con `--save` la CLI solicita una conexión a [connection.py](../dataflow/database/connection.py). Cada variable de entorno configura un dato de conexión. El bloque `with` controla su cierre.

[repository.py](../dataflow/database/repository.py) crea una importación, recibe su clave interna y la asocia a S001. La transacción engloba todas las filas y el resumen final. Si se produce un fallo antes de confirmar, se revierten los cambios del lote. Los parámetros SQL se envían separados del texto de la consulta.

```sql
ON CONFLICT (sale_id) DO NOTHING RETURNING id
```

Si S001 ya existe, PostgreSQL impide insertarla otra vez. El repositorio consulta sus campos para distinguir una repetición de un conflicto. El primer lote sigue siendo el origen de la venta.

[queries.py](../dataflow/database/queries.py) consulta ventas guardadas. `WHERE` restringe fechas, `JOIN` recupera el archivo de origen y `GROUP BY` reúne filas de una misma categoría. `SUM(quantity::numeric * unit_price)` acumula los ingresos con precisión suficiente. S001 suma 45.000 a Periféricos y a enero de 2026.

## 8. Qué demuestran las pruebas

[Las pruebas](../tests/) preparan entradas independientes y usan `assert` para comparar resultados. Un `tmp_path` permite escribir casos defectuosos sin tocar el CSV original. `test_sales_parser.py` compara copias profundas para detectar mutaciones. `test_pipeline.py` comprueba que los errores no alteren los recuentos. `test_table.py` compara Python con Pandas.

Las pruebas de integración ejecutan el esquema en un servidor PostgreSQL temporal, contrastan consultas con la referencia y fuerzan errores para comprobar la reversión. También simulan dos conexiones que intentan guardar el mismo lote. Consulta [la guía de base de datos](database.md) para habilitarlas.

El recorrido completo de S001 queda así: línea 2, registro 1, venta válida, primera aparición, 3 unidades, 45.000 CLP, una contribución al resumen y, si se solicita guardar, una única fila persistente.


## 9. Cómo viaja S001 desde el navegador

Flask es la biblioteca que recibe solicitudes HTTP y devuelve respuestas. Al arrancar con `python -m flask --app dataflow run`, Flask busca la función `create_app()` en [el paquete](../dataflow/__init__.py). Esta fábrica construye una aplicación con su configuración. Las pruebas pueden construir otra con una carpeta temporal diferente, sin iniciar un servidor.

Un Blueprint es un grupo de rutas. Por ejemplo, [uploads.py](../dataflow/web/uploads.py) reúne las operaciones sobre el mismo formulario. Flask combina su prefijo `/upload` con la ruta de cada función.

1. Al abrir la página, el navegador envía un **GET** a `/upload`. La función devuelve HTML. Jinja completa la plantilla con valores de Python y reutiliza la navegación de `base.html`. El escape automático muestra como texto los signos especiales que vengan de un producto.
2. El formulario envía un **POST** con el archivo en varias partes. Flask-WTF verifica un token CSRF antes de ejecutar la ruta. El token permite distinguir una solicitud del formulario de otra enviada desde un sitio ajeno aprovechando la sesión.
3. La sesión vincula solicitudes consecutivas mediante una cookie firmada. Firmar permite detectar cambios, pero no cifra su contenido. Por eso el navegador solo conserva datos de control del lote. El servidor guarda temporalmente el CSV con un nombre aleatorio.
4. `process_sales_csv(path)` realiza el recorrido de los apartados anteriores. S001 aparece en la vista previa con tres unidades y $45.000. Hasta aquí PostgreSQL no ha recibido ventas.
5. Cancelar elimina el temporal. Confirmar envía otro POST con el identificador. El servidor verifica la sesión y la huella, reclama el archivo una sola vez y repite el ETL. Nunca acepta un precio calculado por el navegador.
6. `save_import(get_db(), result)` obtiene una conexión asociada a la solicitud y guarda el lote en una transacción. Si S001 ya estaba registrada, se compara su contenido y se conserva la original.
7. El servidor responde con una redirección 303 y el navegador hace un GET al comprobante. Recargar esa página repite la consulta del resultado, sin volver a guardar.
8. Al volver al dashboard se ejecutan las consultas SQL de agregación. Flask entrega los resultados a Jinja, que aplica el filtro `clp`. Si la base estaba vacía y se confirmó el archivo original, el resumen muestra 20 ventas y $2.000.000.

Para estudiar el recorrido, lee primero [el formulario](../dataflow/templates/upload.html), después la función `upload`, la [vista previa](../dataflow/templates/preview.html), `confirm` y [el dashboard](../dataflow/web/dashboard.py). En [la prueba de confirmación](../tests/integration/test_uploads_db.py) el cliente Flask hace solicitudes equivalentes y verifica lo que llega a PostgreSQL.

## 10. De los controles de la página a PostgreSQL

Abre la demo y elige **Monitores**. Al aplicar el filtro, el navegador solicita
`/dashboard?category=Monitores` junto con los otros campos del formulario.
[filters.py](../dataflow/web/filters.py) interpreta las fechas, comprueba el orden
y crea un objeto de filtros. [queries.py](../dataflow/database/queries.py) pasa sus
valores como parámetros a PostgreSQL. El mismo conjunto de ventas alimenta los
indicadores, las categorías, los meses y los dos rankings. El historial reciente
sigue mostrando todas las cargas porque cada archivo puede mezclar categorías.

Los accesos rápidos rellenan fechas en UTC para evitar saltos por cambio de hora.
La referencia es la última venta de toda la base. Para 30 días se restan 29
porque se incluyen los dos extremos. En la demo el intervalo va del 2 al 31 de
diciembre de 2026. Comprueba que al aplicar ese intervalo sin categoría aparecen
124 ventas por $13.725.000. El botón Limpiar vuelve a mostrar toda la serie.

### Cómo se construye la pantalla

[base.html](../dataflow/templates/base.html) contiene el menú, el título y los
bloques que cada página completa. Jinja expande los bucles en el servidor y
escapa el texto de los archivos. Las macros de [_ui.html](../dataflow/templates/_ui.html)
reutilizan iconos, alertas y estados vacíos. Las plantillas de ventas y vista
previa comparten la misma tabla.

[styles.css](../dataflow/static/css/styles.css) define colores, tamaños y espacios.
CSS Grid reparte el ancho disponible. En móvil los gráficos se apilan y las tablas
se desplazan dentro de su contenedor. [navigation.js](../dataflow/static/js/navigation.js)
activa el panel móvil, aísla el foco del contenido de fondo y lo devuelve al botón
al cerrar con Escape. [theme.js](../dataflow/static/js/theme.js) se carga antes de
los estilos para elegir entre la preferencia guardada y la del sistema.
Si el almacenamiento está bloqueado, la selección manual se conserva durante la página actual.

### Del agregado al gráfico

[dashboard.py](../dataflow/web/dashboard.py) recibe los totales SQL y prepara
las etiquetas, los importes en CLP y los porcentajes redondeados a una décima.
Por redondeo, la suma de las etiquetas puede diferir de 100 %. La plantilla usa
`tojson` en un bloque de datos. [dashboard.js](../dataflow/static/js/dashboard.js)
lee su contenido con `JSON.parse` y dibuja la serie y la dona con Chart.js.
Solo las coordenadas requieren aproximar números grandes con `Number`.
Las etiquetas monetarias conservan el texto exacto del servidor. Al cambiar el tema
se destruyen los gráficos antes de volver a dibujarlos. Prueba también la tabla
mensual desplegable, que funciona sin JavaScript.

### Importar y exportar

[upload.js](../dataflow/static/js/upload.js) permite soltar o seleccionar un archivo.
El nombre se muestra con `textContent`. El servidor repite las validaciones, incluso
si JavaScript está desactivado. La barra de la vista previa representa registros,
no errores. Una sola fila puede explicar varias incidencias.

En Ventas busca `Monitor` y elige diez filas por página. En una demo nueva verás
147 coincidencias. Exportar solicita otra ruta con la búsqueda y el orden aplicados.
[export.py](../dataflow/web/export.py) lee las 147 ventas en un cursor por lotes,
sin aplicar la paginación de la tabla. El escritor CSV entrecomilla los campos y
protege los textos que una hoja de cálculo podría interpretar como fórmulas.
Revisa el [contrato de descarga](architecture.md#descarga-de-ventas) para entender
por qué un texto exportado puede incluir un apóstrofo adicional.

### Dónde aparece S001

Con la base inicialmente vacía y solo [el ejemplo](../data/sample/sales_sample.csv) confirmado, S001 aporta tres unidades y $45.000 a enero de 2026. El total mensual es $506.000 y el del archivo es $2.000.000. El ticket promedio divide los ingresos por 20 ventas, no por 48 unidades. El gráfico recibe el agregado de enero. La tabla de Ventas permite encontrar el registro original buscando S001.

En [queries.py](../dataflow/database/queries.py), `monthly_metrics` utiliza SQL para agrupar las ventas por año y mes. `sum(quantity::numeric * unit_price)` vuelve a calcular los importes a partir de los campos guardados. El servidor usa el mismo filtro que los indicadores. [test_dashboard.py](../tests/integration/test_dashboard.py) comprueba el resultado en HTML con una base temporal.

## 11. Por qué existen dos contenedores

El [Dockerfile](../Dockerfile) describe cómo construir la imagen web. Un contenedor es una instancia en ejecución de esa imagen. Gunicorn atiende las solicitudes y llama a la aplicación que crea Flask. El servicio `db` ejecuta PostgreSQL. [Compose](../compose.yaml) los conecta por una red interna y monta un volumen para que S001 sobreviva a la sustitución de los contenedores. El archivo de una vista previa sigue siendo temporal.

La carga opcional ejecuta `python -m dataflow data/sample/sales_demo.csv --save` dentro de la web. Usa el mismo ETL y la misma transacción que la interfaz. Este archivo contiene identificadores que comienzan con D. Para seguir S001 utiliza el ejemplo pequeño.

## 12. Cómo se comprueba un cambio

Una prueba unitaria verifica una función con entradas conocidas. Una prueba de integración puede seguir la venta desde el formulario hasta la tabla SQL. En [conftest.py](../tests/integration/conftest.py), Pytest prepara el clúster temporal una vez por sesión y proporciona un esquema independiente a cada prueba que usa `db`.

El [workflow de CI](../.github/workflows/ci.yml) automatiza Ruff, Pytest y la cobertura en Linux. Lee el XML de Pytest para detectar omisiones. Otro trabajo construye los contenedores, carga el archivo grande, recrea los servicios y repite la carga. Espera 1.000 ventas existentes y ninguna nueva. Así verifica tanto el volumen como el tratamiento de duplicados.

## 13. Qué cambia al abrir la demo estática

En Flask, cada consulta del dashboard llega al servidor. PostgreSQL agrupa las ventas y Jinja genera el HTML de la respuesta. En la [demo estática](public_demo.md), GitHub Actions ejecuta Python antes de la visita. El generador transforma los tres CSV en un archivo JSON con registros, indicadores y errores. GitHub Pages puede servir esos archivos tal como se construyeron.

Prueba **Ventas de ejemplo** en **Probar importación**. Tras confirmar, busca S001 en Ventas y recarga la pestaña. S001 desaparece porque la lista de ventas solo vivía en memoria. En la aplicación completa, una transacción confirmada guarda S001 en PostgreSQL y puedes volver a consultarla.
