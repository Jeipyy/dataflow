# DataFlow con Docker Compose

Usa Docker con contenedores Linux y Compose v2. Ejecuta los comandos desde la raíz del repositorio. En Windows, espera a que el motor de Docker esté activo. La primera construcción descarga las imágenes y dependencias.

## Primer arranque

Con Python disponible, genera un archivo privado una sola vez. El script usa únicamente la biblioteca estándar. Si ya existe `.env`, el script se detiene y conserva el archivo. Revisa entonces las claves de [.env.example](../.env.example) y completa las que falten.

```powershell
python -m scripts.docker_env
docker compose config --quiet
docker compose up --build
```

Si solo tienes Docker, puedes sustituir la primera línea en PowerShell por este comando. El contenedor temporal ejecuta el mismo generador en la carpeta actual.

```powershell
docker run --rm --mount "type=bind,source=$($PWD.Path),target=/app" -w /app python:3.13-slim-bookworm python -B -m scripts.docker_env
```

Abre [el dashboard](http://127.0.0.1:8000/dashboard) cuando ambos servicios estén saludables. La base nueva estará vacía. Consulta el estado desde otra terminal con `docker compose ps`. Para usar otro puerto, configura `WEB_PORT` en `.env`.

## Cargar datos opcionales

```powershell
docker compose exec web python -m dataflow data/sample/sales_demo.csv --save
```

Con una base vacía se insertan 1.000 ventas por $106.510.000. Al repetir el comando, el historial registra un lote con 1.000 existentes y cero inserciones. También puedes importar [el ejemplo pequeño](../data/sample/sales_sample.csv) desde el navegador.

## Persistencia y permisos

- El [servicio web](../Dockerfile) ejecuta Gunicorn sin privilegios. Los dos procesos comparten la clave de sesión y el directorio de vistas previas del contenedor. Las vistas pendientes pueden perderse al recrearlo.
- Compose publica solo la web en la interfaz de bucle local. Dentro de la red de Compose, Flask conecta a `db:5432`. PostgreSQL 17 almacena las tablas en el volumen `pgdata` del proyecto.
- Con el volumen vacío, [init.sql](../docker/init.sql) crea la cuenta de aplicación e incluye [schema.sql](../sql/schema.sql) en una transacción. El chequeo TCP espera al servidor definitivo y la comprobación web consulta el dashboard.
- `POSTGRES_PASSWORD` es exclusiva del administrador de la base. `DB_PASSWORD` pertenece a la aplicación. `SECRET_KEY` firma sesiones y formularios. Conserva las tres en privado. Variables ya definidas en tu terminal pueden prevalecer sobre `.env`. Evita compartir la salida de `docker compose config` sin `--quiet`.
- La cuenta de aplicación puede consultar e insertar, actualizar los contadores y el estado del lote y bloquear una venta para comparar duplicados. Para `FOR SHARE` se concede UPDATE únicamente sobre la columna de identidad de ventas. No se permite modificar cantidades ni borrar filas.

## Detener y volver a abrir

```powershell
docker compose down
docker compose up -d --wait
```

Usa el mismo nombre de proyecto y conserva el volumen. Evita la opción que borra volúmenes. Si cambias las claves del archivo después de inicializar la base, PostgreSQL seguirá esperando sus credenciales originales. Recupera la configuración que corresponde al volumen. Para una demo independiente puedes usar otro nombre con `docker compose -p dataflow-demo up --build` y un puerto libre. Mantén el mismo `-p` para los comandos posteriores.

Si el inicio falla, revisa `docker compose ps -a` y los registros locales con `docker compose logs --tail 50 web db`. No publiques los registros sin revisar su contenido. Los cambios futuros de esquema sobre volúmenes existentes requieren una migración explícita.
