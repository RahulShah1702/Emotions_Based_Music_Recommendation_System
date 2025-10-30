import streamlit as st
import pandas as pd
import tempfile
import os
import sqlite3
import json
import time
from collections import defaultdict
from emotion_text import detect_emotion_from_text
from emotion_speech import detect_emotion_from_speech
from emotion_face import detect_emotion_from_image
from recommend import recommend_songs

# --- Page Configuration ---
st.set_page_config(page_title="Emotion-Based Music Recommender", layout="centered")

# --- Database Setup ---
if 'conn' not in st.session_state:
    st.session_state.conn = sqlite3.connect("user_data.db", check_same_thread=False)
    st.session_state.cursor = st.session_state.conn.cursor()
    st.session_state.cursor.execute('''CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password TEXT)''')
    st.session_state.cursor.execute('''CREATE TABLE IF NOT EXISTS playlists (username TEXT, song TEXT)''')
    st.session_state.conn.commit()

conn = st.session_state.conn
cursor = st.session_state.cursor

# --- Authentication ---
def login_or_register():
    st.sidebar.title("🔐 Welcome")
    auth_mode = st.sidebar.radio("Select", ["Login", "Register"])

    username = st.sidebar.text_input("Username")
    password = st.sidebar.text_input("Password", type="password")

    if auth_mode == "Register":
        if st.sidebar.button("Register"):
            if not username or not password:
                st.sidebar.error("Please enter both a username and password.")
                return
            cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
            if cursor.fetchone():
                st.sidebar.error("Username already exists.")
            else:
                cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
                conn.commit()
                st.sidebar.success("Registration successful! Please log in.")

    if auth_mode == "Login":
        if st.sidebar.button("Login"):
            if not username or not password:
                st.sidebar.error("Please enter both a username and password.")
                return
            cursor.execute("SELECT * FROM users WHERE username = ? AND password = ?", (username, password))
            if cursor.fetchone():
                st.session_state['logged_in'] = True
                st.session_state['username'] = username
                st.sidebar.success(f"Welcome back, {username} 👋")
                st.rerun()
            else:
                st.sidebar.error("Invalid username or password.")

if 'logged_in' not in st.session_state or not st.session_state['logged_in']:
    login_or_register()
    st.stop()

# --- Logout ---
if st.sidebar.button("🚪 Logout"):
    st.session_state.clear()
    st.rerun()

# --- App Title ---
st.title("🎶 Emotion-Based Music Recommender")
st.markdown(f"Welcome, **{st.session_state['username']}** 👋")

if 'recommendations' not in st.session_state:
    st.session_state['recommendations'] = pd.DataFrame()

# --- Playlist Handling ---
def add_to_playlist(song):
    song_json = json.dumps(song)
    cursor.execute("SELECT * FROM playlists WHERE username = ? AND song = ?", (st.session_state['username'], song_json))
    if cursor.fetchone():
        st.info("Already in playlist")
    else:
        cursor.execute("INSERT INTO playlists (username, song) VALUES (?, ?)", (st.session_state['username'], song_json))
        conn.commit()
        with st.empty():
            st.success(f"Added \"{song['title']}\" to your playlist")
            time.sleep(2)
            st.empty()
        st.session_state['page'] = 'Playlist'
        st.rerun()

def remove_from_playlist(song):
    song_json = json.dumps(song)
    cursor.execute("DELETE FROM playlists WHERE username = ? AND song = ?", (st.session_state['username'], song_json))
    conn.commit()
    st.success(f"Removed \"{song['title']}\" from your playlist")

def play_song(file_path):
    if os.path.exists(file_path):
        with open(file_path, 'rb') as audio_file:
            st.audio(audio_file.read(), format='audio/mp3')
    else:
        st.warning("Audio file not found.")

def show_recommendations():
    if 'recommendations' not in st.session_state or st.session_state['recommendations'].empty:
        return

    recs = st.session_state['recommendations']
    st.subheader("🎧 Recommended Songs:")

    if 'current_playing' not in st.session_state:
        st.session_state['current_playing'] = -1

    for idx, row in recs.iterrows():
        st.markdown(f"**{row['title']}** by *{row['artist']}* ({row['genre']})")

        if idx == st.session_state['current_playing']:
            play_song(os.path.join('songs', row['url']))

        if st.button(f"Add {row['title']} to Playlist", key=f"add_{idx}"):
            add_to_playlist(row.to_dict())

        if st.button(f"Play {row['title']}", key=f"play_{idx}"):
            st.session_state['current_playing'] = idx
            st.rerun()

# --- Navigation ---
page = st.sidebar.selectbox("Navigate", ["Home", "Playlist"])

if page == "Home":
    input_mode = st.radio("Choose input type", ["Text", "Voice", "Facial Expression"])

    if input_mode == "Text":
        user_text = st.text_input("How are you feeling?", value=st.session_state.get("last_input_text", ""))
        if st.button("Detect Emotion"):
            if user_text:
                emotion = detect_emotion_from_text(user_text)
                st.session_state['last_input_text'] = user_text
                st.session_state['last_emotion'] = emotion

    if input_mode == "Voice":
        if st.button("Record Voice and Detect"):
            emotion, speech_text = detect_emotion_from_speech()
            st.session_state['last_input_text'] = speech_text
            st.session_state['last_emotion'] = emotion

    if input_mode == "Facial Expression":
        uploaded_file = st.file_uploader("Upload a face image", type=["jpg", "png", "jpeg"])
        if uploaded_file and st.button("Detect Emotion from Face"):
            with tempfile.NamedTemporaryFile(delete=False) as temp:
                temp.write(uploaded_file.read())
                img_path = temp.name
            emotion = detect_emotion_from_image(img_path)
            st.session_state['last_emotion'] = emotion
            os.remove(img_path)

    if 'last_emotion' in st.session_state:
        st.success(f"Detected Emotion: **{st.session_state['last_emotion']}**")

        # --- NEW: Let user confirm or correct the detected emotion ---
        emotion_options = ["love", "joy", "sadness", "anger", "fear", "calm", "gratitude"]  # You can customize this list
        corrected_emotion = st.selectbox(
            "If the emotion detected is wrong, select the correct emotion:",
            options=[st.session_state['last_emotion']] + [e for e in emotion_options if e != st.session_state['last_emotion']]
        )

        # Save corrected emotion back
        st.session_state['corrected_emotion'] = corrected_emotion

        # Log the corrected emotion
        st.write(f"Corrected Emotion: {st.session_state['corrected_emotion']}")

        # Now use the corrected emotion to get song recommendations
        df = pd.read_csv("songs.csv")
        available_languages = df['language'].dropna().unique()
        available_artists = df['artist'].dropna().unique()

        selected_language = st.selectbox("Select Language (optional)", [""] + list(available_languages))
        selected_artist = st.selectbox("Select Artist (optional)", [""] + list(available_artists))

        if st.button("Get Recommendations"):
            lang = selected_language if selected_language else None
            art = selected_artist if selected_artist else None
            st.session_state['recommendations'] = recommend_songs(st.session_state['corrected_emotion'], lang, art)

        show_recommendations()

elif page == "Playlist":
    st.header("📂 Your Playlist")
    cursor.execute("SELECT song FROM playlists WHERE username = ?", (st.session_state['username'],))
    rows = cursor.fetchall()
    if rows:
        playlist_by_emotion = defaultdict(list)
        for (song_json,) in rows:
            song = json.loads(song_json)
            playlist_by_emotion[song.get('emotion', 'unknown')].append(song)

        for emotion, songs in playlist_by_emotion.items():
            st.subheader(f"🧠 {emotion.capitalize()} Playlist")
            for idx, song in enumerate(songs):
                st.markdown(f"**{song['title']}** by *{song['artist']}* ({song['genre']})")
                play_song(os.path.join('songs', song['url']))
                if st.button(f"Remove from Playlist", key=f"remove_{emotion}_{idx}"):
                    remove_from_playlist(song)
                    st.rerun()
    else:
        st.info("Your playlist is empty.")

# --- End of app.py ---
