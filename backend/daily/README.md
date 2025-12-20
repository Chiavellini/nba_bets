# NBA Daily Predictions

Sistema de predicciones diarias para partidos de NBA usando clustering de equipos.

## Descripción

Este módulo utiliza el modelo de clustering entrenado en `/backend/models` para:
1. Clasificar equipos de la temporada actual en arquetipos (Elite Offense, High Tempo, Balanced, etc.)
2. Predecir puntos por equipo en matchups basado en promedios históricos de cada cluster
3. Generar predicciones de spread y total de puntos

## Requisitos Previos

1. **Modelo entrenado**: Debe existir `backend/models/nba_predictor.pkl`
   - Si no existe, entrenar primero: `(cd "$(git rev-parse --show-toplevel)" && docker-compose -f backend/models/docker-compose.yml up --build)`

2. **Datos de entrada** en `backend/daily/data/`:
   - `nba_team_stats_2025-26.csv`: Estadísticas actuales de equipos
   - `sportsbook_*.csv`: Partidos próximos desde sportsbook

## Uso

### Generar Predicciones

Desde cualquier ubicación en el repositorio:

```bash
(cd "$(git rev-parse --show-toplevel)" && docker-compose -f backend/daily/docker-compose.yml up --build)
```

### Salidas

Las predicciones se guardan en `backend/odds/`:

1. **predictions_YYYYMMDD_HHMMSS.csv**: Predicciones de todos los partidos
   - Incluye: event_id, teams, archetypes, predicted points, spread, total

2. **nba_predictor_current_clusters.csv**: Clasificación de todos los equipos actuales
   - Incluye: team_name, cluster, archetype, avg_pts, win%

**Importante**: Cada ejecución borra archivos anteriores en `backend/odds/` y crea nuevos.

## Estructura de Predicciones

Cada predicción incluye:
- **Equipos**: Home/Away teams
- **Arquetipos**: Clasificación de cada equipo (Elite Offense, High Tempo, etc.)
- **Puntos predichos**: Basado en promedio del cluster + 2.5 puntos de home advantage
- **Spread**: Diferencia esperada (home - away)
- **Total**: Suma de puntos predichos

## Arquetipos de Equipos

El modelo identifica 10 tipos de equipos:

- **Elite Offense** (Cluster 4): ~113.6 pts, 71.9% win rate
- **High Tempo** (Clusters 1,3,7): ~113-115 pts, ritmo rápido
- **Balanced** (Clusters 0,5): ~106-110 pts, equilibrados
- **Defensive Grinder** (Clusters 8,9): ~101-102 pts, enfocados en defensa
- **Rebuilding** (Clusters 2,6): ~102-110 pts, equipos en reconstrucción

## Notas

- El modelo se entrena **una sola vez** con datos históricos (2014-2024)
- Las predicciones se regeneran cada vez que se ejecuta el script
- Los archivos anteriores en `/odds` se eliminan automáticamente
