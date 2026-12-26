# Arquitectura web de DataFlow

La aplicación es un monolito modular. La terminal y Flask comparten la misma función de procesamiento y el mismo repositorio. Las rutas viven en cuatro Blueprints.

| Módulo | Responsabilidad |
|---|---|
| `dataflow/__init__.py` y `config.py` | Construir la aplicación con `create_app()`, registrar CSRF, filtros de presentación, rutas y configuración de pruebas. |
| `web/__init__.py` | Páginas informativas, descarga, salud del proceso, formato CLP y conexión bajo demanda. |
| `web/dashboard.py` | Resumen, rankings, agrupaciones mensuales y últimas cargas. |
| `web/filters.py` y `web/browse.py` | Interpretar filtros, validar páginas y ordenar resultados de ventas e historial. |
| `web/uploads.py` | Recepción, vista previa, cancelación, confirmación y comprobante. |
| `web/export.py` | Generación de CSV por lotes y protección de textos para hojas de cálculo. |
| `web/errors.py` | Mensajes públicos en español y registro del tipo de fallo y ruta lógica. |
| `database/queries.py` y `repository.py` | Filtros y agregaciones SQL, paginación, transacción y prevención de duplicados. |

## Configuración local de Flask

| Variable | Uso |
|---|---|
| `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` | Conexión exclusiva de DataFlow. |
| `SECRET_KEY` | Firma de sesión y CSRF. Si falta, se genera una clave aleatoria por proceso y reiniciar invalida las sesiones. |
| `MAX_CONTENT_LENGTH` | Tamaño HTTP en bytes. Por defecto 6 MiB para admitir un archivo de hasta 5 MiB y el envoltorio multipart. |
| `DATAFLOW_UPLOAD_DIR` | Directorio privado dedicado fuera de los archivos públicos. Predeterminado en el área temporal del sistema. |
| `UPLOAD_TTL` | Vida de la vista previa en segundos, 1800 por defecto. Limpieza al acceder a las rutas de carga. |

Define las variables en la terminal para la ejecución manual. El generador de Compose crea un archivo privado para los contenedores. El programa Python no lee ese archivo por sí mismo.

## Contrato HTTP

| Método y ruta | Comportamiento |
|---|---|
| GET / | Redirige al dashboard. |
| GET /dashboard | Admite `start`, `end` y `category`. El historial reciente siempre es global. |
| GET /sales | Mismos filtros más búsqueda literal `q` en ID y producto, `page`, `size` (10, 20 o 50) y `sort` (date_asc, date_desc, amount_asc o amount_desc). |
| GET /imports | Historial paginado, con conflictos internos y contra la base por separado. |
| GET /sales/export.csv | Descarga todas las coincidencias del filtro y orden aplicados en Ventas. |
| GET /upload | Formulario con token CSRF. |
| POST /upload | Archivo multipart en `file`. Ejecuta el ETL, muestra diez ventas y hasta cien incidencias. |
| POST /upload/cancel | Consume la vista previa y elimina su archivo. |
| POST /upload/confirm | Consume la vista previa, verifica la huella, repite el ETL y guarda las ventas aceptadas en una transacción. |
| GET /upload/result | Comprobante de la última confirmación de esta sesión tras la redirección 303. |
| GET /about y /sample | Guía de formato y descarga del CSV de referencia. |
| GET /health | Estado del proceso Flask. No abre una conexión ni comprueba PostgreSQL. |

Los filtros de fecha son inclusivos. Las consultas de cada pantalla de análisis se ejecutan bajo una instantánea de lectura repetible. Los filtros usan parámetros SQL y el orden se elige de una lista cerrada. PostgreSQL calcula ingresos y promedios con tipos numéricos. Jinja serializa las series con `tojson`. Chart.js solo convierte a números los valores que necesita para dibujar. Los importes exactos se envían como texto. Los meses sin ventas se omiten.

Los recursos estáticos residen en el mismo origen. La política CSP limita scripts, fuentes y estilos a ese origen y bloquea objetos, marcos externos sobre la aplicación y cambios de URL base. La navegación y los formularios se generan en el servidor. Los controles de tema y los gráficos se activan con JavaScript.

## Ciclo de una carga

La sesión firmada contiene un identificador aleatorio, nombre de presentación, huella del contenido y datos de control. Nunca contiene registros completos. Las cookies de Flask son legibles por el navegador, por lo que los nombres de archivo deben evitar datos privados. Una nueva vista previa válida reemplaza a la anterior.

El servidor crea el archivo con nombre aleatorio y apertura exclusiva, fuera del directorio estático. La confirmación y la cancelación reclaman el archivo con la creación exclusiva de un marcador temporal de reserva. Una segunda solicitud con la misma cookie ya no encuentra el original. Tras confirmar, incluso con fallo de conexión, se elimina el temporal. Para reintentar, vuelve a cargar el CSV. Los abandonados se eliminan al recibir la siguiente solicitud a las rutas de importación después del vencimiento. No hay un proceso de limpieza en segundo plano.

La respuesta 400 indica un problema de formulario, CSRF, filtro o archivo. La 410 indica una vista previa vencida, ajena, utilizada o inexistente. La 413 indica exceso de tamaño. Una carga sin ventas válidas responde 422 sin botón para guardar. Los fallos de configuración o PostgreSQL responden 503, una ruta desconocida 404 y los errores internos 500. Una base vacía válida devuelve 200.

## Alcance operativo

Flask sirve las páginas directamente en desarrollo. En [Compose](docker.md), Gunicorn carga la misma fábrica de aplicación. Los procesos del contenedor comparten la clave y la carpeta de vistas previas. El directorio debe ser privado y escribible. Los archivos nuevos solicitan permisos 0600 en sistemas POSIX. En Windows rigen los permisos de la carpeta.

Las respuestas dinámicas indican `no-store` y la política de referencia evita enviar la URL con filtros al abrir enlaces. La cookie usa HttpOnly y SameSite=Lax. El uso local por HTTP requiere que la cookie pueda viajar sin TLS. Las rutas POST verifican CSRF. Se admiten hasta ocho partes por formulario y un archivo. El tamaño del cuerpo y el tiempo de vida deben ser enteros positivos.

El registro de errores de aplicación evita volcar excepciones de base de datos. Los registros de acceso del servidor de desarrollo pueden contener parámetros de búsqueda. Utiliza datos ficticios y evita compartir registros sin revisarlos.

Solo para uso local bajo una cuenta de confianza, sin autenticación ni separación por usuarios de los datos persistentes. No habilites depuración ni expongas el servidor de desarrollo a redes externas. No hay migraciones nuevas. Las pruebas usan servidores temporales exclusivos. Para más detalles consulta [PostgreSQL](database.md).

## Descarga de ventas

`GET /sales/export.csv` aplica los filtros y el orden de Ventas a todas las páginas.
El cursor del servidor lee lotes de 500 filas. El archivo temporal pasa a disco
al superar 1 MiB y se cierra al terminar la respuesta. UTF-8, comas, CRLF,
seis columnas del contrato original entre comillas dobles y fechas ISO.
Para evitar fórmulas, solo en la descarga se antepone un apóstrofo a ID,
producto o categoría si comienzan con signos de fórmula (=, +, -, @ o sus
variantes de ancho completo), caracteres de control o de formato, incluso
tras espacios. Si se reimporta el CSV, ese apóstrofo forma parte del texto.
