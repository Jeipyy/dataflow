# Cambios de DataFlow

## Unreleased

### Procesamiento y persistencia

- Lectura, validación y transformación de archivos CSV de ventas con Pandas y cálculo de indicadores en CLP.
- Detección de duplicados y conflictos por identificador. Importación transaccional en PostgreSQL desde la CLI o la web.
- Tres datasets ficticios y un generador reproducible para la demostración.

### Aplicación local

- Vista previa de un solo uso, confirmación y cancelación con protección CSRF.
- Dashboard filtrable, temas claro y oscuro, gráficos locales, historial y explorador de ventas paginado.
- Descarga de todas las ventas filtradas con protección de campos de texto para hojas de cálculo.
- Ajustes de legibilidad de tablas largas y fechas en móvil. Respuestas dinámicas sin almacenamiento en caché y validación de límites de carga.

### Ejecución y calidad

- Demostración con PostgreSQL temporal y alternativa persistente mediante Docker Compose, Gunicorn y una cuenta de aplicación con permisos restringidos.
- Pytest con cobertura, Ruff y comprobaciones de integración y persistencia en GitHub Actions.
- Documentación de instalación, arquitectura, uso y recorrido de la venta S001.
