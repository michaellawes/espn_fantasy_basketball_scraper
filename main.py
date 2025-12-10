import os

from dotenv import load_dotenv
import random
import json
from supabase import create_client, Client
from espn_api.basketball import League, Matchup
import pandas as pd
from dateutil.relativedelta import relativedelta, MO
from datetime import datetime, date, timedelta, timezone
import pytz

load_dotenv()
url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_API_KEY")
supabase: Client = create_client(url, key)
response = supabase.auth.sign_in_with_password({ "email": os.getenv("SUPABASE_AUTH_EMAIL"), "password": os.getenv("SUPABASE_AUTH_PASSWORD") })

if response:
    supabase.auth.set_session(response.session.access_token, response.session.refresh_token)

# Constants
bet_type = ['SPREAD BETTING', 'TOTAL POINTS', 'MONEYLINE', 'TEAM SCORE', 'PLAYER SCORE']
status_type = ['ACTIVE', 'DAY_TO_DAY', 'OUT']
status_multiplier = {'ACTIVE': 1, 'DAY_TO_DAY': 0.85, 'OUT': 0, 'OVERPERFORM': 1.25, 'UNDERPERFORM': 0.85}
tz = pytz.timezone('UTC')
statline_multiplier = {'PTS': 1, 'BLK': 3, 'STL': 3, 'AST': 2, 'OREB': 1.75, 'DREB': 1.25, 'FF': -2, 'PF': -.4, 'TF': -1, 'TO': -1.5, 'FGM': 2, 'FGA': -.5, 'FTM': 1.5, '3PM': 2, 'FGMI': -.2, 'FTA': -1, '3PMI': -.2}

todays_date = date.today()
last_monday = todays_date + relativedelta(weekday=MO(-1))
next_monday = todays_date + relativedelta(weekday=MO(1))
if todays_date == last_monday:
    next_monday = (date.today() + timedelta(days=1)) + relativedelta(weekday=MO(1))
print(f"Today: {todays_date}\nLast Monday: {last_monday}\nNext Monday: {next_monday}\n")

def make_record(wins, losses):
    return str(wins) + "-" + str(losses)

def generate_total_points_prop(away_pf: int, home_pf: int, matchup_week: int):
    previous_weeks = (matchup_week - 1) if matchup_week > 1 else 1
    return [int(away_pf / previous_weeks), int(home_pf / previous_weeks)]

def generate_opening_spread_prop(a_score, h_score):
    average_score_differential = abs(a_score - h_score)
    average_score_differential_radius = int(average_score_differential / 2)
    return int(average_score_differential + random.randint(0, average_score_differential_radius)) + .5

def moneyline(home_team, away_team, h_score, a_score):
    home_odds = -114
    away_odds = -114
    home_team_wins = home_team.wins
    away_team_wins = away_team.wins
    if home_team_wins == away_team_wins:
        score_weight = abs(h_score - a_score)
        score_radius = int(score_weight / 2)
        if score_weight > 100:
            if h_score > a_score:
                home_odds = -110 - random.randint(0, score_weight)
                away_odds = 100 + random.randint(0, score_weight)
            else:
                home_odds = 100 + random.randint(0, score_weight)
                away_odds = -110 - random.randint(0, score_weight)
        elif score_weight > 50:
            if h_score > a_score:
                home_odds = -110 - random.randint(0, score_radius)
                away_odds = 100 + random.randint(0, score_radius)
            else:
                home_odds = 100 + random.randint(0, score_radius)
                away_odds = -110 - random.randint(0, score_radius)
        else:
            home_odds += random.randint(0, 10)
            away_odds += random.randint(0, 10)
    else:
        score_weight = abs(h_score - a_score)
        score_radius = int(score_weight / 2)
        record_weight = abs(home_team_wins - away_team_wins)
        if h_score > a_score:
            if home_team_wins > away_team_wins:
                if score_weight > 100:
                    home_odds -= random.randint(200, 200 + score_weight) - (random.randint(1, 10) * record_weight)
                    away_odds += 264 + random.randint(200, 200 + score_weight) + (random.randint(1, 10) * record_weight)
                elif score_weight > 50:
                    home_odds -= random.randint(100, 100 + score_radius) - (random.randint(1, 5) * record_weight)
                    away_odds += 264 + random.randint(100, 100 + score_radius) + (random.randint(1, 5) * record_weight)
                else:
                    home_odds -= random.randint(0, score_radius) - random.randint(0, 10)
                    away_odds += 264 + random.randint(0, score_radius) + random.randint(0, 10)
            else:
                if score_weight > 100:
                    home_odds -= random.randint(1, score_weight) + (random.randint(1, 10) * record_weight)
                    away_odds += min(264 + random.randint(0, score_weight) - (random.randint(0, 10) * record_weight), 514)
                elif score_weight > 50:
                    home_odds -= random.randint(1, score_radius) + (random.randint(1, 5) * record_weight)
                    away_odds += min(264 + random.randint(0, score_radius) - (random.randint(1, 5) * record_weight), 264)
                else:
                    home_odds -= random.randint(0, 10)
                    away_odds += 264 + random.randint(0, 10)
        else:
            if away_team_wins > home_team_wins:
                if score_weight > 100:
                    away_odds -= random.randint(200, 200 + score_weight) - (random.randint(1, 10) * record_weight)
                    home_odds += max(264 + random.randint(200, 200 + score_weight) + (random.randint(1, 10) * record_weight), 250)
                elif score_weight > 50:
                    away_odds -= random.randint(100, 100 + score_radius) - (random.randint(0, 5) * record_weight)
                    home_odds += max(264 + random.randint(100, 100 + score_radius) + (random.randint(0, 5) * record_weight), 100)
                else:
                    away_odds -= random.randint(0, score_radius) - random.randint(0, 10)
                    home_odds += 264 + random.randint(0, score_radius) + random.randint(0, 10)
            else:
                if score_weight > 100:
                    away_odds -= random.randint(1, score_weight) - (random.randint(1, 10) * record_weight)
                    home_odds += min(264 + random.randint(0, score_weight) + (random.randint(1, 10) * record_weight), 514)
                elif score_weight > 50:
                    away_odds -= random.randint(1, score_radius) - (random.randint(1, 5) * record_weight)
                    home_odds += min(264 + random.randint(0, score_radius) + (random.randint(1, 5) * record_weight), 264)
                else:
                    away_odds -= random.randint(0, 10)
                    home_odds += 264 + random.randint(0, 10)

    return [int(home_odds), int(away_odds)]

def get_spread_live_value(base_team: float, with_respect_to_team: float):
    return str(round(with_respect_to_team - base_team, 2))

def get_live_total(away_score: float, home_score: float):
    return str(away_score + home_score)

def get_player_prop_line(live_total: float, average: float, proj_avg: float, days_left: int, status: str):
    over_odds = -115 + random.randint(0, 10)
    under_odds = -115 + random.randint(0, 10)
    if status == status_type[0]:
        if proj_avg > average:
            status = "UNDERPERFORM"
        elif proj_avg > 0 and (proj_avg * 1.75) < average :
            status = "OVERPERFORM"
        new_line = live_total + ((average * status_multiplier[status]) * days_left) + random.randint(-5, 5)
        if status == "UNDERPERFORM":
            under_odds += 215 + random.randint(0, 14)
            over_odds -= 25 + random.randint(0, 25)
        elif status == "OVERPERFORM":
            under_odds -= 25 + random.randint(0, 50)
            over_odds += 215 + random.randint(0, 14)
    elif status == status_type[1]:
        new_line = live_total + ((average * status_multiplier[status]) * days_left) + random.randint(-3, 7)
        under_odds -= (50 * days_left) + random.randint(0, 25)
        over_odds += 200 + (50 * days_left) + random.randint(0, 25)
    else:
        new_line = live_total
        under_odds -= (100 * days_left) + random.randint(0, 25)
        over_odds += 300 + (100 * days_left) + random.randint(0, 25)
    if days_left == 0:
        new_line = int(live_total) + 1
        over_odds = 2000
        under_odds = -2000
    return { 'text': int(new_line) + .5, 'over_odds': over_odds, 'under_odds': under_odds}

def get_away_and_home_text(away_avg: float, home_avg: float, away_moneyline: int, home_moneyline: int, spread: float):
    if away_avg > home_avg:
        if away_moneyline < 0:
            away_text = "-" + str(spread)
            home_text = "+" + str(spread)
        else:
            away_text = "+" + str(spread)
            home_text = "-" + str(spread)
    else:
        if home_moneyline < 0:
            away_text = "+" + str(spread)
            home_text = "-" + str(spread)
        else:
            away_text = "-" + str(spread)
            home_text = "+" + str(spread)
    return [away_text, home_text]

def make_prop(t: str, i: int):
    return t + "/" + bet_type[i]

def get_team_metadata(team, league_id: int, live_score: float):
    return { 'name': team.team_name, 'league_id': league_id, 'live_score': live_score, 'profile_url': team.logo_url, 'wins': team.wins, 'losses': team.losses}

def upload_teams(league: League, league_id: int):
    current_week = league.currentMatchupPeriod
    current_matchups = league.scoreboard(current_week)
    team_data = []
    for matchup in current_matchups:
        home_team = matchup.home_team
        away_team = matchup.away_team
        team_data.append(get_team_metadata(away_team, league_id, matchup.away_final_score))
        team_data.append(get_team_metadata(home_team, league_id, matchup.home_final_score))
    try:
        response = (supabase.table('fb_fantasy_teams').insert(team_data).execute())
        return response
    except Exception as exception:
        return exception

def generate_opening_slate_sql(league: League, league_id: int):
    current_week = league.currentMatchupPeriod
    current_matchups = league.scoreboard(current_week)
    team_data = []
    prop_slate_data = []
    players_data = []
    players_last_game_data = []
    for matchup in current_matchups:
        home_team = matchup.home_team
        away_team = matchup.away_team
        team_data.append(get_team_metadata(away_team, league_id, 0))
        team_data.append(get_team_metadata(home_team, league_id, 0))
        h_name = home_team.team_name
        a_name = away_team.team_name

        projected_remaining_points = get_matchup_scores_based_on_player_data(matchup, date.today())
        away_projected_total_points, home_projected_total_points = get_projected_total_points(matchup,
                                                                                              projected_remaining_points)
        away_historical_total_points, home_historical_total_points = generate_total_points_prop(away_team.points_for, home_team.points_for,
                                                                          current_week)
        total_historical_points = away_historical_total_points + home_historical_total_points
        total_projected_points = away_projected_total_points + home_projected_total_points
        total_home_points = int((home_historical_total_points + home_projected_total_points) / 2)
        total_away_points = int((away_historical_total_points + away_projected_total_points) / 2)
        total_points = int((total_historical_points + total_projected_points) / 2) + .5
        spread = generate_opening_spread_prop(total_away_points, total_home_points)
        if spread < 1.5:
            spread = 1.5
        home_moneyline, away_moneyline = moneyline(home_team, away_team, total_home_points, total_away_points)
        away_text, home_text = get_away_and_home_text(total_away_points, total_home_points, away_moneyline,
                                                      home_moneyline, spread)
        if away_text.startswith("-"):
            prop_slate_data.append({'prop_id': make_prop(a_name + " v " + h_name, 0), 'matchup_id': current_week, 'main_prop_id': a_name, 'point_value': spread, 'main_prop_odds': -110, 'sub_prop_odds': -110, 'live_value': 0 })
        else:
            prop_slate_data.append({'prop_id': make_prop(a_name + " v " + h_name, 0), 'matchup_id': current_week, 'main_prop_id': h_name, 'point_value': spread, 'main_prop_odds': -110, 'sub_prop_odds': -110, 'live_value': 0 })

        prop_slate_data.append({'prop_id': make_prop(a_name + " v " + h_name, 1), 'matchup_id': current_week, 'main_prop_id': h_name, 'point_value': total_points, 'main_prop_odds': -110, 'sub_prop_odds': -110, 'live_value': 0 })
        prop_slate_data.append({'prop_id': make_prop(a_name + " v " + h_name, 2), 'matchup_id': current_week, 'main_prop_id': h_name if total_home_points >= total_away_points else a_name, 'point_value': -1, 'main_prop_odds': home_moneyline, 'sub_prop_odds': away_moneyline, 'live_value': 0 })
        prop_slate_data.append({'prop_id': make_prop(a_name, 3), 'matchup_id': current_week,
                                'main_prop_id': a_name,
                                'point_value': total_away_points + .5, 'main_prop_odds': -110, 'sub_prop_odds': -110, 'live_value': 0})
        prop_slate_data.append({'prop_id': make_prop(h_name, 3), 'matchup_id': current_week,
                                'main_prop_id': h_name,
                                'point_value': total_home_points + .5, 'main_prop_odds': -110, 'sub_prop_odds': -110, 'live_value': 0})
        for player in home_team.roster:
            games_playing = get_schedule(player.schedule, player.injured, date.today(), True)
            games_left = len(games_playing)
            players_last_game_data.append({ 'name': player.name, 'last_game': str(games_playing[-1]) if len (games_playing) > 0 else date.today()})
            players_data.append({ 'name': player.name, 'team': player.proTeam,
                                  'pos': player.position, 'status': player.injuryStatus,
                                  'fantasy_team_name': h_name, 'avg': player.avg_points,
                                  'games_left': games_left, 'has_special_prop_today': False })
            prop_line = get_player_prop_line(0, player.avg_points, player.projected_avg_points, games_left,
                                 player.injuryStatus)
            prop_slate_data.append({'prop_id': make_prop(player.name, 4), 'matchup_id': current_week,
                                    'main_prop_id': h_name,
                                    'point_value': prop_line['text'], 'main_prop_odds': prop_line['over_odds'], 'sub_prop_odds': prop_line['under_odds'], 'live_value': 0})
        for player in away_team.roster:
            games_playing = get_schedule(player.schedule, player.injured, date.today(), True)
            games_left = len(games_playing)
            players_last_game_data.append({'name': player.name, 'last_game': str(games_playing[-1]) if len (games_playing) > 0 else date.today()})
            players_data.append({'name': player.name, 'team': player.proTeam, 'pos': player.position,
                                 'status': player.injuryStatus, 'fantasy_team_name': a_name,
                                 'avg': player.avg_points, 'games_left': games_left, 'has_special_prop_today': False})
            prop_line = get_player_prop_line(0, player.avg_points, player.projected_avg_points, games_left,
                                 player.injuryStatus)
            prop_slate_data.append({'prop_id': make_prop(player.name, 4), 'matchup_id': current_week,
                                    'main_prop_id': a_name,
                                    'point_value': prop_line['text'], 'main_prop_odds': prop_line['over_odds'], 'sub_prop_odds': prop_line['under_odds'], 'live_value': 0})
    chance_of_special_players = random.randint(1, 10000)
    number_of_special_players = 0
    if chance_of_special_players > 9500:
        number_of_special_players = 4
    elif chance_of_special_players > 8500:
        number_of_special_players = 3
    elif chance_of_special_players > 7000:
        number_of_special_players = 2
    elif chance_of_special_players > 4000:
        number_of_special_players = 1
    while number_of_special_players > 0:
        index = random.randint(0, len(players_data) - 1)
        if players_data[index]['status'] != "OUT" and players_data[index]['games_left'] > 0 and not players_data[index]['has_special_prop_today']:
            players_data[index]['has_special_prop_today'] = True
        else:
            number_of_special_players += 1
        number_of_special_players -= 1
    return [prop_slate_data, team_data, players_data, players_last_game_data]

def generate_daily_slate_sql(league: League, league_id: int, update_player_live_total: bool):
    current_week = league.currentMatchupPeriod
    current_matchups = league.scoreboard(current_week)
    team_data = []
    prop_slate_data = []
    players_data = []
    players_last_game_data = []
    previous_player_live_score = get_previous_day_players_data(current_week)
    for matchup in current_matchups:
        home_team = matchup.home_team
        away_team = matchup.away_team
        h_score = matchup.home_final_score
        a_score = matchup.away_final_score
        team_data.append(get_team_metadata(away_team, league_id, a_score))
        team_data.append(get_team_metadata(home_team, league_id, h_score))
        h_name = home_team.team_name
        a_name = away_team.team_name
        projected_remaining_points = get_matchup_scores_based_on_player_data(matchup, date.today())
        spread, away_spread_odds, home_spread_odds = daily_spread(h_score,
                                                                  a_score,
                                                                  projected_remaining_points)
        if spread < 1.5:
            spread = 1.5
        away_historical_total_points, home_historical_total_points = get_historical_total_points(h_score,
                                                              a_score, home_team,
                                                              away_team, current_week)
        away_projected_total_points, home_projected_total_points = get_projected_total_points(matchup,
                                                                                              projected_remaining_points)
        total_historical_points = int(away_historical_total_points + home_historical_total_points)
        total_projected_points = away_projected_total_points + home_projected_total_points
        total_points = int((total_historical_points + total_projected_points)/ 2) + .5
        home_moneyline, away_moneyline = daily_moneyline(h_score,
                                                         a_score, home_team, away_team,
                                                         current_week)
        away_text, home_text = get_away_and_home_text(a_score, h_score, away_moneyline,
                                                      home_moneyline, spread)
        prop_slate_data.append({'prop_id': make_prop(a_name + " v " + h_name, 0), 'matchup_id': current_week,
                                    'main_prop_id': a_name if away_text.startswith("-") else h_name, 'point_value': spread, 'main_prop_odds': home_spread_odds, 'sub_prop_odds': away_spread_odds, 'live_value': h_score - a_score if away_text.startswith("-") else a_score - h_score})
        total_points_differential = abs(total_historical_points - total_projected_points)
        total_differential_weight = random.randint(0, 25 * int(total_points_differential % 25))
        total_points_over_odds = -110 if total_points_differential < 75 else -110 - int(total_differential_weight / random.randint(1, 10)) if total_projected_points > total_historical_points else 100 + int(total_differential_weight / random.randint(1, 10))
        total_points_under_odds = -110 if total_points_differential < 75 else -110 - int(total_differential_weight / random.randint(1, 10)) if total_projected_points < total_historical_points else 100 + int(total_differential_weight / random.randint(1, 10))
        prop_slate_data.append({'prop_id': make_prop(a_name + " v " + h_name, 1), 'matchup_id': current_week,
                                'main_prop_id': h_name,
                                'point_value': total_points, 'main_prop_odds': total_points_over_odds, 'sub_prop_odds': total_points_under_odds, 'live_value': a_score + h_score})
        prop_slate_data.append({'prop_id': make_prop(a_name + " v " + h_name, 2), 'matchup_id': current_week,
                                                                'main_prop_id': h_name if home_projected_total_points >= away_projected_total_points else a_name,
                                'point_value': -1, 'main_prop_odds': home_moneyline, 'sub_prop_odds': away_moneyline, 'live_value': 0 if h_score == a_score else 1 if h_score > a_score else -1})
        away_total_point_differential = abs(away_historical_total_points - away_projected_total_points)
        away_differential_weight = random.randint(0, 25 * int(away_total_point_differential % 25))
        away_total_points_over_odds = -110 if away_total_point_differential < 25 else -110 - int(away_differential_weight / random.randint(1, 10)) if away_projected_total_points > away_historical_total_points else 100 + int(away_differential_weight / random.randint(1, 10))
        away_total_points_under_odds = -110 if away_total_point_differential < 25 else -110 - int(away_differential_weight / random.randint(1, 10)) if away_projected_total_points < away_historical_total_points else 100 + int(away_differential_weight / random.randint(1, 10))
        prop_slate_data.append({'prop_id': make_prop(a_name, 3), 'matchup_id': current_week,
                                'main_prop_id': a_name,
                                'point_value': int(away_projected_total_points) + .5, 'main_prop_odds': away_total_points_over_odds, 'sub_prop_odds': away_total_points_under_odds, 'live_value': a_score})
        home_total_point_differential = abs(home_historical_total_points - home_projected_total_points)
        home_differential_weight = random.randint(0, 25 * int(home_total_point_differential % 25))
        home_total_points_over_odds = -110 if home_total_point_differential < 25 else -110 - int(home_differential_weight / random.randint(1, 10)) if home_projected_total_points > home_historical_total_points else 100 + int(home_differential_weight / random.randint(1, 10))
        home_total_points_under_odds = -110 if home_total_point_differential < 25 else -110 - int(home_differential_weight / random.randint(1, 10)) if home_projected_total_points < home_historical_total_points else 100 + int(home_differential_weight / random.randint(1, 10))
        prop_slate_data.append({'prop_id': make_prop(h_name, 3), 'matchup_id': current_week,
                                'main_prop_id': h_name,
                                'point_value': int(home_projected_total_points) + .5, 'main_prop_odds': home_total_points_over_odds, 'sub_prop_odds': home_total_points_under_odds, 'live_value': h_score})
        if update_player_live_total:
            for player in home_team.roster:
                games_playing = get_schedule(player.schedule, player.injured, date.today(), False)
                games_left = len(games_playing)
                players_last_game_data.append({'name': player.name, 'last_game': str(games_playing[-1]) if len(
                    games_playing) > 0 else str(date.today())})
                points_yesterday = get_total_fpts(player.stats)
                total_points = round(points_yesterday + previous_player_live_score[player.name], 2) if player.name in previous_player_live_score else 0
                players_data.append({'name': player.name, 'team': player.proTeam, 'pos': player.position,
                                     'status': player.injuryStatus, 'fantasy_team_name': h_name,
                                     'avg': player.avg_points, 'games_left': games_left, 'has_special_prop_today': False})
                prop_line = get_player_prop_line(total_points, player.avg_points, player.projected_avg_points,
                                                 games_left,
                                                 player.injuryStatus)
                prop_slate_data.append({'prop_id': make_prop(player.name, 4), 'matchup_id': current_week,
                                        'main_prop_id': h_name,
                                        'point_value': prop_line['text'], 'main_prop_odds': prop_line['over_odds'],
                                        'sub_prop_odds': prop_line['under_odds'], 'live_value': total_points})
            for player in away_team.roster:
                games_playing = get_schedule(player.schedule, player.injured, date.today(), False)
                games_left = len(games_playing)
                players_last_game_data.append({'name': player.name, 'last_game': str(games_playing[-1]) if len(
                    games_playing) > 0 else str(date.today())})
                points_yesterday = get_total_fpts(player.stats)
                total_points = round(points_yesterday + previous_player_live_score[player.name], 2) if player.name in previous_player_live_score else 0
                players_data.append({'name': player.name, 'team': player.proTeam, 'pos': player.position,
                                     'status': player.injuryStatus, 'fantasy_team_name': a_name,
                                     'avg': player.avg_points, 'games_left': games_left, 'has_special_prop_today': False})
                prop_line = get_player_prop_line(total_points, player.avg_points, player.projected_avg_points,
                                                 games_left, player.injuryStatus)
                prop_slate_data.append({'prop_id': make_prop(player.name, 4), 'matchup_id': current_week,
                                        'main_prop_id': a_name,
                                        'point_value': prop_line['text'], 'main_prop_odds': prop_line['over_odds'],
                                        'sub_prop_odds': prop_line['under_odds'], 'live_value': total_points})
    chance_of_special_players = random.randint(1, 10000)
    number_of_special_players = 0
    if chance_of_special_players > 9500:
        number_of_special_players = 4
    elif chance_of_special_players > 8500:
        number_of_special_players = 3
    elif chance_of_special_players > 7000:
        number_of_special_players = 2
    elif chance_of_special_players > 4000:
        number_of_special_players = 1
    while number_of_special_players > 0:
        index = random.randint(0, len(players_data) - 1)
        if players_data[index]['status'] != "OUT" and players_data[index]['games_left'] > 0 and not players_data[index][
            'has_special_prop_today']:
            players_data[index]['has_special_prop_today'] = True
        else:
            number_of_special_players += 1
        number_of_special_players -= 1
    return [prop_slate_data, team_data, players_data, players_last_game_data]

def get_days_since_monday():
    if todays_date == last_monday:
        return 0
    return ((datetime.now(tz).today().weekday() - 1) % 7) + 1

def get_weekly_average(points_this_week: float, total_points: float, weeks_completed: int):
    if not weeks_completed:
        return total_points
    return round((total_points - points_this_week) / weeks_completed, 2)

def daily_spread(home_score: float, away_score: float, projected_team_remaining_points: list):
    expected_away_points, expected_home_points = projected_team_remaining_points
    home_odds = -110
    away_odds = -110
    total_road_projected_points = expected_away_points + away_score
    total_home_projected_points = expected_home_points + home_score
    expected_differential = int(abs(total_home_projected_points - total_road_projected_points))
    live_differential = int(abs(home_score - away_score))
    average_differential = abs(expected_differential + live_differential) // 2
    spread_lower_bound = 67 if abs(expected_differential - live_differential) > 100 else 90
    spread_upper_bound = 95 if abs(expected_differential - live_differential) > 120 else 100
    if abs(home_score - away_score) < 101:
        average_spread = (abs(home_score - away_score) + abs(total_road_projected_points - total_road_projected_points)) / 2
        spread_variance_range = int(average_spread / 2)
        lower_bound_thinner = .5 * random.randint(4, 8)
        lower_bound = int(spread_variance_range / lower_bound_thinner)
        upper_bound_thinner = .5 * random.randint(1, 4)
        upper_bound = int(spread_variance_range / upper_bound_thinner)
        variance = random.randint(-lower_bound, upper_bound)
        spread = average_spread + variance
        home_odds += random.randint(-10, 6)
        away_odds += random.randint(-10, 6)
    elif home_score > away_score:
        if total_home_projected_points > total_road_projected_points:
            away_weight = int(((home_score - away_score) / 25) + ((total_home_projected_points - total_road_projected_points) / 25))
            home_odds = -85 - average_differential + random.randint(-25, 25)
            away_odds = 90 + (away_weight * 20) + random.randint(-25, 25)
        else:
            home_weight = int(((away_score - home_score) / 25) + ((total_road_projected_points - total_home_projected_points) / 25))
            away_odds = -85 - average_differential + random.randint(-25, 25)
            home_odds = 90 + (home_weight * 15) + random.randint(-25, 25)
        spread = abs(average_differential * (random.randint(spread_lower_bound, spread_upper_bound) / 100))
    else:
        if total_road_projected_points > total_home_projected_points:
            home_weight = int(((away_score - home_score) / 25) + (
                        (total_road_projected_points - total_home_projected_points) / 25))
            away_odds = -85 - average_differential + random.randint(-25, 25)
            home_odds = 90 + (home_weight * 20) + random.randint(-25, 25)
        else:
            away_weight = int(((home_score - away_score) / 25) + (
                        (total_home_projected_points - total_road_projected_points) / 25))
            home_odds = -85 - average_differential + random.randint(-25, 25)
            away_odds = 90 + (away_weight * 15) + random.randint(-25, 25)
        spread = abs(average_differential * (random.randint(spread_lower_bound, spread_upper_bound) / 100))
    return [int(spread) + 0.5, clean_up_odds(away_odds), clean_up_odds(home_odds)]

def get_historical_total_points(home_score: int, away_score: int, home, away, matchup_week: int):
    home_average_week_total = get_weekly_average(home_score, home.points_for, matchup_week - 1)
    away_average_week_total = get_weekly_average(away_score, away.points_for, matchup_week - 1)
    days_passed = get_days_since_monday()
    days_left = 7 - days_passed
    home_historical_daily_average = round(home_average_week_total / 7, 2)
    expected_home_points_to_date = home_historical_daily_average * days_passed
    away_historical_daily_average = round(away_average_week_total / 7, 2)
    expected_away_points_to_date = away_historical_daily_average * days_passed
    home_live_daily_average = home_score / days_passed if days_passed > 0 else home_historical_daily_average
    away_live_daily_average = away_score / days_passed if days_passed > 0 else away_historical_daily_average
    home_expected_remaining_average = max(home_live_daily_average,
                                          home_historical_daily_average) if home_score > expected_home_points_to_date and days_passed > 2 else min(home_live_daily_average, home_historical_daily_average)
    away_expected_remaining_average = max(away_live_daily_average,
                                          away_historical_daily_average) if away_score > expected_away_points_to_date and days_passed > 2 else min(
        away_live_daily_average, away_historical_daily_average)
    home_weight = round(abs((home_score - expected_home_points_to_date)) * (-1 if home_score > expected_home_points_to_date else .5),2)
    away_weight = round(abs((away_score - expected_away_points_to_date)) * (-1 if away_score > expected_away_points_to_date else .5),2)
    home_expected_remaining_total = round((home_expected_remaining_average * days_left) + home_weight, 2)
    away_expected_remaining_total = round((away_expected_remaining_average * days_left) + away_weight, 2)
    return [away_score + away_expected_remaining_total, home_score + home_expected_remaining_total]

def get_projected_total_points(matchup: Matchup, team_projected_remaining_points: list):
    away_remaining_projected, home_remaining_projected = team_projected_remaining_points
    return [int(away_remaining_projected + matchup.away_final_score), int(home_remaining_projected + matchup.home_final_score)]

def clean_up_odds(odds: int):
    if abs(odds) < 100:
        return (-1 if odds < 0 else 1) * (abs(odds) + 100)
    return odds

def daily_moneyline(home_score: int, away_score: int, home, away, matchup_week: int):
    home_odds = -114
    away_odds = -114
    weight = 25
    away_multiplier = 1
    home_multiplier = 1
    days_passed = get_days_since_monday()
    expected_home_team_total_to_date = round(((home.points_for - home_score) / (matchup_week - 1)) / 7,2) * days_passed
    expected_away_team_total_to_date = round(((away.points_for - away_score) / (matchup_week - 1)) / 7,2) * days_passed
    if abs(home_score - away_score) < 101:
        return [int(clean_up_odds(home_odds) + random.randint(0,10)), int(clean_up_odds(away_odds) + random.randint(0,10))]
    elif away_score > home_score:
        away_multiplier_dividend = 15 if away_score > expected_away_team_total_to_date else 20
        away_multiplier += (abs(away_score - expected_away_team_total_to_date) // away_multiplier_dividend) + 1
        home_multiplier_dividend = 25 if home_multiplier > expected_home_team_total_to_date else 20
        home_multiplier += (abs(home_score - expected_home_team_total_to_date) // home_multiplier_dividend) + 1
        away_odds = -110 - abs(weight * away_multiplier) + random.randint(0, 10)
        home_odds = 75 + abs(weight * home_multiplier) + random.randint(0, 10)
    elif away_score < home_score:
        away_multiplier_dividend = 25 if away_score > expected_away_team_total_to_date else 20
        away_multiplier += (abs(away_score - expected_away_team_total_to_date) // away_multiplier_dividend) + 1
        home_multiplier_dividend = 15 if home_multiplier > expected_home_team_total_to_date else 20
        home_multiplier += (abs(home_score - expected_home_team_total_to_date) // home_multiplier_dividend) + 1
        home_odds = -110 - abs(weight * home_multiplier) + random.randint(0, 10)
        away_odds = 100 + abs(weight * away_multiplier) + random.randint(0, 10)
    return [int(clean_up_odds(home_odds)), int(clean_up_odds(away_odds))]

def get_scorers_ranked_by_avg(players: list):
    players.sort(key= lambda player: player.avg_points, reverse=True)
    return [{ 'name': player.name, 'team': player.proTeam, 'status': player.injuryStatus, 'average': player.avg_points, 'games_left': len(get_schedule(player.schedule, False, date.today(), False)), 'position': player.position, 'stats': player.stats} for player in players]

def get_current_winner(current_matchup):
    if current_matchup.home_final_score >= current_matchup.away_final_score:
        return current_matchup.home_team.team_name
    else:
        return current_matchup.away_team.team_name

def get_total_fpts(stats: dict):
    games_played = [game_day for game_day in stats if not game_day.startswith('2026')]
    total_fpts = 0
    for game in games_played:
        metadata = stats[game]
        box_score_key = list(metadata.keys())[-1]
        box_score = metadata[box_score_key]
        if type(box_score) is dict:
            for stat in statline_multiplier:
                total_fpts += (statline_multiplier[stat] * box_score[stat])
    return round(total_fpts,2)

def get_current_player_total_fantasy_points(roster, is_opening: bool):
    player_data = dict()
    for player in roster:
        player['live_total'] = get_total_fpts(player['stats']) if not is_opening else 0
        player_data[player['name']] = player
    return player_data

def get_last_day_player_total_fantasy_points(roster):
    player_data = dict()
    for player in roster:
        player_data[player.name] = get_total_fpts(player.stats)
    return player_data

def player_dict_to_top_5(player_data: dict):
    just_stats = list(player_data.values())
    just_stats.sort(key=lambda player: player['average'], reverse=True)
    return just_stats

def get_completed_matchup_data(league: League, last_week: int, update_points: bool):
    previous_matchups = league.scoreboard(last_week)
    final_slate_data = []
    previous_player_live_score = get_previous_day_players_data(last_week)
    for previous_matchup in previous_matchups:
        home_team = previous_matchup.home_team
        away_team = previous_matchup.away_team
        h_score = previous_matchup.home_final_score
        a_score = previous_matchup.away_final_score
        winner = previous_matchup.winner
        h_name = home_team.team_name
        a_name = away_team.team_name
        total_points = int(h_score + a_score)
        away_spread = int(h_score) - int(a_score) + 0.5
        home_spread = int(a_score) - int(h_score) + 0.5
        home_team_moneyline = 1 if winner == "HOME" else 0
        away_team_moneyline = home_team_moneyline^1
        final_slate_data.append({'prop_id': make_prop(a_name, 0), 'matchup_id': last_week, 'live_value': away_spread, 'main_prop_id': h_name})
        final_slate_data.append({'prop_id': make_prop(h_name, 0), 'matchup_id': last_week, 'live_value': home_spread, 'main_prop_id': h_name})
        final_slate_data.append({'prop_id': make_prop(a_name + " v " + h_name, 1), 'matchup_id': last_week, 'live_value': total_points})
        final_slate_data.append({'prop_id': make_prop(h_name, 2), 'matchup_id': last_week, 'live_value': home_team_moneyline, 'main_prop_id': h_name})
        final_slate_data.append({'prop_id': make_prop(a_name, 2), 'matchup_id': last_week, 'live_value': away_team_moneyline, 'main_prop_id': a_name})
        final_slate_data.append({'prop_id': make_prop(a_name, 3), 'matchup_id': last_week, 'live_value': a_score})
        final_slate_data.append({'prop_id': make_prop(h_name, 3), 'matchup_id': last_week, 'live_value': h_score})
        if update_points:
            for player in home_team.roster:
                points_yesterday = get_total_fpts(player.stats)
                total_points = int(points_yesterday + previous_player_live_score[player.name]) if player.name in previous_player_live_score else int(points_yesterday)
                final_slate_data.append({'prop_id': make_prop(player.name, 4), 'matchup_id': last_week, 'live_value': total_points})
            for player in away_team.roster:
                points_yesterday = get_total_fpts(player.stats)
                total_points = int(points_yesterday + previous_player_live_score[player.name]) if player.name in previous_player_live_score else int(points_yesterday)
                final_slate_data.append({'prop_id': make_prop(player.name, 4), 'matchup_id': last_week, 'live_value': total_points})

    return final_slate_data

def upload_completed_matchup_data(league: League, league_id: int, swid, espn_s2):
    new_week = league.currentMatchupPeriod
    last_week = new_week - 1
    #previous_matchup_response = (supabase.table('matchup').update({'is_done': True}).eq('id', last_week).execute())
    #print(previous_matchup_response)
    #complete_slate = get_completed_matchup_data(league, last_week, True)
    #completed_slate_response = (supabase.table('fb_props').upsert(complete_slate).execute())
    #print(completed_slate_response)
    #new_matchup_response = (supabase.table('matchup').insert({'id': new_week, 'is_done': False}).execute())
    #print(new_matchup_response)
    #prop_data, team_data, players_data, players_last_game_data = generate_opening_slate_sql(league, league_id)
    #upload_data(prop_data, "fb_props")
    #upsert_data(team_data, "fb_fantasy_teams")
    #upsert_data(players_data, "fb_players")
    #upsert_data(players_last_game_data, "fb_player_last_game")
    #get_strength_of_schedule(league_id, swid, espn_s2)

def is_within_dates(previous: date, upcoming: date, current: date):
    return previous <= current < upcoming

def get_schedule(player_schedule: dict, is_injured: bool, start_date: date, getting_last_game: bool):
    if not getting_last_game and is_injured:
        return []
    dates_playing = player_schedule.values()
    current_schedule = [metadata['date'] for metadata in dates_playing if is_within_dates(start_date, next_monday, metadata['date'].date())]
    return current_schedule

def get_remaining_schedule(dates_schedule: list, start_date: date):
    return [game_day for game_day in dates_schedule if game_day.date() >= start_date.today()]

def process_roster(roster: list, start_date: date) -> list:
    players = []
    for player in roster:
        name = player.name
        player_schedule = player.schedule
        status = player.injuryStatus
        is_injured = player.injured
        avg = player.avg_points
        projected_avg = player.projected_avg_points if player.projected_avg_points != 0 else avg
        schedule_for_week = get_schedule(player_schedule, is_injured, start_date, False)
        players.append({'name': name, 'status': status, 'avg_points': avg, 'projected_avg': projected_avg, 'schedule': schedule_for_week})
    return players

def get_multiplier(status: str, avg_points: float, projected_avg: float):
    if status == 'ACTIVE':
        if projected_avg > 0 and avg_points > projected_avg:
            return 'OVERPERFORM'
        elif projected_avg > 0 and int(abs(projected_avg - avg_points)) < 3:
            return status
        elif projected_avg > 0 and projected_avg > avg_points:
            return 'UNDERPERFORM'
    return status

def get_player_matchup_data(player: dict):
    avg = round(status_multiplier[get_multiplier(player['status'], player['avg_points'], player['projected_avg'])] * player['avg_points'], 2)
    days_playing = [i.strftime("%Y-%m-%d") for i in get_remaining_schedule(player['schedule'], date.today())]
    return dict.fromkeys(days_playing, avg)

def get_matchup_scores_based_on_player_data(matchup: Matchup, start_date: date):
    days_left = [i.strftime("%Y-%m-%d") for i in pd.date_range(start=start_date, end=next_monday)][:-1 or None]
    home_matchup_data = dict()
    away_matchup_data = dict()
    for day in days_left:
        home_matchup_data[day] = []
        away_matchup_data[day] = []
    home_roster = process_roster(matchup.home_team.roster, start_date)
    away_roster = process_roster(matchup.away_team.roster, start_date)
    for player in home_roster:
        if player['status'] != 'OUT':
            player_schedule = get_player_matchup_data(player)
            for day, points_scored in player_schedule.items():
                points_that_day = home_matchup_data[day]
                points_that_day.append(points_scored)
                home_matchup_data[day] = points_that_day
    home_total = 0
    for player_points in home_matchup_data.values():
         home_total += sum(sorted(player_points, reverse=True)[:10])
    home_total = round(home_total, 2)
    for player in away_roster:
        if player['status'] != 'OUT':
            player_schedule = get_player_matchup_data(player)
            for day, points_scored in player_schedule.items():
                points_that_day = away_matchup_data[day]
                points_that_day.append(points_scored)
                away_matchup_data[day] = points_that_day
    away_total = 0
    for player_points in away_matchup_data.values():
        away_total += sum(sorted(player_points, reverse=True)[:10])
    away_total = round(away_total, 2)
    return [round(away_total, 2), round(home_total, 2)]

def generate_test_slate_data(fantasy_week_folder: str, file_name:str, matchup_data):
    does_exist = os.path.exists(fantasy_week_folder)
    if not does_exist:
        os.makedirs(fantasy_week_folder, exist_ok=True)
    with open(f"{fantasy_week_folder}{file_name}", "w") as json_file:
        json.dump(matchup_data, json_file, indent=2)

def convert_totals_to_dict(stats: list):
    player_dict = dict()
    for statline in stats:
        player_dict[statline['name']] = statline
    return player_dict

def upload_data(data: list, table: str):
    upload_response = (
        supabase.table(table)
        .insert(data)
        .execute()
    )
    print(upload_response)

def update_data(data: list, table: str, column: str, id):
    update_response = (
        supabase.table(table)
        .update(data)
        .eq(column, id)
        .execute()
    )
    print(update_response)

def upsert_data(data: list, table: str):
    try:
        upsert_response = supabase.table(table).upsert(data).execute()
        print(upsert_response)
    except Exception as exception:
        return exception

def get_previous_day_players_data(matchup: int):
    response = supabase.table('fb_props').select('prop_id, live_value').eq('matchup_id', matchup).like('prop_id', '%/PLAYER SCORE').execute()
    player_to_live_score_list = dict(response)['data']
    player_to_live_score = dict()
    for metadata in player_to_live_score_list:
        player_to_live_score[metadata['prop_id'].split("/")[0]] = metadata['live_value']
    return player_to_live_score

def get_player_props_for_fantasy_teams(matchup: int):
    player_props = (supabase.table('fb_props')
                    .select('prop_id, matchup_id, day_id, point_value, main_prop_id, main_prop_odds, sub_prop_odds')
                    .eq('matchup_id', matchup)
                    .like('prop_id', f"%/{bet_type[4]}")
                    .execute())
    print(player_props)

def get_team_props_for_fantasy_teams(matchup: int):
    team_props = (supabase.table('fb_props')
                    .select('prop_id, matchup_id, day_id, point_value, main_prop_id, main_prop_odds, sub_prop_odds')
                    .eq('matchup_id', matchup)
                    .like('prop_id', f"%/{bet_type[3]}")
                    .execute())
    print(team_props)

def backfill_parlays():
    parlays_json_data = (supabase.table('parlays').select('*').execute())
    parlays = dict(parlays_json_data)['data']
    for parlay in parlays:
        fb_parlay = { 'parlay_id': parlay['parlay_id'], 'user_id': parlay['user_id'], 'matchup_id': parlay['matchup_id'], 'total_odds': parlay['total_odds'], 'payout': parlay['payout'], 'wager': parlay['wager'], 'is_winner': parlay['is_winner'], 'created_at': parlay['created_at'], 'expires_at': parlay['expires_at'], 'is_active': parlay['matchup_id'] == 6, 'day_id': 6}
        legs = parlay['legs']
        fb_legs = []
        index = 0
        for leg in legs:
            new_fb_leg = { 'parlay_id': parlay['parlay_id'], 'prop_id': leg['frontend_id'], 'matchup_id': parlay['matchup_id'], 'index': index, 'prop_text': leg['text'], 'day_id': 6, 'fantasy_team': leg['team'], 'prop_odds': leg['odds']}
            if parlay['matchup_id'] != 6:
                print(parlay['parlay_id'])
                new_fb_leg['did_hit'] = leg['didHit']
                new_fb_leg['live_value'] = leg['lastValue']
            index += 1
            fb_legs.append(new_fb_leg)
        # parlay_upload_response = supabase.table('fb_parlays').upsert(fb_parlay).execute()
        # legs_upload_response = supabase.table('fb_parlay_legs').upsert(fb_legs).execute()

def backfill_legs():
    legs_json_data = (supabase.table('legs').select('*').execute())
    leg_results = dict(legs_json_data)['data']
    all_results = []
    for result in leg_results:
        sql_result = { 'prop_id': result['id'], 'matchup_id': result['matchup_id'], 'day_id': 6, 'point_value': -1, 'main_prop_id': "LEGACY_DATA", 'live_value': result['point_value']}
        all_results.append(sql_result)
    leg_upload_response = supabase.table('fb_props').upsert(all_results).execute()

def update_parlay_legs_legacy():
    parlays_json_data = (supabase.table('parlays').select('*').execute())
    parlays = dict(parlays_json_data)['data']
    for parlay in parlays:
        legs = parlay['legs']
        for leg in legs:
            incorrect_frontend_id_tokens = leg['frontend_id'].split("/")
            if len(incorrect_frontend_id_tokens) == 2 and (incorrect_frontend_id_tokens[1].startswith("U") or incorrect_frontend_id_tokens[1].startswith("O")):
                print(leg['frontend_id'])
                over_under = incorrect_frontend_id_tokens[1][0:1]
                correct_id = incorrect_frontend_id_tokens[0] + "/" + over_under + "/" + bet_type[1]
                leg['frontend_id'] = correct_id
                print(leg['frontend_id'])
    parlay_upload_response = supabase.table('parlays').upsert(parlays).execute()

def backfill_matchup(matchup_id: int):
    matchup_json_data = (supabase.table('matchup').select('*').eq('id', matchup_id).execute())
    weekly_slate = dict(matchup_json_data)['data'][0]['weekly_slate']
    for matchup in weekly_slate:
        road = matchup['road']
        home = matchup['home']
        print(road)
        print(home)

def upload_parlays():
    #parlay_response = (supabase.table('fb_parlays').insert(parlays).execute())
    #print(parlay_response)
    None

def update_timestamps():
    parlay_data_response = (supabase.table('fb_parlays').select('*').execute())
    parlay_data = dict(parlay_data_response)['data']
    for parlay in parlay_data:
        created_time_object = datetime.fromtimestamp(parlay['created_at'] / 1000, timezone.utc)
        formatted_created_time = created_time_object.strftime('%Y-%m-%d %H:%M:%S')
        expired_time_object = datetime.fromtimestamp(parlay['expires_at'] / 1000, timezone.utc)
        formatted_expired_time = expired_time_object.strftime('%Y-%m-%d %H:%M:%S')
        parlay['created_at'] = str(formatted_created_time)
        parlay['expires_at'] = str(formatted_expired_time)
    return parlay_data

def get_power_ranking(team, league_size: int, standing_weight: dict):
    return None

def get_fantasy_season_team_metadata(league_id, year, swid, espn_s2):
    league = League(league_id=league_id, year=year, swid=swid, espn_s2=espn_s2)
    teams = league.standings()
    season_metadata = dict()
    for team in teams:
        metadata = dict()
        metadata['team_name'] = team.team_name
        metadata['division_id'] = team.division_id
        metadata['division_name'] = team.division_name
        metadata['points_for'] = team.points_for
        metadata['points_against'] = team.points_against
        metadata['standing'] = team.standing
        metadata['final_standing'] = team.final_standing
        metadata['wins'] = team.wins
        metadata['losses'] = team.losses
        metadata['matchups'] = team.schedule
        season_metadata[team.team_id] = metadata
    return season_metadata

def get_opp(matchup: Matchup, team_id):
    return matchup.home_team.team_id if matchup.home_team.team_id != team_id else matchup.away_team.team_id

def get_respective_sos(min_sos: int, max_sos: int, current_sos: int, opp_sos: int):
    range_of_sos = max_sos - min_sos
    opp_sos_to_max = int((max_sos - opp_sos) / range_of_sos)
    opp_sos_to_min = int((opp_sos - min_sos) / range_of_sos)
    current_sos_to_max = int((max_sos - current_sos) / range_of_sos)
    current_sos_to_min = int((current_sos - min_sos) / range_of_sos)
    if opp_sos_to_min == opp_sos_to_max and current_sos_to_max == current_sos_to_min:
        return 50
    elif opp_sos_to_max < current_sos_to_max:
        magnitude = current_sos_to_max - opp_sos_to_max
        return min(opp_sos + magnitude, 100)
    else:
        magnitude = current_sos_to_min - opp_sos_to_min
        return max(opp_sos - magnitude, 1)

def get_power_rankings(teams: list):
    power_ranking = dict()
    most_points_allowed = max(team['points_against'] for team in teams)
    min_points_allowed = min(team['points_against'] for team in teams)
    most_points_scored = max(team['points_for'] for team in teams)
    min_points_scored = min(team['points_for'] for team in teams)
    point_differentials = [(team['points_for'] - team['points_against']) for team in teams]
    max_point_differential = int(max(point_differentials))
    min_point_differential = int(min(point_differentials))
    old_min_point_differential = min_point_differential if min_point_differential >= 0 else int(-1 * min_point_differential)
    max_point_differential = max_point_differential if min_point_differential >= 0 else max_point_differential + old_min_point_differential
    min_point_differential = min_point_differential if min_point_differential >= 0 else min_point_differential + old_min_point_differential
    for team in teams:
        #print(f"{team['team_name']} Breakdown:")
        ranking_inverted = int(((len(teams) + 1 - team['power_ranking']) / len(teams)) * 100)
        season_length = team['wins'] + team['losses']
        win_percentage = int((team['wins'] / season_length) * 100)
        season_point_differential = int(team['points_for'] - team['points_against']) + old_min_point_differential
        #print(f"Season point differential relative location: min {min_point_differential} -> {season_point_differential} <- max {max_point_differential}")
        season_point_differential_adjusted = int(((season_point_differential - min_point_differential) / (max_point_differential - min_point_differential)) * 100)
        season_score_percentile = int(((team['points_for'] - min_points_scored) / (most_points_scored - min_points_scored)) * 100)
        season_allowed_percentile = int(((team['points_against'] - min_points_allowed) / (most_points_allowed - min_points_allowed)) * 100)
        #print(f"Ranking Percentile: {ranking_inverted}%\nWin Percentage: {win_percentage}%\nPoints Scored: {season_score_percentile}%\nPoints Allowed: {season_allowed_percentile}%\nPoint Differential: {season_point_differential_adjusted}%")
        ranking_inverted_weight = int((ranking_inverted / 100) * 20)
        win_percentage_weight = int((win_percentage / 100) * 15)
        points_scored_weight = int((season_score_percentile / 100) * 25)
        points_allowed_weight = int((season_allowed_percentile / 100) * 25)
        season_point_differential_weight = int((season_point_differential_adjusted / 100) * 15)
        raw_score = ranking_inverted_weight + win_percentage_weight + season_point_differential_weight + points_scored_weight + points_allowed_weight
        power_ranking[team['team_id']] = raw_score
        #print()
    ranked_by_score = [(k, v) for k, v in power_ranking.items()]
    ranked_by_score.sort(key= lambda tup: tup[1], reverse=True)
    team_id_to_metadata = dict((x['team_id'], x) for x in teams)
    ranked_by_score_ids = [tup[0] for tup in ranked_by_score]
    size = len(teams)
    for k in power_ranking:
        power_ranking[k] = power_ranking[k] + (size - ranked_by_score_ids.index(k))
    for k, v in ranked_by_score:
        team = team_id_to_metadata[k]
        print(f"#{team['power_ranking']} {team['team_name']} -> {power_ranking[k]}")
    print()
    return power_ranking

def create_sos_with_historical_context(teams: list, current_power_ranking: dict, historical_power_ranking: dict):
    sos = dict.fromkeys(current_power_ranking, 0)
    for team in teams:
        team_id = team['team_id']
        schedule = team['schedule']
        opp_ids = [get_opp(matchup, team_id) for matchup in schedule]
        opp_power_rankings = [int((current_power_ranking[opp_id] + (historical_power_ranking[opp_id] if opp_id in historical_power_ranking else current_power_ranking[opp_id])) / 2) for opp_id in opp_ids]
        opp_power_rankings.sort()
        #print(f"{team['team_name']}:")
        #print(opp_strengths)
        opp_total_strength = sum(opp_power_rankings)
        team_sos = int((opp_total_strength / (len(schedule) * 100)) * 100)
        #print()
        sos[team_id] = team_sos
    #print()
    return sos

def get_ordered_standings(season_metadata: dict, year: int):
    teams = []
    for team_id, metadata in season_metadata.items():
        teams.append({ 'team_id': team_id,
                       'team_name': metadata['team_name'],
                       'power_ranking': metadata['standing'] if year == 2026 else metadata['final_standing'],
                       'wins': metadata['wins'],
                       'losses': metadata['losses'],
                       'points_for': metadata['points_for'],
                       'points_against': metadata['points_against'],
                       'schedule': metadata['matchups']
                       })
    teams.sort(key=lambda  team: team['power_ranking'])
    return teams

def get_strength_of_schedule(league_id, swid, espn_s2):
    last_years_power_rankings = dict()
    for year in range(2023, 2026):
        season_data = get_fantasy_season_team_metadata(league_id, year, swid, espn_s2)
        ordered_teams = get_ordered_standings(season_data, year)
        previous_power_ranking = get_power_rankings(ordered_teams)
        if len(last_years_power_rankings) == 0:
            last_years_power_rankings = previous_power_ranking
        else:
            for team_id in previous_power_ranking:
                if team_id in last_years_power_rankings:
                    last_years_power_rankings[team_id] = int((previous_power_ranking[team_id] + last_years_power_rankings[team_id]) / 2)
                else:
                    last_years_power_rankings[team_id] = int((previous_power_ranking[team_id] + random.randint(40, 60)) / 2)
    this_seasons_data = get_fantasy_season_team_metadata(league_id, 2026, swid, espn_s2)
    ordered_teams = get_ordered_standings(this_seasons_data, 2026)
    this_years_power_ranking = get_power_rankings(ordered_teams)
    sos = create_sos_with_historical_context(ordered_teams, this_years_power_ranking, last_years_power_rankings)
    ranked_by_score = [(k, v) for k, v in sos.items()]
    ranked_by_score.sort(key=lambda tup: tup[1], reverse=True)
    team_id_to_metadata = dict((x['team_id'], x) for x in ordered_teams)
    for k, v in ranked_by_score:
        team = team_id_to_metadata[k]
        team['sos'] = sos[k]
        team_id_to_metadata[k] = team
        print(f"#{team['power_ranking']} {team['team_name']} -> {sos[k]}")
    return team_id_to_metadata


def main():
    league_id = int(os.getenv("ESPN_LEAGUE_ID"))
    swid = os.getenv("ESPN_SWID")
    espn_s2 = os.getenv("ESPN_S2_TOKEN")
    league = League(league_id=league_id,year=2026, swid=swid, espn_s2=espn_s2)
    ### CONSTANTS ###
    fantasy_week = league.currentMatchupPeriod
    day = get_days_since_monday()
    fantasy_week_folder = f"matchup_slates/matchup-{fantasy_week}/"
    print(league.currentMatchupPeriod)

    #teams_metadata = get_strength_of_schedule(league_id, swid, espn_s2)
    #this_seasons_data = get_fantasy_season_team_metadata(league_id, 2026, swid, espn_s2)
    #ordered_teams = get_ordered_standings(this_seasons_data, 2026)
    #this_years_sos = get_power_rankings(ordered_teams)

    #get_power_rankings(league_id, 2025, swid, espn_s2)
    #get_power_rankings(league_id, 2026, swid, espn_s2)

    # backfill_matchup(5)
    # update_parlay_legs_legacy()
    # backfill_parlays()
    # backfill_legs()
    # parlay_data = update_timestamps()
    # generate_test_slate_data(fantasy_week_folder, "parlay_data.json", parlay_data)
    # upload_parlays()

    ### TESTING ###

    # get_team_props_for_fantasy_teams(fantasy_week)

    # get_player_props_for_fantasy_teams(fantasy_week)

    # get_previous_day_players_data(fantasy_week)

    # Upload Teams
    # upload_teams(league, league_id)

    # Fetch and Generate Daily SQL Slate Data
    # prop_slate_data, team_data, players_data, players_last_game_data = generate_daily_slate_sql(league, league_id, False)

    # Fetch and Generate Prop Data
    # prop_data = get_completed_matchup_data(league, 4)

    # Output Opening SQL Slate Test Data
    #print(f"generating {fantasy_week_folder}opening_sql_slate")
    #generate_test_slate_data(fantasy_week_folder, "opening_sql_slate.json", prop_slate_data)

    # Output Daily SQL Slate Test Data
    # print(f"generating {fantasy_week_folder}day_{day}_sql_slate")
    # generate_test_slate_data(fantasy_week_folder, f"day_{day}_sql_slate.json", prop_slate_data)

    # Output Team SQL Test Data
    # print(f"generating {fantasy_week_folder}team_data")
    # generate_test_slate_data(fantasy_week_folder, "team_data.json", team_data)

    # Output Players SQL Test Data
    # print(f"generating {fantasy_week_folder}day_{day}_players_data")
    # generate_test_slate_data(fantasy_week_folder, f"day_{day}_players_data.json", players_data)

    ### PRODUCTION ###

    # Check matchup week
    # print(league.currentMatchupPeriod)

    # Fetch and Generate Opening SQL Slate Data
    prop_slate_data, team_data, players_data, players_last_game_data = generate_opening_slate_sql(league, league_id)
    #print(f"generating {fantasy_week_folder}opening_sql_slate")
    #generate_test_slate_data(fantasy_week_folder, "opening_sql_slate.json", prop_slate_data)
    #upsert_data(players_last_game_data, 'fb_player_last_game')
    #upsert_data(prop_slate_data, "fb_props")
    #upsert_data(team_data, "fb_fantasy_teams")
    #upsert_data(players_data, "fb_players")

    # Upload SQL daily lines
    prop_slate_data, team_data, players_data, players_last_game_data = generate_daily_slate_sql(league, league_id, True)
    #upsert_data(prop_slate_data, "fb_props")
    #upsert_data(team_data, "fb_fantasy_teams")
    #upsert_data(players_data, "fb_players")
    #upsert_data(players_last_game_data, 'fb_player_last_game')

    # Upload SQL completed lines
    # upload_completed_matchup_data(league, league_id, swid, espn_s2)

# Press the green button in the gutter to run the script.
if __name__ == '__main__':
    main()

# See PyCharm help at https://www.jetbrains.com/help/pycharm/
