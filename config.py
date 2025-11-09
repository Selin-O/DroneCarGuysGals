import os
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "")

DRONE_CONNECTION = os.getenv("DRONE_CONNECTION", "udp:127.0.0.1:14550")
DEFAULT_TAKEOFF_ALT = float(os.getenv("DEFAULT_TAKEOFF_ALT", "1.5"))

INTERVIEW_TOGGLE_CHANNEL = int(os.getenv("INTERVIEW_TOGGLE_CHANNEL", "7"))
JOYSTICK_ENABLED = os.getenv("JOYSTICK_ENABLED", "false").lower() == "true"
JOYSTICK_TALK_BUTTON_INDEX = int(os.getenv("JOYSTICK_TALK_BUTTON_INDEX", "0"))

INPUT_DEVICE_INDEX = os.getenv("INPUT_DEVICE_INDEX", "default")
OUTPUT_DEVICE_INDEX = os.getenv("OUTPUT_DEVICE_INDEX", "default")

VOICE_NAME = os.getenv("VOICE_NAME", "Rachel")
VOICE_MODEL = os.getenv("VOICE_MODEL", "eleven_multilingual_v2")

CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", "0"))
FRAME_INTERVAL_SECONDS = float(os.getenv("FRAME_INTERVAL_SECONDS", "2.5"))
