# Orchestrates flight, AI, vision, and voice for the Journalist Drone demo
# Author: Your Team
# Email: team@example.com
# Spire ID: 12345678

import time
import os
from . import flight
from . import ai
from . import vision
from . import voice
from . import controller
from .config import DEFAULT_TAKEOFF_ALT
from .utils.transcripts import append_line

TRANSCRIPT_PATH = "transcript.log"

def run_interview_cycle(cap):
    # 1) Capture frame
    img_path = vision.capture_frame(cap, out_path="scene.jpg")
    # 2) Ask Gemini to describe + craft question
    question = ai.describe_scene_and_ask_question(img_path)
    print(f"[main] Q: {question}")
    append_line(TRANSCRIPT_PATH, "Q: " + question)
    # 3) Speak
    voice.speak_tts(question)
    # 4) Listen + transcribe
    answer = voice.listen_and_transcribe()
    print(f"[main] A: {answer}")
    append_line(TRANSCRIPT_PATH, "A: " + answer)
    # 5) Follow-up
    follow = ai.followup_question_from_answer(answer)
    print(f"[main] Follow-up: {follow}")
    append_line(TRANSCRIPT_PATH, "Follow-up: " + follow)
    voice.speak_tts(follow)

def main():
    # Connect flight and camera
    v = flight.connect_vehicle()
    controller.init_joystick()

    # Takeoff for demo (set low alt for indoor/tethered)
    try:
        flight.arm_and_takeoff(DEFAULT_TAKEOFF_ALT)
    except Exception as e:
        print(f"[main] Takeoff failed or skipped: {e}")

    cap = vision.open_camera()

    print("[main] Ready. Toggle Interview Mode ON (RC ch7 >=1500 or joystick button). Ctrl+C to quit.")
    try:
        while True:
            if controller.interview_mode_enabled():
                run_interview_cycle(cap)
                time.sleep(1.0)  # brief pause
            else:
                # Idle / monitoring loop
                time.sleep(0.2)
    except KeyboardInterrupt:
        print("[main] Exiting...")
    finally:
        try:
            cap.release()
        except Exception:
            pass
        try:
            flight.safe_land()
        except Exception:
            pass

if __name__ == "__main__":
    main()
