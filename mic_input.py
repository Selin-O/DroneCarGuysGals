# mic_input.py
import sounddevice as sd
import numpy as np
import speech_recognition as sr
import io
from scipy.io.wavfile import write

recognizer = sr.Recognizer()

def listen_for_keyword(keyword_list=["interaction mode", "observing mode", "stop"]):
    """
    Listens for speech input for 5 seconds, transcribes it,
    and returns either the keyword (if found) or the full text.
    """
    print("🎧 Listening for voice commands...")
    fs = 16000  # sample rate
    duration = 5  # seconds of recording

    # record
    audio_data = sd.rec(int(duration * fs), samplerate=fs, channels=1, dtype='int16')
    sd.wait()

    # convert to wav-like buffer
    buf = io.BytesIO()
    write(buf, fs, audio_data)
    buf.seek(0)

    # process speech
    with sr.AudioFile(buf) as source:
        audio = recognizer.record(source)

    try:
        text = recognizer.recognize_google(audio).lower().strip()
        print("🗣️ Heard:", text)

        # check for any command keywords
        for keyword in keyword_list:
            if keyword in text:
                print(f"✅ Keyword detected: {keyword}")
                return keyword

        # 🔥 NEW: if no keyword, return the text (for conversation logging)
        return text

    except sr.UnknownValueError:
        print("❌ Could not understand audio.")
        return None
    except sr.RequestError as e:
        print("⚠️ Speech recognition error:", e)
        return None
