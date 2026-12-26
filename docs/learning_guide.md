# Seguir la venta S001 por DataFlow

Esta guía sigue una operación real del archivo ficticio. El dato de partida está en la segunda línea de [sales_sample.csv](../data/sample/sales_sample.csv).

```csv
sale_id,date,product,category,quantity,unit_price
S001,2026-01-05,Mouse Inalámbrico,Periféricos,3,15000
```

## 1. Orden de lectura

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
