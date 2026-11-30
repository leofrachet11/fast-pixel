import ctypes, ctypes.wintypes, atexit

def get_position():
    point = ctypes.wintypes.POINT()
    user32.GetCursorPos(ctypes.byref(point))

    return point.x, point.y

def read_pixel(x, y):
    colour = gdi32.GetPixel(screen_device_context, x, y)

    return colour & 0xFF, (colour >> 8) & 0xFF, (colour >> 16) & 0xFF

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
screen_device_context = user32.GetDC(0)
atexit.register(user32.ReleaseDC, 0, screen_device_context)