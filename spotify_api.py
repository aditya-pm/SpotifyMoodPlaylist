# http://127.0.0.1:8000/static/index.html

import base64
import requests
from fastapi import FastAPI, Request, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from emotion import Emotion

CLIENT_ID = "ca58de8db6e24ef8b4c65b22d4b5b7ff"
CLIENT_SECRET = "35dd849226da4e5f9d7b31676a6ca79f"
REDIRECT_URI = "http://localhost:8000/callback"
SCOPE = "user-library-read playlist-modify-public playlist-modify-private"

access_token = ""

app = FastAPI()
emotion_analyzer = Emotion(1)

app.mount("/static", StaticFiles(directory="static"), name="static")

emotion_to_genre = {
    "joy": "pop",
    "love": "romance",
    "sadness": "acoustic",
    "anger": "rock",
    "fear": "ambient",
    "surprise": "electronic",
}


def encode_client_credentials():
    client_credentials = f"{CLIENT_ID}:{CLIENT_SECRET}"
    return base64.b64encode(client_credentials.encode("utf-8")).decode("utf-8")


@app.get("/")
def home():
    return "Go to /login endpoint to initiate spotify oauth."


@app.get("/login")
def login():
    spotify_auth_url = (
        f"https://accounts.spotify.com/authorize?client_id={CLIENT_ID}&response_type=code"
        f"&redirect_uri={REDIRECT_URI}&scope={SCOPE}&state=randomstate"
    )
    return RedirectResponse(url=spotify_auth_url)


@app.get("/callback")
def callback(request: Request):
    global access_token
    code = request.query_params.get("code")
    if not code:
        raise HTTPException(status_code=400, detail="Authorization code not received!")

    # Exchange the authorization code for an access token
    token_data = exchange_code_for_token(code)
    access_token = token_data["access_token"]

    return RedirectResponse(
        url=f"http://localhost:8000/static/index.html?access_token={access_token}"
    )


# Function to exchange the authorization code for an access token
def exchange_code_for_token(code: str):
    token_url = "https://accounts.spotify.com/api/token"
    token_headers = {"Authorization": f"Basic {encode_client_credentials()}"}
    token_payload = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": REDIRECT_URI,
    }

    response = requests.post(token_url, data=token_payload, headers=token_headers)

    if response.status_code == 200:
        return response.json()
    else:
        raise HTTPException(
            status_code=response.status_code, detail="Failed to exchange code for token"
        )


@app.get("/user-info")
def user_info():
    if access_token == "":
        raise HTTPException(status_code=401, detail="User not authenticated")

    headers = {
        "Authorization": f"Bearer {access_token}",
    }

    response = requests.get("https://api.spotify.com/v1/me", headers=headers)

    if response.status_code == 200:
        user_info = response.json()
        return user_info
    else:
        raise HTTPException(
            status_code=response.status_code, detail="Failed to fetch user info"
        )


@app.get("/generate-playlist/")
def generate_playlist(
    user_input: str = Query(..., description="User input for emotion analysis")
):
    emotion = emotion_analyzer.classifier_one(user_input)[0][0]["label"]  # top emotion
    genre = emotion_to_genre[emotion]

    songs = search_songs(genre, access_token)

    if not songs:
        raise HTTPException(status_code=400, detail="No songs found for this genre")

    # Step 4: Get user ID
    user_id = get_user_id(access_token)

    # Step 5: Create playlist
    playlist_id = create_playlist(user_id, genre, access_token)

    # Step 6: Add songs to playlist
    track_ids = [song["id"] for song in songs]
    add_songs_to_playlist(playlist_id, track_ids, access_token)

    return {
        "emotion": emotion,
        "genre": genre,
        "playlist_id": playlist_id,
        "playlist_url": f"https://open.spotify.com/playlist/{playlist_id}",
        "songs": songs,
    }


def search_songs(genre: str, access_token: str):
    search_url = f"https://api.spotify.com/v1/search"
    headers = {"Authorization": f"Bearer {access_token}"}
    params = {"q": genre, "type": "track", "limit": 20}

    response = requests.get(search_url, headers=headers, params=params)
    print(response.status_code, response.text)

    if response.status_code == 200:
        tracks = response.json()["tracks"]["items"]
        return [
            {
                "name": track["name"],
                "artist": track["artists"][0]["name"],
                "id": track["id"],
            }
            for track in tracks
        ]
    else:
        raise HTTPException(
            status_code=response.status_code, detail="Failed to fetch songs"
        )


def get_user_id(access_token: str):
    url = "https://api.spotify.com/v1/me"
    headers = {"Authorization": f"Bearer {access_token}"}

    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        return response.json()["id"]
    else:
        raise HTTPException(
            status_code=response.status_code, detail="Failed to get user ID"
        )


def create_playlist(user_id: str, genre: str, access_token: str):
    url = f"https://api.spotify.com/v1/users/{user_id}/playlists"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }
    payload = {
        "name": f"{genre.capitalize()} Vibes",
        "description": f"A playlist based on your mood: {genre}",
        "public": True,
    }

    response = requests.post(url, json=payload, headers=headers)
    if response.status_code == 201:
        return response.json()["id"]
    else:
        raise HTTPException(
            status_code=response.status_code, detail="Failed to create playlist"
        )


def add_songs_to_playlist(playlist_id: str, track_ids: list[str], access_token: str):
    url = f"https://api.spotify.com/v1/playlists/{playlist_id}/tracks"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }
    payload = {"uris": [f"spotify:track:{track_id}" for track_id in track_ids]}

    response = requests.post(url, json=payload, headers=headers)
    if response.status_code == 201:
        return {"message": "Songs added successfully"}
    else:
        raise HTTPException(
            status_code=response.status_code, detail="Failed to add songs to playlist"
        )
