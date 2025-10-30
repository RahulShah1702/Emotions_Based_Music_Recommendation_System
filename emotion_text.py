from transformers import pipeline

# Force PyTorch to avoid TensorFlow-related import errors in Python 3.11+
emotion_classifier = pipeline(
    "text-classification",
    model="j-hartmann/emotion-english-distilroberta-base",
    return_all_scores=True,
    framework="pt"
)

def detect_emotion_from_text(text):
    result = emotion_classifier(text)[0]
    result.sort(key=lambda x: x['score'], reverse=True)
    return result[0]['label']
