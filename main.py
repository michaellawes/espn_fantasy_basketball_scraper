# This is a sample Python script.
import os
import random
import json
#import schedule
#import time
#import logging

from supabase import create_client, Client
from espn_api.basketball import League, Matchup
import pandas as pd

from dateutil.relativedelta import relativedelta, MO

from datetime import datetime, date
from pytz import timezone

url = "https://vecwfeahuxfawlcwqmem.supabase.co"
key = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InZlY3dmZWFodXhmYXdsY3dxbWVtIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NjI4NzI0NzIsImV4cCI6MjA3ODQ0ODQ3Mn0.xiUbCC-ADbX6Ul_tkLIAH8fwWLhhz_F3v1TKheMYELk"
supabase: Client = create_client(url, key)

response = supabase.auth.sign_in_with_password({ "email": "mjalawes@gmail.com", "password": "supabaseauthbetting" })

if response:
    supabase.auth.set_session(response.session.access_token, response.session.refresh_token)

# Constants
bet_type = ['SPREAD BETTING', 'TOTAL POINTS', 'MONEYLINE']
status_type = ['ACTIVE', 'DAY_TO_DAY', 'OUT']
status_multiplier = {'ACTIVE': 1, 'DAY_TO_DAY': 0.67, 'OUT': 0, 'OVERPERFORM': 1.15, 'UNDERPERFORM': 0.85}
tz = timezone('EST')

todays_date = date.today()
last_monday = todays_date + relativedelta(weekday=MO(-1))
next_monday = todays_date + relativedelta(weekday=MO(1))

# Formatting
def make_record(wins, losses):
    return str(wins) + "-" + str(losses)

# Opening Slate
def generate_total_points_prop(away_pf: int, home_pf: int, matchup_week: int):
    return int((away_pf / matchup_week) + (home_pf / matchup_week)) + .5

def generate_spread_prop(away_pf: int, home_pf: int, away_ag: int, home_ag: int, matchup_week: int):
    return int(abs(((home_ag / matchup_week) - (away_pf / matchup_week)) + ((away_ag / matchup_week) - (home_pf / matchup_week)) / 2)) + .5

def moneyline(home_team, away_team, matchup_week: int):
    home_odds = -110
    away_odds = -110
    home_team_wins = home_team.wins
    away_team_wins = away_team.wins
    home_team_total_scored = home_team.points_for
    away_team_total_scored = away_team.points_for
    home_team_total_allowed = home_team.points_against
    away_team_total_allowed = away_team.points_against
    if home_team_wins != away_team_wins:
        record_weight = (away_team_wins - home_team_wins) * random.randint(50, 250)
        scored_weight = (((away_team_total_scored - home_team_total_scored) + (home_team_total_allowed - away_team_total_allowed)) / 2) + record_weight
        home_odds = scored_weight
        away_odds = (-1 * scored_weight) + abs(record_weight)
    else:
        variance = (((home_team_total_scored - away_team_total_scored) + (home_team_total_allowed - away_team_total_allowed )) / matchup_week) / matchup_week
        if variance > 100:
            home_odds -= int(random.randint(50, int(variance) - 50))
            away_odds -= int(random.randint(50, int(variance) - 50))
    return [int(home_odds), int(away_odds)]

def get_opening_slate(league: League):
    current_week = league.currentMatchupPeriod
    current_matchups = league.scoreboard(current_week)
    matchup_data = []
    for current_matchup in current_matchups:
        # Get team information
        home_team = current_matchup.home_team
        away_team = current_matchup.away_team

        # Initialize props with team metadata
        away_team_props = {"icon": away_team.logo_url, "name": away_team.team_name,
                           "record": make_record(away_team.wins, away_team.losses), "color": "text-white"}
        home_team_props = {"icon": home_team.logo_url, "name": home_team.team_name,
                           "record": make_record(home_team.wins, home_team.losses), "color": "text-black"}

        # Calculate matchup specific numbers
        spread = generate_spread_prop(away_team.points_for, home_team.points_for, away_team.points_against,
                                      home_team.points_against, current_week)
        total_points = generate_total_points_prop(away_team.points_for, home_team.points_for, current_week)
        home_moneyline, away_moneyline = moneyline(home_team, away_team, current_week)

        # Append away team prop data
        away_team_props['spread'] = {"text": "+" + str(spread), "odds": -110}
        away_team_props['points'] = {"text": "O " + str(total_points), "odds": -110}
        away_team_props['moneyline'] = {"text": "", "odds": away_moneyline}

        # Append home team prop_data
        home_team_props['spread'] = {"text": "-" + str(spread), "odds": -110}
        home_team_props['points'] = {"text": "U " + str(total_points), "odds": -110}
        home_team_props['moneyline'] = {"text": "", "odds": home_moneyline}

        # Add matchup data
        matchup = { "road": away_team_props, "home": home_team_props }
        matchup_data.append(matchup)
    return { "id": current_week, "is_done": False, "weekly_slate": matchup_data }

# Daily Slate
def get_days_since_monday():
    return ((datetime.now(tz).today().weekday() - 1) % 7) + 1

def get_weekly_average(points_this_week: float, total_points: float, weeks_completed: int):
    if not weeks_completed:
        return total_points
    return round((total_points - points_this_week) / weeks_completed, 2)

def daily_spread(home_score: float, away_score: float, home, away, matchup_week: int):
    # Spread should look at points scored by this point
    home_average_week_total = get_weekly_average(home_score, home.points_for, matchup_week - 1)
    away_average_week_total = get_weekly_average(away_score, away.points_for, matchup_week - 1)

    days_passed = get_days_since_monday()

    # Calculate expected point totals by this point in the week
    expected_home_points = round(home_average_week_total / 7, 2) * days_passed
    expected_away_points = round(away_average_week_total / 7, 2) * days_passed

    # Calculate expected spread if matchup ended today
    expected_differential = round(expected_away_points - expected_home_points, 2)

    # Calculate live spread if matchup ended today
    live_differential = round(away_score - home_score, 2)

    spread = max(abs(live_differential), abs(expected_differential)) if home_score > expected_home_points and away_score < expected_away_points else min(abs(live_differential), abs(expected_differential))
    return int(spread) + 0.5

def get_historical_total_points(home_score: int, away_score: int, home, away, matchup_week: int):
    # Get historical weekly total averages for both teams
    home_average_week_total = get_weekly_average(home_score, home.points_for, matchup_week - 1)
    away_average_week_total = get_weekly_average(away_score, away.points_for, matchup_week - 1)

    days_passed = get_days_since_monday()
    days_left = 7 - days_passed

    # Calculate the expected number of points by this point in the week
    home_historical_daily_average = round(home_average_week_total / 7, 2)
    expected_home_points_to_date = home_historical_daily_average * days_passed

    away_historical_daily_average = round(away_average_week_total / 7, 2)
    expected_away_points_to_date = away_historical_daily_average * days_passed

    # Get the live average points scored daily by this point in the week
    home_live_daily_average = home_score / days_passed
    away_live_daily_average = away_score / days_passed

    # Calculate the expected remaining average points a day based on whether team is over/underperforming historical data
    home_expected_remaining_average = max(home_live_daily_average,
                                          home_historical_daily_average) if home_score > expected_home_points_to_date else min(home_live_daily_average, home_historical_daily_average)
    away_expected_remaining_average = max(away_live_daily_average,
                                          away_historical_daily_average) if away_score > expected_away_points_to_date else min(
        away_live_daily_average, away_historical_daily_average)

    # Calculate expected remaining total points scored for matchup and combine with current scores
    home_weight = abs((home_score - expected_home_points_to_date)) * (-1 if home_score > expected_home_points_to_date else .5)
    away_weight = abs((away_score - expected_away_points_to_date)) * (-1 if away_score > expected_away_points_to_date else .5)
    home_expected_remaining_total = home_expected_remaining_average * days_left + home_weight
    away_expected_remaining_total = away_expected_remaining_average * days_left + away_weight
    #print(f"{home.team_name}) -> {home_score} + {home_expected_remaining_total} + ({home_weight})")
    #print(f"{away.team_name}) -> {away_score} + {away_expected_remaining_total} + ({away_weight})")
    expected_total = int(home_score + away_score + home_expected_remaining_total + away_expected_remaining_total) + .5
    #print(f"{home.team_name} v {away.team_name}) O/U {expected_total}")
    return expected_total

def get_projected_total_points(matchup: Matchup):
    away_remaining_projected, home_remaining_projected = get_matchup_scores_based_on_player_data(matchup, date.today())
    return int(away_remaining_projected + home_remaining_projected + matchup.home_final_score + matchup.away_final_score) + .5

def clean_up_odds(odds: int):
    if abs(odds) < 100:
        return (-1 if odds < 0 else 1) * (abs(odds) + 100)
    return odds

def daily_moneyline(home_score: int, away_score: int, home, away, matchup_week: int):
    home_odds = -110
    away_odds = -110
    weight = 25
    away_multiplier = 1
    home_multiplier = 1

    # Get how the expected points scored and against by this day in the matchup
    days_passed = get_days_since_monday()
    expected_home_team_total_to_date = round(((home.points_for - home_score) / (matchup_week - 1)) / 7,2) * days_passed
    expected_away_team_total_to_date = round(((away.points_for - away_score) / (matchup_week - 1)) / 7,2) * days_passed
    if away_score > home_score:
        if abs(away_score - home_score) < 51:
            #print(f"{away.team_name} {int(clean_up_odds(away_odds))} | {home.team_name} {int(clean_up_odds(home_odds))}")
            return [int(clean_up_odds(home_odds) + random.randint(0,10)), int(clean_up_odds(away_odds) + random.randint(0,10))]
        else:
            if away_score > expected_away_team_total_to_date:
                away_multiplier += (abs(away_score - expected_away_team_total_to_date) // 25) + 1
            if home_score > expected_home_team_total_to_date:
                home_multiplier -= (abs(home_score - expected_home_team_total_to_date) // 25) + 1
            else:
                home_multiplier += ((expected_home_team_total_to_date - home_score) // 25) + 1
            away_odds = -75 - abs(weight * away_multiplier) + random.randint(0, 10)
            home_odds = 75 + abs(weight * home_multiplier) + random.randint(0, 10)
    elif away_score < home_score:
        if abs(away_score - home_score) < 26:
            #print(f"{away.team_name} {int(clean_up_odds(away_odds))} | {home.team_name} {int(clean_up_odds(home_odds))}")
            return [int(clean_up_odds(home_odds) + random.randint(0,10)), int(clean_up_odds(away_odds) + random.randint(0,10))]
        else:
            if home_score > expected_home_team_total_to_date:
                home_multiplier += (abs(home_score - expected_home_team_total_to_date) // 20) + 1
            if away_score > expected_away_team_total_to_date:
                away_multiplier -= (abs(away_score - expected_away_team_total_to_date) // 25) + 1
            else:
                away_multiplier += ((expected_away_team_total_to_date - away_score) // 20) + 1
            home_odds = -75 - abs(weight * home_multiplier) + random.randint(0, 10)
            away_odds = 125 + abs(weight * away_multiplier) + random.randint(0, 10)
            #print(f"{away.team_name} -> 125 + {abs(weight * away_multiplier)} + C")
    elif abs(home_score - away_score) < 51:
        #print(f"{away.team_name} {int(clean_up_odds(away_odds))} | {home.team_name} {int(clean_up_odds(home_odds))}")
        return [int(clean_up_odds(home_odds) + random.randint(0,10)), int(clean_up_odds(away_odds) + random.randint(0,10))]
    #print(f"{away.team_name} {int(clean_up_odds(away_odds))} | {home.team_name} {int(clean_up_odds(home_odds))}")
    return [int(clean_up_odds(home_odds)), int(clean_up_odds(away_odds))]

def get_daily_slate(league: League):
    current_week = league.currentMatchupPeriod
    current_matchups = league.scoreboard(current_week)
    matchup_data = []
    for current_matchup in current_matchups:
        # Get team information
        home_team = current_matchup.home_team
        away_team = current_matchup.away_team

        # Initialize props with team metadata
        away_team_props = {"icon": away_team.logo_url, "name": away_team.team_name,
                           "record": make_record(away_team.wins, away_team.losses), "color": "text-white"}
        home_team_props = {"icon": home_team.logo_url, "name": home_team.team_name,
                           "record": make_record(home_team.wins, home_team.losses), "color": "text-black"}

        # Calculate matchup specific numbers for this day
        spread = daily_spread(current_matchup.home_final_score, current_matchup.away_final_score, home_team, away_team,
                              current_week)

        historical_total_points = get_historical_total_points(current_matchup.home_final_score, current_matchup.away_final_score, home_team,
                                          away_team, current_week)

        projected_total_points = get_projected_total_points(current_matchup)

        total_points = int((historical_total_points + projected_total_points) / 2) + .5

        home_moneyline, away_moneyline = daily_moneyline(current_matchup.home_final_score,
                                                         current_matchup.away_final_score, home_team, away_team,
                                                         current_week)

        # Append away team prop data
        away_team_props['spread'] = {"text": "+" + str(spread), "odds": -110}
        away_team_props['points'] = {"text": "O " + str(total_points), "odds": -110}
        away_team_props['moneyline'] = {"text": "", "odds": away_moneyline}

        # Append home team prop_data
        home_team_props['spread'] = {"text": "-" + str(spread), "odds": -110}
        home_team_props['points'] = {"text": "U " + str(total_points), "odds": -110}
        home_team_props['moneyline'] = {"text": "", "odds": home_moneyline}

        # Add matchup data
        matchup = {"road": away_team_props, "home": home_team_props}
        matchup_data.append(matchup)
    return {"id": current_week, "is_done": False, "weekly_slate": matchup_data}

# Previous Slate
def get_completed_matchup_data(league: League):
    last_week = league.currentMatchupPeriod - 1
    previous_matchups = league.scoreboard(last_week)
    prop_data = []
    for previous_matchup in previous_matchups:
        home_team = previous_matchup.home_team
        away_team = previous_matchup.away_team
        home_score = previous_matchup.home_final_score
        away_score = previous_matchup.away_final_score
        winner = previous_matchup.winner
        home_name = home_team.team_name
        away_name = away_team.team_name
        # if -, leg value should be ge this for home cover and leg value should be le this for away cover. if +, away cover won outright
        spread = round(away_score - home_score, 2) + 0.005
        total_points = round(home_score + away_score, 2) + 0.005
        home_team_moneyline = 1 if winner == "HOME" else 0
        away_team_moneyline = home_team_moneyline ^ 1
        prop_data.append({ "id": home_name + "-" + bet_type[0], "matchup_id": last_week, "point_value": spread })
        prop_data.append({ "id": away_name + "-" + bet_type[0], "matchup_id": last_week, "point_value": spread })
        prop_data.append({"id": away_name + " v " + home_name + "-" + bet_type[1], "matchup_id": last_week, "point_value": total_points })
        prop_data.append({"id": home_name + "-" + bet_type[2], "matchup_id": last_week, "point_value": home_team_moneyline })
        prop_data.append({"id": away_name + "-" + bet_type[2], "matchup_id": last_week, "point_value": away_team_moneyline })
    return prop_data

def upload_previous_slate_props(previous_slate):
    try:
        bulk_response = (supabase.table("legs").insert(previous_slate).execute())
        return bulk_response
    except Exception as exception:
        return exception

# Upload
def upload_opening_slate(opening_slate):
    opening_slate_response = supabase.table("matchup").insert(opening_slate).execute()
    print(opening_slate_response)

def complete_previous_slate(previous_slate, previous_matchup: int):
    previous_slate_response = (supabase.table("matchup")
                .update({"is_done": True})
                .eq('id', previous_matchup)
                .execute())
    print(previous_slate_response)
    print(upload_previous_slate_props(previous_slate))


def upload_daily_slate(daily_slate: json, matchup_id):
    daily_slate_response = (
        supabase.table("matchup")
        .update(daily_slate)
        .eq('id', matchup_id)
        .execute()
    )
    print(daily_slate_response)

def daily():
    print("this would run daily")

def weeklys():
    print("this would run weekly")

#schedule.every().hour.do(weeklys)
#schedule.every(2).minutes.do(daily)

def is_within_dates(previous: date, upcoming: date, current: date):
    return previous <= current < upcoming


def get_schedule(player_schedule: dict, is_injured: bool):
    if is_injured:
        return []
    dates_playing = player_schedule.values()
    current_schedule = [metadata['date'].date() for metadata in dates_playing if is_within_dates(last_monday, next_monday, metadata['date'].date())]
    return current_schedule

def get_remaining_schedule(dates_schedule: list, start_date: date):
    return [game_day for game_day in dates_schedule if game_day >= start_date.today()]

def process_roster(roster: list) -> list:
    players = []
    for player in roster:
        name = player.name
        player_schedule = player.schedule
        status = player.injuryStatus
        is_injured = player.injured
        avg = player.avg_points
        projected_avg = player.projected_avg_points if player.projected_avg_points != 0 else avg
        schedule_for_week = get_schedule(player_schedule, is_injured)
        players.append({'name': name, 'status': status, 'avg_points': avg, 'projected_avg': projected_avg, 'schedule': schedule_for_week})
    return players

def get_multiplier(status: str, avg_points: float, projected_avg: float):
    if status == 'ACTIVE':
        if avg_points > projected_avg:
            return 'OVERPERFORM'
        elif int(abs(projected_avg - avg_points)) < 3:
            return status
        else:
            return 'UNDERPERFORM'
    return status

def get_player_matchup_data(player: dict):
    avg = round(status_multiplier[get_multiplier(player['status'], player['avg_points'], player['projected_avg'])] * player['avg_points'], 2)
    days_playing = [i.strftime("%Y-%m-%d") for i in get_remaining_schedule(player['schedule'], date.today())]
    return dict.fromkeys(days_playing, avg)

def get_matchup_scores_based_on_player_data(matchup: Matchup, start_date: date):
    # Retrieve remaining days in matchup
    days_left = [i.strftime("%Y-%m-%d") for i in pd.date_range(start=start_date, end=next_monday)][:-1 or None]

    # Build map of player points on each day
    home_matchup_data = dict()
    away_matchup_data = dict()
    for day in days_left:
        home_matchup_data[day] = []
        away_matchup_data[day] = []

    home_roster = process_roster(matchup.home_team.roster)
    away_roster = process_roster(matchup.away_team.roster)

    for player in home_roster:
        player_schedule = get_player_matchup_data(player)
        for day, points_scored in player_schedule.items():
            points_that_day = home_matchup_data[day]
            points_that_day.append(points_scored)
            home_matchup_data[day] = points_that_day

    home_total = 0
    for player_points in home_matchup_data.values():
         home_total += sum(sorted(player_points, reverse=True)[:10])

    for player in away_roster:
        player_schedule = get_player_matchup_data(player)
        for day, points_scored in player_schedule.items():
            points_that_day = away_matchup_data[day]
            points_that_day.append(points_scored)
            away_matchup_data[day] = points_that_day

    away_total = 0
    for player_points in away_matchup_data.values():
        away_total += sum(sorted(player_points, reverse=True)[:10])

    return [round(away_total, 2), round(home_total, 2)]


def generate_test_slate_data(fantasy_week_folder: str, file_name:str, matchup_data):
    does_exist = os.path.exists(fantasy_week_folder)
    if not does_exist:
        os.makedirs(fantasy_week_folder, exist_ok=True)
    with open(f"{fantasy_week_folder}{file_name}", "w") as json_file:
        json.dump(matchup_data, json_file, indent=2)


def main():
    # Use a breakpoint in the code line below to debug your script.
    league = League(league_id=889646124,year=2026, swid="12450025-6983-4E0D-9B66-05E3E9F83FB4", espn_s2="AECrRX0Ay5vDS8Lo8gyDBIRvZggKO8q0Np8wpO7oxR%2BjG2jShLsCtA8qoLo3OWALzBmhiLlvurVLsvhtmmEwFgQuw6hTHfvhub9cZQD3Ix9A0h6PK4s88YZOOdkx%2B5f2aM91iAACtKbsBH06SOeYatURoKbb2ym%2B7cZ8nbo0RacxvNco753CyPlkdMsA5EnWBcJ6t47ByRBoTqqYIVeDIZCbcppO8OKMhkJSqUYxm%2B9M7sBK8rCzXjvmqnXXDO8A5ct4FIjzq2IThpaFNH3kICJbU0wmJqBoMHIaMxAnQQ2mvg%3D%3D")

    # Upload opening lines
    # upload_opening_slate(get_opening_slate(league))

    # Upload daily slate lines
    # upload_daily_slate(get_daily_slate(league), league.currentMatchupPeriod)

    # Upload previous slate results
    # complete_previous_slate(get_completed_matchup_data(league), league.currentMatchupPeriod - 1)

    ### TESTING ###

    ### CONSTANTS ###
    # fantasy_week = league.currentMatchupPeriod
    # day = get_days_since_monday()
    # fantasy_week_folder = f"matchup_slates/matchup-{fantasy_week}/"

    # Fetch and Generate Opening Slate Data
    # matchup_data = get_opening_slate(league)

    # Fetch and Generate Daily Slate Data
    # matchup_data = get_daily_slate(league)

    # Output Opening Slate Test Data
    # generate_test_slate_data(fantasy_week_folder, f"opening_slate.json", matchup_data)

    # Output Daily Slate Test Data
    # generate_test_slate_data(fantasy_week_folder, f"day_{day}_slate.json", matchup_data)

# Press the green button in the gutter to run the script.
if __name__ == '__main__':
    main()

# See PyCharm help at https://www.jetbrains.com/help/pycharm/
