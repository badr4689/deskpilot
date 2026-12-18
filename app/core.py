"""Skydive Dyalna core: screenshot + mouse/keyboard actions on Windows.

Design rules learned the hard way:
- Focus the target window and VERIFY it is foreground before typing.
- Clicks go through SendInput with absolute normalized coordinates
  (mouse_event + SetCursorPos proved unreliable in Chrome).
- Typed text is never logged.
"""
import ctypes
import subprocess
import time
from ctypes import wintypes

user32 = ctypes.windll.user32

MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_WHEEL = 0x0800
MOUSEEVENTF_ABSOLUTE = 0x8000
MOUSEEVENTF_VIRTUALDESK = 0x4000


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG), ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class INPUT(ctypes.Structure):
    class _U(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT)]

    _anonymous_ = ("u",)
    _fields_ = [("type", wintypes.DWORD), ("u", _U)]


def _send_mouse(flags, x=0, y=0, data=0):
    inp = INPUT(type=0)
    inp.mi = MOUSEINPUT(dx=x, dy=y, mouseData=data, dwFlags=flags, time=0,
                        dwExtraInfo=None)
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))


def screen_size():
    return user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)


def screenshot(path):
    from PIL import ImageGrab
    img = ImageGrab.grab()
    img.convert("RGB").save(path, "JPEG", quality=72)
    return img.size


def move(x, y):
    w, h = screen_size()
    nx = int(x * 65535 / max(w - 1, 1))
    ny = int(y * 65535 / max(h - 1, 1))
    _send_mouse(MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK, nx, ny)
    time.sleep(0.08)


def click(x, y, button="left", times=1):
    move(x, y)
    down = MOUSEEVENTF_RIGHTDOWN if button == "right" else MOUSEEVENTF_LEFTDOWN
    up = MOUSEEVENTF_RIGHTUP if button == "right" else MOUSEEVENTF_LEFTUP
    for _ in range(times):
        _send_mouse(down)
        time.sleep(0.07)
        _send_mouse(up)
        time.sleep(0.15)


def scroll(x, y, delta):
    move(x, y)
    _send_mouse(MOUSEEVENTF_WHEEL, data=delta)


def type_text(text):
    """Paste via clipboard: reliable for Arabic/Darija/accents."""
    import pyperclip
    old = None
    try:
        old = pyperclip.paste()
    except Exception:
        pass
    pyperclip.copy(text)
    time.sleep(0.1)
    key("ctrl+v")
    time.sleep(0.2)
    if old:
        try:
            pyperclip.copy(old)
        except Exception:
            pass


def key(combo):
    import pyautogui
    parts = [p.strip().lower() for p in combo.split("+")]
    pyautogui.hotkey(*parts)


def focus(app):
    """Bring app window to foreground and verify. Raises if it fails,
    so callers never type into the wrong window."""
    ps = f"""
$proc = Get-Process {app} -ErrorAction SilentlyContinue |
        Where-Object {{ $_.MainWindowHandle -ne 0 }} | Select-Object -First 1
if (-not $proc) {{ throw 'no window' }}
Add-Type @"
using System; using System.Runtime.InteropServices;
public class W {{
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern void keybd_event(byte v, byte s, uint f, IntPtr e);
}}
"@
$hwnd = $proc.MainWindowHandle
[W]::ShowWindow($hwnd, 9) | Out-Null
[W]::keybd_event(0x12, 0, 0, [IntPtr]::Zero)
[W]::keybd_event(0x12, 0, 2, [IntPtr]::Zero)
[W]::SetForegroundWindow($hwnd) | Out-Null
Start-Sleep -Milliseconds 300
if ([W]::GetForegroundWindow() -ne $hwnd) {{ throw 'not foreground' }}
'ok'
"""
    out = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps],
        capture_output=True, text=True, timeout=30,
    )
    if "ok" not in out.stdout:
        raise RuntimeError(f"focus failed for {app}: {out.stderr.strip()}")


def open_app(target):
    subprocess.Popen(target, shell=True)


def run_action(a):
    kind = a["action"]
    if kind == "click":
        click(a["x"], a["y"])
    elif kind == "double_click":
        click(a["x"], a["y"], times=2)
    elif kind == "right_click":
        click(a["x"], a["y"], button="right")
    elif kind == "move":
        move(a["x"], a["y"])
    elif kind == "type":
        type_text(a["text"])
    elif kind == "key":
        key(a["keys"])
    elif kind == "scroll":
        scroll(a["x"], a["y"], a["delta"])
    elif kind == "wait":
        time.sleep(min(a["ms"], 30000) / 1000)
    elif kind == "open":
        open_app(a["target"])
    elif kind == "focus":
        focus(a["app"])
    elif kind == "screenshot":
        pass
    else:
        raise ValueError(f"unknown action: {kind}")
