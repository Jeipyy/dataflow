# PostgreSQL para DataFlow

Con [Docker Compose](docker.md) la inicialización es automática para un volumen vacío. Las instrucciones manuales siguientes corresponden a una instalación independiente. No apuntes las pruebas ni la demo temporal a una base personal.

## Preparar una base dedicada

Usa una base vacía exclusiva para DataFlow y una cuenta con permisos adecuados. La aplicación no crea bases ni modifica servicios. Aplica el esquema una sola vez desde la raíz. El ejemplo supone un cliente `psql` disponible en la terminal y una base local ya creada.

```powershell
$env:DB_HOST = "127.0.0.1"
$env:DB_PORT = "5432"
$env:DB_NAME = "dataflow"
$env:DB_USER = "dataflow_app"
psql -X -v ON_ERROR_STOP=1 --single-transaction -h $env:DB_HOST -p $env:DB_PORT -U $env:DB_USER -d $env:DB_NAME -f sql/schema.sql
```

Usa el mecanismo local de autenticación de `psql`. Para la aplicación define también `DB_PASSWORD` solo en la sesión. En PowerShell 7 puedes usar el siguiente bloque.

```powershell
$env:DB_PASSWORD = Read-Host "Clave de la base dedicada" -MaskInput
try {
    python -X utf8 -m dataflow data/sample/sales_sample.csv --save
} finally {
    Remove-Item Env:DB_PASSWORD
}
```

En Linux y macOS exporta las mismas variables en la terminal. Evita guardar la clave en el historial, en el repositorio o en el ejemplo de configuración. Psycopg usa los valores del entorno al llamar a `connect()`. La CLI oculta los detalles de conexión en errores de base de datos.

## Modelo y transacción

- `imports` registra una fila por lote confirmado, con nombre de archivo, instante con zona horaria, estado y contadores. Los errores detallados permanecen en memoria para evitar almacenar el contenido de filas rechazadas.
- `sales` conserva los seis campos comerciales y una referencia al lote que insertó la venta. Las claves internas son enteros autogenerados. La clave de negocio `sale_id` es única y sensible a mayúsculas con colación C. Se usa la misma colación para ordenar productos y categorías de forma reproducible con UTF-8.
- Los índices de fecha y de clave foránea facilitan filtros y búsquedas por importación. La restricción única ya indexa el identificador. Los importes se calculan al consultar, convirtiendo a `numeric` antes de multiplicar. Las consultas por fechas incluyen ambos extremos.
- El ETL comprueba formato y normalización. SQL vuelve a controlar campos obligatorios, límites, fechas y recuentos. Para conservar toda la política de limpieza, usa el ETL antes de guardar.
- `save_import` registra el lote en estado `pending`, inserta por orden de ID para reducir bloqueos cruzados y actualiza los contadores en una sola transacción. Una excepción revierte la operación. Dentro de una transacción externa, el llamador controla su confirmación definitiva.
- En el aislamiento normal READ COMMITTED, `ON CONFLICT DO NOTHING` deja intacta la venta existente. Una segunda consulta lee el registro que ganó la inserción y compara los seis campos normalizados. El ID se informa como existente o en conflicto. Nunca se reemplaza su lote de origen.

Las dos igualdades usan ámbitos distintos.

```text
total_rows = valid_rows + invalid_rows + duplicate_rows + conflict_rows
valid_rows = inserted_rows + existing_rows + db_conflict_rows
```

Un archivo con errores se guarda parcialmente si se pide `--save`. Se registra incluso un lote sin filas aceptadas (`rejected`). El estado `partial` señala incidencias de archivo o conflictos con la base. Reimportar 20 ventas idénticas crea otro lote `ok` con 20 existentes, cero inserciones y ninguna venta extra. Un fallo de archivo impide iniciar la persistencia.

## Consultas y verificación

```python
from dataflow.database.connection import connect
from dataflow.database.repository import import_history
from dataflow.database.queries import totals, monthly_revenue

with connect() as conn:
    print(totals(conn))
    print(monthly_revenue(conn))
    print(import_history(conn, limit=5))
```

Las consultas SQL resumen todas las ventas almacenadas. Los rankings de productos devuelven diez filas por defecto. Las filas se insertan individualmente dentro de una transacción, por lo que la latencia puede crecer en servidores distantes.

Para probar sin preparar una base propia, indica `DATAFLOW_TEST_PG_BIN` como en el README y ejecuta `python -m pytest tests/integration`. Se requieren `initdb`, `pg_ctl`, `psql` y el servidor PostgreSQL, permisos sobre el directorio temporal y un puerto local libre. El servidor temporal usa bucle local, clave aleatoria y un esquema distinto por prueba de base de datos. La prueba de permisos de Compose crea también una base y un rol dentro del mismo clúster descartable. Se detiene al cerrar la sesión de pruebas y se elimina su directorio temporal. Las pruebas no usan la configuración de una base de desarrollo.


## Uso desde Flask

Usa la misma base dedicada y las cinco variables descritas arriba. No se requieren cambios de esquema para la web. Para una base nueva debe existir previamente una base vacía propiedad de la cuenta de desarrollo. El comando de inicialización de la primera sección crea ambas tablas en una sola transacción. No lo repitas sobre una instalación existente.

Si deseas poblar **esa base de desarrollo** con datos ficticios de forma persistente, ejecuta expresamente después de definir la contraseña:

```powershell
python -X utf8 -m dataflow data/sample/sales_demo.csv --save
python -X utf8 -m flask --app dataflow run --host 127.0.0.1 --port 5000
```

Para una base vacía, la referencia es 1.000 ventas, 2.350 unidades, $106.510.000 de ingresos y $106.510 de ticket medio. La opción temporal del README evita tener que preparar esta base.

Flask abre una conexión bajo demanda y la guarda en `g` durante la solicitud. Cada lectura del dashboard utiliza una instantánea coherente. El guardado reutiliza `save_import`. La conexión se cierra al terminar la solicitud, también si aparece un error. El historial conserva el nombre del archivo y los contadores, sin detalles individuales históricos. Los lotes sin registros válidos no se confirman desde la interfaz web.
