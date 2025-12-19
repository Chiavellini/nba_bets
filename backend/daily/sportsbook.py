import requests
import csv
import os
from datetime import datetime, timezone, timedelta


# An api key is emailed to you when you sign up to a plan
# Get a free API key at https://api.the-odds-api.com/
API_KEY = 'ccdd229be114e19bc7f0deb142782f31'

# use the sport_key from the /sports endpoint below, or use 'upcoming' to see the next 8 games across all sports
SPORT = 'basketball_nba'
# Common sport keys: 'basketball_nba', 'basketball_ncaab', 'americanfootball_nfl', 'icehockey_nhl', 'baseball_mlb'

REGIONS = 'us'  # uk | us | eu | au. Multiple can be specified if comma delimited

# h2h | spreads | totals. Multiple can be specified if comma delimited
MARKETS = 'h2h,spreads,totals'

ODDS_FORMAT = 'decimal'  # decimal | american

DATE_FORMAT = 'iso'  # iso | unix

# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
#
# First get a list of in-season sports
#   The sport 'key' from the response can be used to get odds in the next request
#
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

sports_response = requests.get(
    'https://api.the-odds-api.com/v4/sports',
    params={
        'api_key': API_KEY
    }
)

nba_sport = None  # Initialize NBA sport key

if sports_response.status_code != 200:
    print(
        f'Failed to get sports: status_code {sports_response.status_code}, response body {sports_response.text}')

else:
    sports_data = sports_response.json()
    print('List of in season sports:', sports_data)

    # Find NBA sport key programmatically (optional - can also use 'basketball_nba' directly)
    for sport in sports_data:
        if 'nba' in sport.get('key', '').lower() or 'nba' in sport.get('title', '').lower():
            nba_sport = sport.get('key')
            print(f"Found NBA sport key: {nba_sport} ({sport.get('title')})")
            break


# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
#
# Now get a list of live & upcoming games for the sport you want, along with odds for different bookmakers
# This will deduct from the usage quota
# The usage quota cost = [number of markets specified] x [number of regions specified]
# For examples of usage quota costs, see https://the-odds-api.com/liveapi/guides/v4/#usage-quota-costs
#
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

# Use found NBA sport key if available, otherwise use SPORT variable
sport_key = nba_sport if nba_sport else SPORT

odds_response = requests.get(
    f'https://api.the-odds-api.com/v4/sports/{sport_key}/odds',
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
        f'Failed to get odds: status_code {odds_response.status_code}, response body {odds_response.text}')

else:
    odds_json = odds_response.json()

    # Filter games to only include those happening today
    now_local = datetime.now().astimezone()
    today_start = now_local.replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)

    filtered_events = []
    for event in odds_json:
        commence_time_str = event.get('commence_time', '')
        if commence_time_str:
            # Parse ISO format datetime
            commence_time = datetime.fromisoformat(
                commence_time_str.replace('Z', '+00:00'))
            # Convert to local time for comparison
            commence_time_local = commence_time.astimezone()

            # Check if game starts today
            if today_start <= commence_time_local < today_end:
                filtered_events.append(event)

    odds_json = filtered_events
    print(
        f'Number of events today ({today_start.strftime("%Y-%m-%d")}):', len(odds_json))
    print(odds_json)

    # Check the usage quota
    print('Remaining requests', odds_response.headers['x-requests-remaining'])
    print('Used requests', odds_response.headers['x-requests-used'])

    # Export to CSV
    # Save to daily/data/ directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(script_dir)
    data_dir = os.path.join(parent_dir, 'data')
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

            # Iterate through bookmakers
            for bookmaker in event.get('bookmakers', []):
                bookmaker_key = bookmaker.get('key', '')
                bookmaker_title = bookmaker.get('title', '')

                # Iterate through markets (h2h, spreads, totals, etc.)
                for market in bookmaker.get('markets', []):
                    market_key = market.get('key', '')

                    # Iterate through outcomes (team odds)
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
