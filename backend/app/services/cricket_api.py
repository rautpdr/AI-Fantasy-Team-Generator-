from dotenv import load_dotenv
import os
import requests



load_dotenv()


#read api from .env file
CRICKET_API_KEY = os.getenv("CRICKET_API_KEY")


#Base url to call cricket API
BASE_URL = "https://api.cricapi.com/v1"

# IPL 2026 Series ID — fetched from CricAPI dashboard
# This uniquely identifies the IPL 2026 tournament
# We hardcode this because the series ID never changes mid-season

IPL_SERIES_ID = "87c62aac-bc3c-4738-ab93-19da0690488f"


def get_ipl_matches():
    '''Fetches list of upcoming matches from cricket API'''

    #make a url
    #send a request to cricket API using url
    #catch the response
    #convert response to json
    #search for data key as crickapi wraps the actual data inside a "data" field in the response
    #filter only IPL matches from the list of matches

    url = f"{BASE_URL}/series_info?apikey={CRICKET_API_KEY}&id={IPL_SERIES_ID}"
    print(f"=== DEBUG: calling URL: {url[:80]}... ===")



    try:
        response = requests.get(url, timeout=15)
        print(f"=== DEBUG: status code: {response.status_code} ===")


        data = response.json()
        print(f"=== DEBUG: response keys: {list(data.keys())} ===")
        print(f"=== DEBUG: status field: {data.get('status')} ===")
        

        all_matches = data.get("data" , {}).get("matchList" , [])
        print(f"=== DEBUG: total matches in series: {len(all_matches)} ===")


        upcoming = [
            match for match in all_matches
            if not match.get("matchStarted" , False)
            and not match.get("matchEnded" , False)
        ]
        print(f"=== DEBUG: upcoming matches: {len(upcoming)} ===")
        return upcoming

    
    except requests.exceptions.Timeout:
        print("Request to Cricket API timed out.")
        return []
    
    except requests.exceptions.ConnectionError:
        print("Connection error occurred while connecting to Cricket API.")
        return []
    
    except Exception as e:
        print(f"An error occurred while fetching matches: {e}")
        return []


def get_match_squad(match_id:str):
    '''Fetches list of players from crickapi'''

    url = f"{BASE_URL}/match_squad?apikey={CRICKET_API_KEY}&id={match_id}"


    try:
        response = requests.get(url , timeout=15)
        data = response.json()

        return data.get("data", None)

    
    except Exception as e:
        print(f"An error occurred while fetching match players: {e}")
        return None
        


def get_match_info(match_id:str):
    '''Fetches detaile match info'''

    url = f"{BASE_URL}/match_info?apikey={CRICKET_API_KEY}&id={match_id}"

    try:
        response = requests.get(url, timeout=15)
        data = response.json()

        return data.get("data", None)

    except Exception as e:
        print(f"An error occurred while fetching match info: {e}")
        return None



