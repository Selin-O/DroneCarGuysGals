# Control sources: RC channel toggle via DroneKit OR joystick via pygame
from .config import JOYSTICK_ENABLED, JOYSTICK_TALK_BUTTON_INDEX, INTERVIEW_TOGGLE_CHANNEL
from .flight import rc_channel_value
import pygame

_joystick_ready = False

def init_joystick():
    global _joystick_ready
    if not JOYSTICK_ENABLED:
        return
    pygame.init()
    pygame.joystick.init()
    if pygame.joystick.get_count() == 0:
        print("[controller] No joystick detected.")
        return
    js = pygame.joystick.Joystick(0)
    js.init()
    print(f"[controller] Joystick initialized: {js.get_name()}")
    _joystick_ready = True

def interview_mode_enabled() -> bool:
    # Prefer joystick if enabled
    if JOYSTICK_ENABLED and _joystick_ready:
        pygame.event.pump()
        js = pygame.joystick.Joystick(0)
        pressed = js.get_button(JOYSTICK_TALK_BUTTON_INDEX) == 1
        if pressed:
            return True
        # fallthrough to RC if not pressed
    # RC channel switch
    val = rc_channel_value(INTERVIEW_TOGGLE_CHANNEL)
    if val >= 1500:
        return True
    return False
