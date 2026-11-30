import ctypes, ctypes.wintypes, atexit, math

def get_position() -> tuple[int, int]:
    """Return the mouse position as (x, y)."""
    point = ctypes.wintypes.POINT()
    user32.GetCursorPos(ctypes.byref(point))

    return point.x, point.y

def get_color(x: int, y: int) -> tuple[int, int, int]:
    """Return the colour of the pixel at x, y as (r, g, b), each 0 to 255."""
    colour = gdi32.GetPixel(screen_device_context, math.floor(x), math.floor(y))

    return colour & 0xFF, (colour >> 8) & 0xFF, (colour >> 16) & 0xFF

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
screen_device_context = user32.GetDC(0)
atexit.register(user32.ReleaseDC, 0, screen_device_context)