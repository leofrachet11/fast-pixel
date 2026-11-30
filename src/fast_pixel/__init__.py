import sys, time, math

if sys.platform == 'win32':
    from .windows import get_position, get_color
elif sys.platform == 'darwin':
    from .mac import get_position, get_color
else:
    raise NotImplementedError('Only Windows and macOS are supported')

def get_position_and_color() -> tuple[tuple[int, int], tuple[int, int, int]]:
    """Return the mouse position and the colour under it as ((x, y), (r, g, b))."""
    x, y = get_position()

    return (x, y), get_color(x, y)

def wait_for_color(x: int, y: int, color: tuple[int, int, int], interval: float = 0.1, timeout: float | None = None) -> bool:
    """Block until the pixel at x, y is color, given as (r, g, b). Returns False if timeout seconds pass first."""
    target_colour = tuple(color)
    deadline = math.inf if timeout is None else time.monotonic() + timeout

    while get_color(x, y) != target_colour:
        if time.monotonic() >= deadline:
            return False
        time.sleep(interval)

    return True