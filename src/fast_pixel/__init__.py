import sys, time, math

if sys.platform == 'win32':
    from .windows import get_position, read_pixel
elif sys.platform == 'darwin':
    from .mac import get_position, read_pixel
else:
    raise NotImplementedError('Only Windows and macOS are supported')

def parse_coordinates(*args):
    if len(args) == 2:
        return int(args[0]), int(args[1])
    if len(args) == 1 and isinstance(args[0], (tuple, list)):
        return int(args[0][0]), int(args[0][1])

    raise ValueError('Coordinates must be provided as x, y or (x, y)')

def get_color(*args) -> tuple[int, int, int]:
    """Return the sRGB colour of the pixel at x, y or (x, y) as (r, g, b), each 0 to 255."""
    x, y = parse_coordinates(*args)

    return read_pixel(x, y)

def get_position_and_color() -> tuple[tuple[int, int], tuple[int, int, int]]:
    """Return the mouse position and the colour under it as ((x, y), (r, g, b))."""
    x, y = get_position()

    return (x, y), read_pixel(x, y)

def wait_for_color(*args, interval = 0.1, timeout = None) -> bool:
    """Block until the pixel is the target colour. Returns False if timeout seconds pass first."""
    if len(args) == 1:
        position, target_colour = args[0]
    elif len(args) == 2:
        position, target_colour = args
    elif len(args) == 3:
        position = args[:2]
        target_colour = args[2]
    else:
        raise ValueError('Use wait_for_color(((x, y), (r, g, b))), wait_for_color((x, y), (r, g, b)) or wait_for_color(x, y, (r, g, b))')

    x, y = parse_coordinates(position)
    target_colour = tuple(target_colour)
    deadline = math.inf if timeout is None else time.monotonic() + timeout

    while read_pixel(x, y) != target_colour:
        if time.monotonic() >= deadline:
            return False
        time.sleep(interval)

    return True