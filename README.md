# 🏀 NBA Bets

Sistema de predicción de apuestas NBA basado en clustering de equipos.

## Pipeline

1. **Daily** → Obtiene odds y estadísticas de equipos del día
2. **Database** → Base de datos con historial de partidos
3. **Models** → Entrena modelo de clustering y genera predicciones
4. **Graphics** → Genera gráficas de recomendaciones

---

## Cómo Correr

### 1. Configurar `.env`

Crear `backend/.env`:

```env
DB_HOST=localhost
DB_PORT=5433
DB_NAME=nba_bets
DB_USER=postgres
DB_PASSWORD=postgres
N_CLUSTERS=5
RANDOM_STATE=42
```

### 2. Levantar Base de Datos

```bash
cd backend/database
docker-compose up -d
python3 setup.py
```

### 3. Obtener Datos Diarios

```bash
cd backend/daily
docker-compose up
```

### 4. Entrenar Modelo / Generar Predicciones

```bash
cd backend/models
docker-compose up --build
```

### 5. Generar Gráficas

```bash
cd backend/graphics
python3 betting_value_analysis.py
```

---

## Outputs

- `backend/daily/data/` → CSVs de odds y stats
- `backend/odds/` → Predicciones
- `backend/graphics/` → Gráficas de recomendaciones
