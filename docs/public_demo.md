# Demo interactiva de DataFlow

Esta modalidad permite recorrer la interfaz y entender el procesamiento de ventas con tres archivos ficticios. Una vez construido el sitio, el visitante solo necesita un navegador moderno con JavaScript. La [aplicación local](../README.md#instalación-manual) sigue siendo la opción para procesar archivos propios y conservar resultados.

## Construcción y prueba local

Desde la raíz del repositorio, usa el entorno de [instalación manual](../README.md#instalación-manual). Para construir basta con las dependencias de `requirements.txt`. La verificación Python usa `requirements-dev.txt`.

### PowerShell

```powershell
.\.venv\Scripts\python.exe -m scripts.build_public_demo
.\.venv\Scripts\python.exe -m http.server 8000 --bind 127.0.0.1 --directory dist
```

### Linux

```bash
.venv/bin/python -m scripts.build_public_demo
.venv/bin/python -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Abre [la demo local](http://127.0.0.1:8000/dataflow/). Usa Ctrl+C para detener el servidor. Si Docker ya ocupa el puerto 8000, cambia el puerto en el comando y en el enlace. Sirve solo la carpeta generada en la interfaz local.

## Cómo funciona

1. [El generador](../scripts/build_public_demo.py) ejecuta [el ETL de Python](../dataflow/etl/pipeline.py) sobre los tres CSV de [data/sample](../data/sample/). Prepara una sola copia de los resultados en `examples.json`, con fechas ISO, importes enteros en CLP, rankings, ventas aceptadas e incidencias por línea.
2. Jinja genera `index.html` desde [las plantillas de la demo](../demo/templates/). Comparte iconos, estilos, navegación, tema y dibujo de gráficos con Flask. El generador copia solo los recursos enumerados en el código, incluidos Chart.js, Inter y sus licencias. Normaliza los finales de línea de texto a LF.
3. [El navegador](../demo/static/app.js) descarga el JSON una vez por carga de página. Las rutas `#dashboard`, `#sales`, `#upload`, `#imports` y `#about` apuntan al mismo documento. JavaScript calcula los resultados sobre las ventas seleccionadas. Las fechas son inclusivas y los períodos rápidos terminan en la última venta del conjunto completo. Los totales monetarios usan enteros de precisión arbitraria y el ticket se redondea a centésimas.
4. En **Probar importación**, las filas inválidas, los duplicados y los conflictos del archivo ya fueron clasificados por Python. Al confirmar, [la sesión](../demo/static/session.js) compara el ID exacto y los cinco campos restantes con las ventas en memoria. Agrega las nuevas, conserva las existentes y omite los conflictos. El historial identifica la carga inicial y cada confirmación sin inventar marcas de tiempo.

La demo parte de 1.000 ventas. Cada pestaña conserva sus propios cambios hasta recargar o elegir **Historial → Restablecer demo**. Solo el tema se guarda en `localStorage`. La búsqueda y la exportación se ejecutan en el navegador. La interfaz admite únicamente los ejemplos incluidos. En la versión completa Flask recibe los archivos y PostgreSQL realiza consultas y transacciones.

## Verificación

Después de generar la demo ejecuta estas pruebas con el entorno virtual activo. Las pruebas JavaScript usan el módulo integrado de Node.js 24, sin instalar paquetes de npm. Node solo interviene en pruebas.

```shell
python -m pytest -q tests/test_public_demo.py
node --test tests/demo/analytics.test.mjs tests/demo/sales.test.mjs tests/demo/session.test.mjs
```

Para la comparación SQL, sigue la [configuración de PostgreSQL temporal](../README.md#pruebas-y-calidad) y ejecuta `python -m pytest -q -ra tests/integration/test_public_demo_sql.py`. Comprueba que el caso se ejecute. Si falta la variable de binarios de PostgreSQL, Pytest lo omite.

| Recorrido | Ventas | Unidades | Ingresos CLP |
| --- | ---: | ---: | ---: |
| Abrir el dashboard | 1.000 | 2.350 | $106.510.000 |
| Seleccionar Monitores | 147 | 185 | $31.250.000 |
| Mantener Monitores y elegir del 1 al 28 de febrero de 2026 | 3 | 5 | $750.000 |
| Limpiar y elegir los últimos 30 días | 124 | 298 | $13.725.000 |
| Limpiar y confirmar una vez el archivo con incidencias | 1.003 | 2.354 | $106.623.000 |

- En Ventas, busca un producto, cambia el orden y exporta desde la segunda página. El CSV debe incluir todas las coincidencias, con las seis columnas de entrada. Los campos que podrían activar fórmulas se protegen con un apóstrofo.
- En Probar importación, revisa las 12 filas del archivo con incidencias. Hay 3 válidas, 6 inválidas, 2 duplicados y 1 conflicto. Puede haber varios errores por fila. Cancela antes de confirmar y verifica que el historial se mantenga igual. Confirma dos veces y comprueba que el segundo intento agregue cero ventas.
- Prueba el menú móvil, los temas, la tecla Escape, el foco del teclado y las tablas con desplazamiento. Recarga [Ventas](http://127.0.0.1:8000/dataflow/#sales) y revisa que no haya errores ni recursos ausentes en el navegador.

## Actualización de ejemplos

Usa solo datos ficticios revisados. Para reproducir el archivo grande consulta [el generador del dataset](../scripts/generate_demo_data.py). Si cambia un ejemplo, revisa primero los resultados con `python -m dataflow data/sample/sales_demo.csv` o la ruta correspondiente. Ajusta las referencias de prueba y la guía cuando cambien los resultados aprobados. Vuelve a construir y ejecutar las verificaciones. Versiona las fuentes. La carpeta `dist/` queda fuera de Git.

## GitHub Actions y publicación

[Public demo](../.github/workflows/pages.yml) se ejecuta al publicar cambios en `feature/public-web-demo` o `main`, en solicitudes hacia `main` y bajo demanda. El trabajo `build` solo tiene lectura del repositorio. Genera la demo, ejecuta las pruebas estáticas y de JavaScript, compara el resultado con una segunda generación y prepara solo `dist/dataflow/` como artefacto de Pages durante un día. Puede funcionar mientras Pages está deshabilitado. El [CI habitual](../.github/workflows/ci.yml) sigue verificando Python, PostgreSQL y Compose por separado.

Después de revisar e integrar los cambios y autorizar el despliegue, el responsable del repositorio puede seguir estos pasos.

1. Comprueba que CI y Public demo estén en verde para el commit de `main` elegido.
2. En **Settings → Pages → Build and deployment → Source**, elige **GitHub Actions**. Revisa en **Settings → Environments → github-pages** las reglas de despliegue y limita las ramas a `main`. Si se requiere aprobación del entorno, complétala en GitHub.
3. En **Actions → Public demo → Run workflow**, elige `main`, marca la opción de publicación (`deploy`) y ejecuta. Sin marcarla, solo se construye el sitio. El trabajo `deploy` requiere esa ejecución manual desde `main` y el éxito de `build`. Solo ese trabajo tiene permisos de escritura para Pages y para solicitar el token de identidad temporal.
4. Verifica la dirección indicada por el entorno. La ruta prevista es `/dataflow/` en el dominio de Pages del propietario. Repite los recorridos desde la URL real antes de agregar el enlace al README. Para futuras versiones, repite la verificación del commit y el despacho manual.

Consulta la [guía oficial de workflows de GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages).

## Diagnóstico y límites

- Si faltan scripts o datos, comprueba que sirves `dist` y entras en `/dataflow/` con la barra final. Abrir el archivo con `file://` puede impedir la lectura de módulos y JSON. Usa enlaces relativos para los recursos y fragmentos para la navegación.
- Si el generador encuentra un archivo inesperado en la salida, detiene la construcción. Inspecciona esa carpeta y conserva cualquier archivo ajeno antes de volver a construir en un destino limpio.
- Todos los archivos del artefacto serán públicos al desplegar. Nunca agregues credenciales, CSV personales ni carpetas completas al conjunto de recursos permitidos.
- La demo está pensada para los tres ejemplos pequeños, sin cuentas ni almacenamiento compartido. Para probar concurrencia, archivos nuevos o persistencia usa [la demostración local con PostgreSQL](demo.md).
