# Recorrido de DataFlow en cuatro minutos

Usa los datos ficticios del repositorio. Las cifras siguientes corresponden a una sesión nueva, sin cargas previas adicionales.

## 1. Abrir la demo

Con el [entorno virtual preparado](../README.md#instalación-manual) y PostgreSQL instalado, ejecuta desde la raíz del proyecto en PowerShell. Ajusta la ruta a los binarios de tu instalación.

```powershell
python -X utf8 -m scripts.demo --pg-bin "C:\Program Files\PostgreSQL\18\bin"
```

Abre [el dashboard temporal](http://127.0.0.1:5001/dashboard). Si prefieres [Docker Compose](docker.md), usa una base nueva, carga una vez `sales_demo.csv` como indica la guía y visita [el puerto 8000](http://127.0.0.1:8000/dashboard). Docker conserva los datos al detenerse.

## 2. Leer los indicadores

La demo comienza con **1.000 ventas**, **2.350 unidades** y **$106.510.000 CLP** de ingresos. El ticket promedio de **$106.510** divide los ingresos por las ventas. Una venta puede incluir varias unidades.

Pasa el puntero por el gráfico mensual o abre **Ver datos mensuales**. Compara el ranking de unidades con el de ingresos. El producto más vendido es Mouse Inalámbrico, con 561 unidades. El SSD 1TB lidera los ingresos con $22.685.000.

## 3. Filtrar y comprobar un período

Elige **Monitores** y pulsa **Aplicar filtros**. Verás 147 ventas por $31.250.000. Mantén la categoría y selecciona del 1 al 28 de febrero de 2026. Al aplicar el filtro aparecerán tres ventas, cinco unidades y $750.000.

Pulsa **Limpiar**, selecciona **Últimos 30 días** y aplica. El intervalo termina en la última venta del archivo, el 31 de diciembre de 2026. Incluye 124 ventas por $13.725.000.

## 4. Explorar y exportar ventas

En **Ventas**, busca `Monitor`, selecciona diez filas por página y aplica los filtros. Pulsa **Importe** para ordenar y avanza a la segunda página. **Exportar CSV** descarga las 147 coincidencias en `dataflow-ventas.csv`. Ábrelo en UTF-8 con comas como separador. Para conservar ceros iniciales, importa la columna de identificadores como texto.

## 5. Revisar un archivo con errores

En **Importar CSV**, selecciona [sales_invalid.csv](../data/sample/sales_invalid.csv) desde la carpeta `data/sample` y pulsa **Procesar archivo**. Sus 12 registros se distribuyen en 3 válidos, 6 inválidos, 2 duplicados y 1 conflicto.

La tabla muestra 11 incidencias. Una fila puede tener varios errores, como el registro 6. Un duplicado repite una venta ya aceptada. Un conflicto reutiliza su identificador con datos diferentes.

Prueba **Cancelar**. La base conserva las 1.000 ventas. Procesa de nuevo el mismo archivo y pulsa **Confirmar importación** una vez.

## 6. Consultar el resultado y salir

En **Historial**, abre el nombre del archivo. El lote se muestra como parcial, con tres ventas insertadas. Vuelve al dashboard sin filtros para comparar.

| Momento | Ventas | Unidades | Ingresos CLP |
|---|---:|---:|---:|
| Inicio o después de cancelar | 1.000 | 2.350 | $106.510.000 |
| Tras confirmar el archivo mixto | 1.003 | 2.354 | $106.623.000 |

Detén la demo temporal con **Ctrl+C** en la terminal. En un cierre normal se descarta su base. Si usaste Compose, ejecuta `docker compose down` para detener los servicios conservando el volumen.
