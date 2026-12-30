"""Simulacao de input (mouse/teclado) via Win32 API (ctypes)."""

import ctypes
import time


class INPUT(ctypes.Structure):
    class _INPUT(ctypes.Union):
        class MOUSEINPUT(ctypes.Structure):
            _fields_ = [
                ("dx", ctypes.c_long),
                ("dy", ctypes.c_long),
                ("mouseData", ctypes.c_ulong),
                ("dwFlags", ctypes.c_ulong),
                ("time", ctypes.c_ulong),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
            ]
        class KEYBDINPUT(ctypes.Structure):
            _fields_ = [
                ("wVk", ctypes.c_ushort),
                ("wScan", ctypes.c_ushort),
                ("dwFlags", ctypes.c_ulong),
                ("time", ctypes.c_ulong),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
            ]
        _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT)]
    _anonymous_ = ("_input",)
    _fields_ = [("type", ctypes.c_ulong), ("_input", _INPUT)]

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_ABSOLUTE = 0x8000
KEYEVENTF_KEYUP = 0x0002


def _send(inputs):
    n = len(inputs)
    arr = (INPUT * n)(*inputs)
    ctypes.windll.user32.SendInput(n, arr, ctypes.sizeof(INPUT))


def move_mouse(x, y, absolute=True):
    if absolute:
        sw = ctypes.windll.user32.GetSystemMetrics(0)
        sh = ctypes.windll.user32.GetSystemMetrics(1)
        ax = int(x * 65535 / sw)
        ay = int(y * 65535 / sh)
        inp = INPUT()
        inp.type = INPUT_MOUSE
        inp.mi.dx = ax
        inp.mi.dy = ay
        inp.mi.dwFlags = MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE
        _send([inp])
    else:
        inp = INPUT()
        inp.type = INPUT_MOUSE
        inp.mi.dx = x
        inp.mi.dy = y
        inp.mi.dwFlags = MOUSEEVENTF_MOVE
        _send([inp])


def click(x=None, y=None, button="left"):
    if x is not None and y is not None:
        move_mouse(x, y)
        time.sleep(0.05)
    down_flag = MOUSEEVENTF_LEFTDOWN
    up_flag = MOUSEEVENTF_LEFTUP
    if button == "right":
        down_flag = 0x0008
        up_flag = 0x0010
    inp_down = INPUT()
    inp_down.type = INPUT_MOUSE
    inp_down.mi.dwFlags = down_flag
    inp_up = INPUT()
    inp_up.type = INPUT_MOUSE
    inp_up.mi.dwFlags = up_flag
    _send([inp_down, inp_up])


def key_press(vk):
    inp_down = INPUT()
    inp_down.type = INPUT_KEYBOARD
    inp_down.ki.wVk = vk
    inp_up = INPUT()
    inp_up.type = INPUT_KEYBOARD
    inp_up.ki.wVk = vk
    inp_up.ki.dwFlags = KEYEVENTF_KEYUP
    _send([inp_down])
    time.sleep(0.05)
    _send([inp_up])


def key_hold(vk, duration=1.0):
    inp_down = INPUT()
    inp_down.type = INPUT_KEYBOARD
    inp_down.ki.wVk = vk
    _send([inp_down])
    time.sleep(duration)
    inp_up = INPUT()
    inp_up.type = INPUT_KEYBOARD
    inp_up.ki.wVk = vk
    inp_up.ki.dwFlags = KEYEVENTF_KEYUP
    _send([inp_up])


def type_text(text):
    for ch in text:
        vk = ord(ch.upper()) if ch.isalpha() else 0
        if vk:
            key_press(vk)


def get_screen_size():
    sw = ctypes.windll.user32.GetSystemMetrics(0)
    sh = ctypes.windll.user32.GetSystemMetrics(1)
    return sw, sh


def simulate_gameplay(duration=10, on_log=None):
    """Simula jogabilidade: movimento WASD, cliques, mouse look."""
    log = on_log or (lambda m: None)
    log("Simulando jogabilidade por " + str(duration) + "s...")
    sw, sh = get_screen_size()
    cx, cy = sw // 2, sh // 2
    end = time.time() + duration
    step = 0
    while time.time() < end:
        step += 1
        # Mouse look: pequeno movimento circular
        import math
        angle = step * 0.3
        dx = int(math.cos(angle) * 20)
        dy = int(math.sin(angle) * 10)
        move_mouse(cx + dx, cy + dy)
        time.sleep(0.1)
        # WASD rotation
        if step % 4 == 0:
            key_hold(0x57, 0.3)  # W
        elif step % 4 == 1:
            key_hold(0x41, 0.3)  # A
        elif step % 4 == 2:
            key_hold(0x53, 0.3)  # S
        else:
            key_hold(0x44, 0.3)  # D
        # Clique periodico
        if step % 8 == 0:
            click(cx, cy)
        time.sleep(0.2)
    log("Simulacao de jogabilidade concluida.")
