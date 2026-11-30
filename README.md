# Fast Pixel

Reads the mouse position and the colour of any pixel on screen, on Windows and macOS.

On macOS the colours are sRGB, 0 to 255, and equal what Digital Colour Meter shows in "Display in sRGB" mode. That holds on HDR and wide colour displays, with no display settings to change. Coordinates are in points, the same units the mouse position uses.

## Installation

```bash
pip install fast-pixel
```

On macOS, allow your terminal in System Settings > Privacy & Security > Screen & System Audio Recording.

## Usage

### Tracking the mouse

```python
import fast_pixel
import time

try:
    while True:
        (x, y), (r, g, b) = fast_pixel.get_position_and_color()
        print(f'X: {x} Y: {y} | RGB: ({r}, {g}, {b})', end = '\r')
        time.sleep(0.1)
except KeyboardInterrupt:
    print('\nExiting...')
```

### Waiting for a colour

```python
import fast_pixel

target = ((960, 700), (37, 74, 129))

if fast_pixel.wait_for_color(target, interval = 0.05, timeout = 10):
    print('Colour found')
else:
    print('Timed out')
```

## API reference

* `get_position()`
Returns the mouse position as `(x, y)`.
* `get_color(x, y)` or `get_color((x, y))`
Returns the colour at that position as `(r, g, b)`.
* `get_position_and_color()`
Returns the mouse position and the colour under it as `((x, y), (r, g, b))`.
* `wait_for_color(target, interval = 0.1, timeout = None)`
Checks every `interval` seconds until the pixel is the target colour, then returns `True`. With a `timeout` in seconds it returns `False` if the colour hasn't appeared by then. Without one it waits forever. `target` can be passed as `((x, y), (r, g, b))`, `(x, y), (r, g, b)` or `x, y, (r, g, b)`.