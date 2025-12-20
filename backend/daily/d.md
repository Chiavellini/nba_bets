# Docker para conseguir datos de daily (este proceso se debe hacer diario):

## Oneliner para ejecutar por primera vez:

```bash
cd /Users/bernardodelrio/Desktop/nba_bets && mkdir -p backend/daily/data && docker build -q -t nba-daily:latest -f backend/daily/Dockerfile backend/ > /dev/null && docker run --rm -v $(pwd)/backend/daily/data:/app/backend/daily/data nba-daily:latest
```

## Oneliner para ejecutar ya que se ejecuto una vez (la imagen ya está construida):

```bash
cd /Users/bernardodelrio/Desktop/nba_bets && mkdir -p backend/daily/data && docker run --rm -v $(pwd)/backend/daily/data:/app/backend/daily/data nba-daily:latest
```

## Si necesitas reconstruir la imagen primero:

```bash
cd /Users/bernardodelrio/Desktop/nba_bets && docker build -t nba-daily:latest -f backend/daily/Dockerfile backend/
```

```

```
