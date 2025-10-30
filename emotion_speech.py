import speech_recognition as sr
from emotion_text import detect_emotion_from_text

def speech_to_text():
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        print("Speak now...")
        audio = recognizer.listen(source)
        try:
            text = recognizer.recognize_google(audio)
            return text
        except sr.UnknownValueError:
            return "Sorry, I couldn't understand that."
        except sr.RequestError:
            return "Speech service unavailable."

def detect_emotion_from_speech():
    text = speech_to_text()
    return detect_emotion_from_text(text), text
