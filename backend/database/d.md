## one liner para crear db en sql usando docker (importantisimo, cambiar env a tus credenciales!!!)

# si la image no se ha construido

cd /Users/bernardodelrio/Desktop/nba_bets/backend/database && docker-compose down -v && docker-compose up --build

# ya que la image esta construida

cd backend/database && docker-compose down -v && docker-compose up
