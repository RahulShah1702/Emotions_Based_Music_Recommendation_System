# recommend.py
import pandas as pd

def recommend_songs(emotion, language=None, artist=None):
    # Load the dataset
    df = pd.read_csv("songs.csv")

    # Clean column data
    df['emotion'] = df['emotion'].str.strip().str.lower()
    df['language'] = df['language'].str.strip().str.lower()
    df['artist'] = df['artist'].str.strip().str.lower()

    # Filter based on emotion
    filtered = df[df['emotion'] == emotion.lower()]

    # Further filter if language selected
    if language:
        filtered = filtered[filtered['language'] == language.lower()]

    # Further filter if artist selected
    if artist:
        filtered = filtered[filtered['artist'] == artist.lower()]

    return filtered
