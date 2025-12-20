# Daily – Docker para conseguir datos diarios de NBA

Este módulo ejecuta un contenedor Docker que obtiene datos diarios de la NBA y
genera archivos CSV listos para análisis y modelos de apuestas.

El contenedor corre scripts en Python que:
- Descargan estadísticas de equipos NBA
- Filtran eventos del día actual
- Consultan cuotas de distintas casas de apuestas
- Exportan los resultados a archivos CSV

---

## Salida de datos

Los archivos generados se guardan en:

backend/daily/data/

Ejemplos de archivos:
- `nba_team_stats_YYYY-YY.csv`
- `sportsbook_YYYYMMDD_HHMMSS.csv`

Cada ejecución agrega nuevos archivos, permitiendo acumular histórico diario.

---

## Ejecutar por primera vez (build + run)

Desde la raíz del repositorio:

```bash
mkdir -p backend/daily/data
docker build -t nba-daily:latest -f backend/daily/Dockerfile .
docker run --rm \
  -v $(pwd)/backend/daily/data:/app/backend/daily/data \
  nba-daily:latest

