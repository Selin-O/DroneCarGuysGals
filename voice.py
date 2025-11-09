# Audio I/O: ElevenLabs TTS playback + mic transcription
from typing import Optional
import io

from pydub import AudioSegment
import simpleaudio as sa
import speech_recognition as sr

from elevenlabs import generate as eleven_generate
from elevenlabs import set_api_key as eleven_set_key

from .config import ELEVENLABS_API_KEY, VOICE_NAME, VOICE_MODEL, INPUT_DEVICE_INDEX

# Configure ElevenLabs
if ELEVENLABS_API_KEY:
    eleven_set_key(ELEVENLABS_API_KEY)
else:
    print("[voice] Warning: ELEVENLABS_API_KEY not set. TTS disabled.")

_recognizer = sr.Recognizer()

def speak_tts(text: str):
    """Synthesize with ElevenLabs and play via simpleaudio."""
    if not ELEVENLABS_API_KEY:
        print(f"[voice] (TTS disabled) Would say: {text}")
        return
    audio_bytes = eleven_generate(text=text, voice=VOICE_NAME, model=VOICE_MODEL)
    # Convert to WAV PCM using pydub
    seg = AudioSegment.from_file(io.BytesIO(audio_bytes), format="mp3")
    wav_buf = io.BytesIO()
    seg.export(wav_buf, format="wav")
    wav_data = wav_buf.getvalue()
    play_obj = sa.play_buffer(wav_data[44:],  # skip WAV header if needed
                              num_channels=seg.channels,
                              bytes_per_sample=seg.sample_width,
                              sample_rate=seg.frame_rate)
    play_obj.wait_done()

def listen_and_transcribe(timeout: Optional[float] = 6.0, phrase_time_limit: Optional[float] = 8.0) -> str:
    """Capture audio from default mic and transcribe using Google Web API by default."""
    with sr.Microphone() as source:
        _recognizer.adjust_for_ambient_noise(source, duration=0.5)
        print("[voice] Listening...")
        audio = _recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
    try:
        text = _recognizer.recognize_google(audio)
        print(f"[voice] Heard: {text}")
        return text
    except sr.UnknownValueError:
        return "(inaudible)"
    except Exception as e:
        return f"(transcription_error: {e})"
