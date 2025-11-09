# subject_tracking.py
import sys, os, io, time, json
sys.path.append(os.path.dirname(__file__))  # allow local imports from src/
from mic_input import listen_for_keyword

import cv2
import numpy as np
from pupil_apriltags import Detector
from dotenv import load_dotenv
from elevenlabs import ElevenLabs
from pydub import AudioSegment
import simpleaudio as sa
import requests

# -------- Optional drone imports (runs fine without a drone) --------
try:
    from dronekit import connect, VehicleMode
except Exception:
    connect = None
    VehicleMode = None

# ===================== Config & Clients =====================
load_dotenv()
GEMINI_API_KEY  = os.getenv("GEMINI_API_KEY")
ELEVEN_API_KEY  = os.getenv("ELEVEN_API_KEY")

if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY missing in .env")
if not ELEVEN_API_KEY:
    raise RuntimeError("ELEVEN_API_KEY missing in .env")

GEMINI_URL = f"https://generativelanguage.googleapis.com/v1/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
voice_client = ElevenLabs(api_key=ELEVEN_API_KEY)

# ===================== AprilTag / Camera Settings =====================
CAM_INDEX = 0
detector = Detector(families="tag36h11")
TAG_SIZE_M = 0.16
DESIRED_DISTANCE_M = 1.0
FOCAL_LENGTH_PX = 700
CENTER_TOL_PX = 40

# ===================== Drone Connection =====================
vehicle = None
ALTITUDE_TARGET_M = 1.2
ARM_AT_START = False

def safe_override(channel, value):
    if vehicle:
        try:
            vehicle.channels.overrides[channel] = value
        except Exception as e:
            print(f"⚠️ Override failed ({channel}={value}):", e)
    else:
        print(f"🟡 [SIM] {channel} -> {value}")

def clear_overrides():
    if vehicle:
        try:
            vehicle.channels.overrides = {}
        except Exception as e:
            print("⚠️ Clear overrides failed:", e)
    else:
        print("🟡 [SIM] clear overrides")

def try_connect_drone():
    global vehicle
    if connect is None:
        print("ℹ️ DroneKit not available — skipping vehicle connection.")
        return
    try:
        print("🔌 Connecting to drone...")
        vehicle = connect('/dev/ttyAMA0', baud=57600, wait_ready=True)
        print("✅ Drone connected.")
    except Exception as e:
        print(f"⚠️ Drone not connected — camera-only mode. ({e})")
        vehicle = None

# ===================== Speech Helpers =====================
def tts_play(text: str):
    if not text:
        return
    try:
        audio_stream = voice_client.text_to_speech.convert(
            voice_id="21m00Tcm4TlvDq8ikWAM",
            model_id="eleven_multilingual_v2",
            text=text
        )
        audio_bytes = b"".join(audio_stream)
        seg = AudioSegment.from_file(io.BytesIO(audio_bytes), format="mp3")
        play_obj = sa.play_buffer(seg.raw_data, seg.channels, seg.sample_width, seg.frame_rate)
        play_obj.wait_done()
    except Exception as e:
        print("🎧 ElevenLabs error:", e)

def gemini_complete(prompt: str) -> str:
    try:
        payload = {"contents": [{"parts": [{"text": prompt}]}]}
        resp = requests.post(GEMINI_URL, json=payload, timeout=30)
        data = resp.json()
        cands = data.get("candidates", [])
        if not cands:
            return ""
        parts = cands[0].get("content", {}).get("parts", [])
        if not parts:
            return ""
        return parts[0].get("text", "").strip()
    except Exception as e:
        print("⚠️ Gemini error:", e)
        return ""

# ===================== Main =====================
mode = "idle"
conversation_log = ""

def main():
    global mode, conversation_log

    try_connect_drone()
    cap = cv2.VideoCapture(CAM_INDEX)
    if not cap.isOpened():
        raise RuntimeError("Could not open camera.")
    print("🎥 Camera initialized. Press 'q' to quit.")
    print("🎙️ Say 'observing mode' or 'interaction mode' (say 'stop' to idle).")

    while True:
        # ✅ Live camera feed always showing
        ret, frame = cap.read()
        if not ret:
            continue

        # --- APRILTAG DETECTION LOGIC ---
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        detections = detector.detect(gray)

        if len(detections) > 0:
            for det in detections:
                (cX, cY) = det.center
                cv2.circle(frame, (int(cX), int(cY)), 8, (0, 255, 0), -1)
                cv2.putText(frame, f"Tag ID: {det.tag_id}", (int(cX) - 20, int(cY) - 20),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

                frame_center = (frame.shape[1] / 2, frame.shape[0] / 2)
                offset_x = cX - frame_center[0]
                offset_y = cY - frame_center[1]

                print(f"🎯 Detected Tag {det.tag_id} | Offset X={offset_x:.1f}, Y={offset_y:.1f}")

                if abs(offset_x) < CENTER_TOL_PX and abs(offset_y) < CENTER_TOL_PX:
                    print("✅ Tag centered.")
                    safe_override('yaw', 1500)
                elif offset_x < -CENTER_TOL_PX:
                    print("⬅️ Move Left")
                    safe_override('yaw', 1400)
                elif offset_x > CENTER_TOL_PX:
                    print("➡️ Move Right")
                    safe_override('yaw', 1600)
                elif offset_y < -CENTER_TOL_PX:
                    print("⬆️ Move Up")
                    safe_override('throttle', 1600)
                elif offset_y > CENTER_TOL_PX:
                    print("⬇️ Move Down")
                    safe_override('throttle', 1400)
        else:
            cv2.putText(frame, "No AprilTags detected", (30, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

        # --- SHOW CAMERA FEED ---
        cv2.imshow("Drone Camera", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

        # --- VOICE COMMAND LISTENING ---
        keyword = listen_for_keyword(["observing mode", "interaction mode", "stop"])

        if keyword == "interaction mode":
            print("🔁 Switching directly to INTERACTION mode...")
            mode = "interaction"

        # --- OBSERVATION MODE ---
        if keyword == "observing mode":
            if keyword == "interaction mode":
                print("🔁 Switching directly to INTERACTION mode...")
                mode = "interaction"

            mode = "observing"
            print("👂 Entering OBSERVATION mode — listening and recording your speech...")

            while mode == "observing":
                print("debugging 1", mode)
                heard = listen_for_keyword([])  # continuous transcription
                if heard:
                    lower_text = heard.lower().strip()
                    conversation_log += lower_text + " "
                    print("🧾 Transcript:", conversation_log.strip())

                    # 🚨 instant switch if phrase detected in same speech
                    if "interaction mode" in lower_text:
                        print("🔁 Detected 'interaction mode' inside live speech!")
                        mode = "interaction"
                        print("debugging 3", mode)
                        continue  # ✅ instantly exit observation loop and jump to Gemini section
                    elif "stop" in lower_text:
                        print("🛑 Detected 'stop' inside live speech.")
                        mode = "idle"
                        break

                # 👂 second-level keyword listener (in case silence)
                command = listen_for_keyword(["interaction mode", "stop"])
                if command:
                    if command == "interaction mode":
                        print("🔁 Heard 'interaction mode' separately.")
                        mode = "interaction"
                        print("debugging 2", mode)
                        continue  # ✅ instantly trigger interaction mode section
                    elif command == "stop":
                        print("🛑 Heard 'stop' separately.")
                        mode = "idle"
                        break
                    else:
                        # ✅ If it's just normal speech, keep recording
                        conversation_log += " " + command
                        print("🧾 Continuing transcript:", conversation_log.strip()[-300:])
                        command = listen_for_keyword(["interaction mode", "stop"])
                print("debugging 4", mode)

            # ✅ add this to persist text BEFORE moving to interaction mode
            if mode == "interaction":
                print(f"📄 Transcript captured ({len(conversation_log.split())} words).")

        print("debugging 5", mode)

        # --- INTERACTION MODE ---
        if mode == "interaction":
            word_count = len(conversation_log.split())
            print(f"📄 Transcript captured ({word_count} words).")
            if word_count == 0:
                print("⚠️ No transcript data found! Try speaking in observation mode first.")
                mode = "idle"
                continue

            print("💬 Entering INTERACTION mode — generating interview questions...")
            print("🧾 Transcript preview:", conversation_log.strip()[-300:])

            prompt = (
                "You are a thoughtful journalist drone. Based on the following transcript, "
                "generate 3 short, natural, emotionally engaging follow-up questions as if "
                "you’re interviewing them. Keep them under 15 words each.\n\n"
                f"Transcript:\n{conversation_log.strip()}\n\nQuestions:"
            )

            print("📡 Sending transcript to Gemini...")
            payload = {"contents": [{"parts": [{"text": prompt}]}]}
            try:
                resp = requests.post(GEMINI_URL, json=payload, timeout=30)
                data = resp.json()
                candidates = data.get("candidates", [])
                if candidates:
                    questions_text = candidates[0]["content"]["parts"][0]["text"].strip()
                else:
                    questions_text = ""
            except Exception as e:
                print("⚠️ Gemini API error:", e)
                questions_text = ""

            if not questions_text:
                print("⚠️ Gemini returned no questions.")
                mode = "idle"
                continue

            print("\n🧠 Gemini Questions:\n", questions_text)

            questions = [
                q.strip("1234567890.:-) ") for q in questions_text.split("\n")
                if q.strip()
            ]

            for q in questions:
                print(f"🎤 Drone asks: {q}")
                tts_play(q)
                print("🎧 Listening for your answer...")
                answer = listen_for_keyword([])

                if answer:
                    print("🗣️ You said:", answer)
                    conversation_log += " " + answer

            print("✅ Interaction complete. Returning to idle mode.")
            mode = "idle"

    clear_overrides()
    cap.release()
    cv2.destroyAllWindows()
    if vehicle:
        try:
            vehicle.close()
        except Exception:
            pass

if __name__ == "__main__":
    main()
