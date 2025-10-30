from deepface import DeepFace

def detect_emotion_from_image(img_path):
    analysis = DeepFace.analyze(img_path=img_path, actions=['emotion'])
    return analysis[0]['dominant_emotion']
