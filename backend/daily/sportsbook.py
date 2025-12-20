import requests
import csv
import os
from datetime import datetime, timezone, timedelta
import pytz


# An api key is emailed to you when you sign up to a plan
# Get a free API key at https://api.the-odds-api.com/
API_KEY = 'ccdd229be114e19bc7f0deb142782f31'

# use the sport_key directly
SPORT = 'basketball_nba'
# Common sport keys: 'basketball_nba', 'basketball_ncaab', 'americanfootball_nfl', 'icehockey_nhl', 'baseball_mlb'

REGIONS = 'us'  # uk | us | eu | au. Multiple can be specified if comma delimited

# h2h | spreads | totals. Multiple can be specified if comma delimited
MARKETS = 'h2h,spreads,totals'

ODDS_FORMAT = 'decimal'  # decimal | american
DATE_FORMAT = 'iso'      # iso | unix


# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
#
# Get a list of live & upcoming NBA games with odds
#
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

odds_response = requests.get(
    f'https://api.the-odds-api.com/v4/sports/{SPORT}/odds',
    params={
        'api_key': API_KEY,
        'regions': REGIONS,
        'markets': MARKETS,
        'oddsFormat': ODDS_FORMAT,
        'dateFormat': DATE_FORMAT,
    }
)

if odds_response.status_code != 200:
    print(
        f'Failed to get odds: status_code {odds_response.status_code}, response body {odds_response.text}'
    )

else:
    odds_json = odds_response.json()
    print(f'Total events from API: {len(odds_json)}')

    # Filter games to only include those happening today
    # Use US/Eastern timezone (NBA's primary timezone) for date comparison
    # This ensures we get all games that are "today" in the NBA's context
    eastern = pytz.timezone('US/Eastern')
    now_eastern = datetime.now(eastern)
    today_eastern = now_eastern.date()  # Today's date in Eastern time
    
    filtered_events = []
    skipped_events = []
    
    for event in odds_json:
        commence_time_str = event.get('commence_time', '')
        if commence_time_str:
            # Parse the commence_time (it's in UTC/ISO format)
            commence_time_utc = datetime.fromisoformat(
                commence_time_str.replace('Z', '+00:00')
            )
            # Convert to Eastern timezone to get the date
            commence_time_eastern = commence_time_utc.astimezone(eastern)
            commence_date_eastern = commence_time_eastern.date()
            
            # Compare dates in Eastern time to see if it's today
            if commence_date_eastern == today_eastern:
                filtered_events.append(event)
            else:
                # Debug: track skipped events
                home = event.get('home_team', 'Unknown')
                away = event.get('away_team', 'Unknown')
                skipped_events.append({
                    'teams': f'{away} @ {home}',
                    'commence_time': commence_time_str,
                    'date_eastern': str(commence_date_eastern),
                    'time_eastern': commence_time_eastern.strftime('%H:%M:%S %Z')
                })

    odds_json = filtered_events
    print(f'Games today (Eastern {today_eastern}): {len(odds_json)}')
    
    # Debug output if events were skipped
    if skipped_events:
        print(f'\n⚠️  DEBUG: {len(skipped_events)} events skipped (not today in Eastern time):')
        for evt in skipped_events[:5]:
            print(f'   - {evt["teams"]} on {evt["date_eastern"]} at {evt["time_eastern"]}')
        if len(skipped_events) > 5:
            print(f'   ... and {len(skipped_events) - 5} more')

    # Check the usage quota
    print('Remaining requests', odds_response.headers.get('x-requests-remaining'))
    print('Used requests', odds_response.headers.get('x-requests-used'))

    # Export to CSV
    script_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(script_dir, 'data')
    os.makedirs(data_dir, exist_ok=True)

    csv_filename = f'sportsbook_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    csv_path = os.path.join(data_dir, csv_filename)

    with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
        fieldnames = [
            'event_id', 'sport_title', 'home_team', 'away_team', 'commence_time',
            'bookmaker_key', 'bookmaker_title', 'market_key', 'outcome_name', 'price'
        ]
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()

        for event in odds_json:
            event_id = event.get('id', '')
            sport_title = event.get('sport_title', '')
            home_team = event.get('home_team', '')
            away_team = event.get('away_team', '')
            commence_time = event.get('commence_time', '')

            for bookmaker in event.get('bookmakers', []):
                bookmaker_key = bookmaker.get('key', '')
                bookmaker_title = bookmaker.get('title', '')

                for market in bookmaker.get('markets', []):
                    market_key = market.get('key', '')

                    for outcome in market.get('outcomes', []):
                        outcome_name = outcome.get('name', '')
                        price = outcome.get('price', '')

                        writer.writerow({
                            'event_id': event_id,
                            'sport_title': sport_title,
                            'home_team': home_team,
                            'away_team': away_team,
                            'commence_time': commence_time,
                            'bookmaker_key': bookmaker_key,
                            'bookmaker_title': bookmaker_title,
                            'market_key': market_key,
                            'outcome_name': outcome_name,
                            'price': price
                        })

    print(f'\nData exported to {csv_path}')
