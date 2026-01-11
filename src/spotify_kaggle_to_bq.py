"""
Spotify + Kaggle ETL Script
------------------------------------
1. Fetches an artist's albums and tracks from Spotify.
2. Joins those tracks with the Kaggle Spotify dataset (audio features).
3. Prepares a combined DataFrame for upload to BigQuery.
"""

import os
import base64
import time
import json
import requests
import pandas as pd
from dotenv import load_dotenv
from requests import post, get
import kagglehub
from google.cloud import bigquery


# ============================================================
# 1. Setup & Spotify Authentication
# ============================================================

load_dotenv()
CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")

def get_spotify_token():
    """Obtain Spotify access token using client credentials."""
    auth_str = f"{CLIENT_ID}:{CLIENT_SECRET}"
    auth_bytes = auth_str.encode("utf-8")
    auth_base64 = base64.b64encode(auth_bytes).decode("utf-8")

    url = "https://accounts.spotify.com/api/token"
    headers = {
        "Authorization": "Basic " + auth_base64,
        "Content-Type": "application/x-www-form-urlencoded"
    }
    data = {"grant_type": "client_credentials"}
    result = post(url, headers=headers, data=data)

    if result.status_code != 200:
        raise Exception("Failed to get token: " + result.text)

    return result.json()["access_token"]


def get_auth_header(token):
    """Return the Bearer header for Spotify requests."""
    return {"Authorization": "Bearer " + token}


# ============================================================
# 2. Spotify API Functions
# ============================================================

def search_artist(token, artist_name):
    """Search Spotify for an artist and return the first match."""
    url = "https://api.spotify.com/v1/search"
    headers = get_auth_header(token)
    params = {"q": artist_name, "type": "artist", "limit": 1}

    result = get(url, headers=headers, params=params)
    items = result.json().get("artists", {}).get("items", [])

    if not items:
        print("No artist found.")
        return None
    return items[0]


def get_artist_albums(token, artist_id):
    """Retrieve all albums and singles for an artist."""
    url = f"https://api.spotify.com/v1/artists/{artist_id}/albums"
    headers = get_auth_header(token)
    params = {"include_groups": "album,single", "limit": 50}

    result = get(url, headers=headers, params=params)
    albums = result.json().get("items", [])
    unique_albums = {album["name"]: album for album in albums}.values()
    return list(unique_albums)


def get_album_tracks(token, album_id):
    """Retrieve all tracks from an album."""
    url = f"https://api.spotify.com/v1/albums/{album_id}/tracks"
    headers = get_auth_header(token)
    result = get(url, headers=headers)
    return result.json().get("items", [])


# ============================================================
# 3. Kaggle Dataset Loading
# ============================================================

def load_kaggle_dataset():
    """Download and load the Kaggle Spotify dataset with audio features."""
    print("\n📦 Downloading Kaggle dataset...")
    path = kagglehub.dataset_download("mrmorj/dataset-of-songs-in-spotify")
    file_path = os.path.join(path, "genres_v2.csv")
    kaggle_df = pd.read_csv(file_path)
    print("✅ Loaded Kaggle dataset:", kaggle_df.shape)
    return kaggle_df


# ============================================================
# 4. Main ETL Execution
# ============================================================

def run_pipeline(artist_name):
    """Fetch Spotify data for an artist and enrich with Kaggle audio features."""
    token = get_spotify_token()
    artist = search_artist(token, artist_name)
    if not artist:
        raise ValueError("Artist not found.")

    artist_id = artist["id"]
    albums = get_artist_albums(token, artist_id)

    all_tracks = []
    print(f"\n🎧 Fetching tracks for {artist_name} ({len(albums)} albums)...")

    for album in albums:
        album_name = album["name"]
        release_date = album.get("release_date")
        tracks = get_album_tracks(token, album["id"])

        for track in tracks:
            track_id = track["id"]
            track_name = track["name"]
            all_tracks.append({
                "spotify_id": track_id,
                "track_name": track_name,
                "album_name": album_name,
                "artist_name": artist_name,
                "release_date": release_date
            })

        time.sleep(0.2)  # gentle rate limiting

    print(f"\n✅ Retrieved {len(all_tracks)} tracks from Spotify.")
    return pd.DataFrame(all_tracks)


# ============================================================
# 5. Combine & Prepare for BigQuery
# ============================================================

def combine_with_kaggle(api_df, kaggle_df):
    """Left join Spotify API data with Kaggle features."""
    print("\n🔗 Joining with Kaggle dataset...")

    # Kaggle uses 'id' as Spotify ID — rename for join
    kaggle_df = kaggle_df.rename(columns={"id": "spotify_id"})

    merged_df = api_df.merge(kaggle_df, on="spotify_id", how="left")

    print("✅ Merged dataset shape:", merged_df.shape)
    return merged_df


# ============================================================
# 6. Run Everything
# ============================================================
def upload_to_bigquery(df: pd.DataFrame, dataset_id: str, table_name: str):
    client = bigquery.Client()
    table_id = f"{client.project}.{dataset_id}.{table_name}"

    job_config = bigquery.LoadJobConfig(
        write_disposition="WRITE_TRUNCATE"  # overwrite each run
    )

    job = client.load_table_from_dataframe(df, table_id, job_config=job_config)
    job.result()

    print(f"✅ Uploaded {len(df):,} rows to {table_id}")


if __name__ == "__main__":
    artist_name = "Drake"  # Change to another artist if you wish

    # 1️⃣ Load Kaggle dataset
    kaggle_df = load_kaggle_dataset()

    # 2️⃣ Get artist data from Spotify
    api_df = run_pipeline(artist_name)

    # 3️⃣ Join both datasets
    combined_df = combine_with_kaggle(api_df, kaggle_df)

    import os

    # Force output folder
    out_dir = r"C:\Waseem\spotify-ETL"
    out_path = os.path.join(out_dir, "spotify_combined.csv")

    combined_df.to_csv(out_path, index=False)
    
    upload_to_bigquery(
    combined_df,
    dataset_id="SpotifyETL",
    table_name="drake_enriched"
    )

    print("\n💾 CSV successfully written to:")
    print(out_path)

    # 4️⃣ Save to CSV
    #combined_df.to_csv("spotify_combined.csv", index=False)
    #print("\n💾 Saved combined dataset as 'spotify_combined.csv'")
