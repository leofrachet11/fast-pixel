import ctypes, math, platform

class CGPoint(ctypes.Structure):
    _fields_ = [('x', ctypes.c_double), ('y', ctypes.c_double)]

class CGSize(ctypes.Structure):
    _fields_ = [('width', ctypes.c_double), ('height', ctypes.c_double)]

class CGRect(ctypes.Structure):
    _fields_ = [('origin', CGPoint), ('size', CGSize)]

def declare(function, result_type, *argument_types):
    function.restype = result_type
    function.argtypes = argument_types

def create_transform_step(profile, direction):
    keys = (ctypes.c_void_p * 3)(ctypes.c_void_p.in_dll(color_sync, 'kColorSyncProfile'), ctypes.c_void_p.in_dll(color_sync, 'kColorSyncRenderingIntent'), ctypes.c_void_p.in_dll(color_sync, 'kColorSyncTransformTag'))
    values = (ctypes.c_void_p * 3)(profile, ctypes.c_void_p.in_dll(color_sync, 'kColorSyncRenderingIntentRelative'), ctypes.c_void_p.in_dll(color_sync, direction))

    return core_foundation.CFDictionaryCreate(None, keys, values, 3, ctypes.addressof(ctypes.c_char.in_dll(core_foundation, 'kCFTypeDictionaryKeyCallBacks')), ctypes.addressof(ctypes.c_char.in_dll(core_foundation, 'kCFTypeDictionaryValueCallBacks')))

def create_srgb_transform(display_id):
    display_profile = color_sync.ColorSyncProfileCreateWithDisplayID(display_id)
    srgb_profile = color_sync.ColorSyncProfileCreateWithName(ctypes.c_void_p.in_dll(color_sync, 'kColorSyncSRGBProfile'))
    from_display = create_transform_step(display_profile, 'kColorSyncTransformDeviceToPCS')
    to_srgb = create_transform_step(srgb_profile, 'kColorSyncTransformPCSToDevice')
    steps = core_foundation.CFArrayCreate(None, (ctypes.c_void_p * 2)(from_display, to_srgb), 2, ctypes.addressof(ctypes.c_char.in_dll(core_foundation, 'kCFTypeArrayCallBacks')))
    transform = color_sync.ColorSyncTransformCreate(steps, None)

    for reference in [steps, to_srgb, from_display, srgb_profile, display_profile]:
        core_foundation.CFRelease(reference)

    return transform

def get_position() -> tuple[int, int]:
    """Return the mouse position as (x, y), in points."""
    location = skylight.CGSCurrentInputPointerPosition()

    return math.floor(location.x), math.floor(location.y)

def get_color(x: int, y: int) -> tuple[int, int, int]:
    """Return the sRGB colour of the pixel at x, y as (r, g, b), each 0 to 255."""
    # A fractional position would move the captured area off the pixel grid
    x = math.floor(x)
    y = math.floor(y)
    point = CGPoint(x, y)
    display_id = ctypes.c_uint32()
    display_count = ctypes.c_uint32()
    core_graphics.CGGetDisplaysWithPoint(point, 1, ctypes.byref(display_id), ctypes.byref(display_count))
    if not display_count.value:
        raise ValueError(f'No display at ({x}, {y})')

    if display_id.value not in srgb_transforms:
        srgb_transforms[display_id.value] = create_srgb_transform(display_id.value)

    window_count = ctypes.c_int()
    skylight.CGSGetOnScreenWindowCount(connection, 0, ctypes.byref(window_count))
    windows = (ctypes.c_uint32 * window_count.value)()
    skylight.CGSGetOnScreenWindowList(connection, 0, window_count.value, windows, ctypes.byref(window_count))
    # Digital Colour Meter captures 15 x 15 points around the pixel, and glass surfaces come out different in a smaller area
    area = CGRect(CGPoint(x - 7, y - 7), CGSize(15, 15))
    images = skylight.SLSHWCaptureWindowListInRect(connection, windows, window_count.value, kSLSCaptureExtendedRange, area)
    if not images:
        raise RuntimeError(f'macOS {platform.mac_ver()[0]} returned no screen capture at ({x}, {y}), so it may no longer allow the private call fast_pixel uses')

    image = core_foundation.CFArrayGetValueAtIndex(images, 0)
    if core_graphics.CGImageGetBitsPerComponent(image) != 16:
        raise NotImplementedError(f'The display at ({x}, {y}) was not captured as 16-bit float')

    # The middle of the image is the bottom right of the point's 2 x 2 Retina pixels, the one Digital Colour Meter reads
    row = core_graphics.CGImageGetHeight(image) // 2
    column = core_graphics.CGImageGetWidth(image) // 2
    data = core_graphics.CGDataProviderCopyData(core_graphics.CGImageGetDataProvider(image))
    pixel = core_foundation.CFDataGetBytePtr(data) + row * core_graphics.CGImageGetBytesPerRow(image) + column * 8
    srgb = (ctypes.c_float * 3)()
    color_sync.ColorSyncTransformConvert(srgb_transforms[display_id.value], 1, 1, srgb, kColorSync32BitFloat, kColorSyncAlphaNone, 12, pixel, kColorSync16BitFloat, kColorSyncAlphaNoneSkipLast, 8, None)
    core_foundation.CFRelease(data)
    core_foundation.CFRelease(images)

    red, green, blue = [min(255, max(0, int(component * 255 + 0.5))) for component in srgb]

    return red, green, blue

skylight = ctypes.CDLL('/System/Library/PrivateFrameworks/SkyLight.framework/SkyLight')
core_graphics = ctypes.CDLL('/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics')
core_foundation = ctypes.CDLL('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation')
color_sync = ctypes.CDLL('/System/Library/Frameworks/ColorSync.framework/ColorSync')

# These are private to macOS, so an update can take them away
private_names = ['CGSMainConnectionID', 'CGSCurrentInputPointerPosition', 'CGSGetOnScreenWindowCount', 'CGSGetOnScreenWindowList', 'SLSHWCaptureWindowListInRect', 'kSLSCaptureExtendedRange']
missing_names = ', '.join(name for name in private_names if not hasattr(skylight, name))
if missing_names:
    raise NotImplementedError(f'macOS {platform.mac_ver()[0]} no longer has {missing_names}, which fast_pixel needs to read the screen')

declare(skylight.CGSCurrentInputPointerPosition, CGPoint)
declare(skylight.CGSGetOnScreenWindowCount, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p)
declare(skylight.CGSGetOnScreenWindowList, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)
declare(skylight.SLSHWCaptureWindowListInRect, ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_int, ctypes.c_uint32, CGRect)
declare(core_graphics.CGPreflightScreenCaptureAccess, ctypes.c_bool)
declare(core_graphics.CGGetDisplaysWithPoint, ctypes.c_int, CGPoint, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_void_p)
declare(core_graphics.CGImageGetBitsPerComponent, ctypes.c_size_t, ctypes.c_void_p)
declare(core_graphics.CGImageGetWidth, ctypes.c_size_t, ctypes.c_void_p)
declare(core_graphics.CGImageGetHeight, ctypes.c_size_t, ctypes.c_void_p)
declare(core_graphics.CGImageGetBytesPerRow, ctypes.c_size_t, ctypes.c_void_p)
declare(core_graphics.CGImageGetDataProvider, ctypes.c_void_p, ctypes.c_void_p)
declare(core_graphics.CGDataProviderCopyData, ctypes.c_void_p, ctypes.c_void_p)
declare(core_foundation.CFArrayCreate, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_long, ctypes.c_void_p)
declare(core_foundation.CFArrayGetValueAtIndex, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_long)
declare(core_foundation.CFDictionaryCreate, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p)
declare(core_foundation.CFDataGetBytePtr, ctypes.c_void_p, ctypes.c_void_p)
declare(core_foundation.CFRelease, None, ctypes.c_void_p)
declare(color_sync.ColorSyncProfileCreateWithDisplayID, ctypes.c_void_p, ctypes.c_uint32)
declare(color_sync.ColorSyncProfileCreateWithName, ctypes.c_void_p, ctypes.c_void_p)
declare(color_sync.ColorSyncTransformCreate, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)
declare(color_sync.ColorSyncTransformConvert, ctypes.c_bool, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_int, ctypes.c_uint32, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_int, ctypes.c_uint32, ctypes.c_size_t, ctypes.c_void_p)

if not core_graphics.CGPreflightScreenCaptureAccess():
    core_graphics.CGRequestScreenCaptureAccess()
    raise PermissionError('Allow this app in System Settings > Privacy & Security > Screen & System Audio Recording, then restart it')

# The 8-bit capture has dither noise added, the extended range one is the 16-bit float the screen is drawn from
kSLSCaptureExtendedRange = ctypes.c_uint32.in_dll(skylight, 'kSLSCaptureExtendedRange').value
kColorSync16BitFloat = 4
kColorSync32BitFloat = 7
kColorSyncAlphaNone = 0
kColorSyncAlphaNoneSkipLast = 5
connection = skylight.CGSMainConnectionID()
srgb_transforms = {}