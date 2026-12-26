# Cambios de DataFlow

## Unreleased

### Demostración estática interactiva

- Construcción reproducible con el ETL de DataFlow y los tres CSV ficticios.
- Dashboard con filtros, explorador de ventas y exportación en el navegador.
- Vista previa de incidencias, confirmación simulada e historial de sesión restablecible.
- Pruebas de equivalencia con PostgreSQL y construcción automática del artefacto. El despliegue en Pages requiere autorización manual desde `main`.

### 1.0.0 · Candidata a publicación

Primera versión propuesta para uso local. Pendiente de revisión y publicación.

#### Funcionalidades

- Procesamiento de ventas en CLP por terminal o web, con validación de archivos CSV, transformación con Pandas e indicadores por mes, producto y categoría.
- Importación transaccional en PostgreSQL con detección de duplicados y conflictos, sin sobrescribir ventas guardadas.
- Vista previa de filas e incidencias, confirmación, cancelación e historial de importaciones.
- Dashboard con gráficos interactivos, temas claro y oscuro y filtros por fecha y categoría.
- Explorador de ventas con búsqueda, ordenamiento, paginación y exportación de todas las coincidencias.
- [Demostración guiada](docs/demo.md) con datos ficticios y PostgreSQL temporal. Alternativa persistente con [Docker Compose](docs/docker.md) y Gunicorn.

#### Calidad y correcciones

- Pruebas con PostgreSQL aislado, cobertura de Python y revisión de código con Ruff.
- Integración continua en GitHub Actions para la rama principal, desarrollo, correcciones, lanzamientos y solicitudes de integración hacia `main`. Verificación de recursos estáticos, persistencia y reimportación en Compose.
- Ajuste de textos extensos en tablas y de los intervalos de fechas en pantallas pequeñas.
- Enlace de configuración de PostgreSQL actualizado para consultar la documentación de la rama principal.

#### Seguridad

- Protección CSRF, expiración de vistas previas y confirmaciones de un solo uso vinculadas a la sesión.
- Consultas parametrizadas, ordenamiento restringido y protección de campos de texto contra fórmulas al exportar.
- Respuestas dinámicas sin almacenamiento en caché y archivos temporales privados.
- Configuración de Compose con credenciales generadas localmente, cuenta de base de datos con permisos limitados y servicio web publicado en la interfaz de bucle local.
