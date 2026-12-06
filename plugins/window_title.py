import ctypes


class CFRange(ctypes.Structure):
    _fields_ = [("location", ctypes.c_long), ("length", ctypes.c_long)]


def truncate_title(title, available, size):
    if available <= 0:
        return ""
    ptr, integer, number = ctypes.c_void_p, ctypes.c_long, ctypes.c_double
    cf = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
    ct = ctypes.CDLL("/System/Library/Frameworks/CoreText.framework/CoreText")

    def bind(lib, name, result, *arguments):
        return ctypes.CFUNCTYPE(result, *arguments)((name, lib))

    string = bind(cf, "CFStringCreateWithCString", ptr, ptr, ctypes.c_char_p, ctypes.c_uint32)
    cluster_at = bind(cf, "CFStringGetRangeOfComposedCharactersAtIndex", CFRange, ptr, integer)
    attributed = bind(cf, "CFAttributedStringCreate", ptr, ptr, ptr, ptr)
    create_line = bind(ct, "CTLineCreateWithAttributedString", ptr, ptr)
    line_width = bind(ct, "CTLineGetTypographicBounds", number, ptr, ptr, ptr, ptr)
    release = bind(cf, "CFRelease", None, ptr)
    name = string(None, b"ChakraPetch-Bold", 0x08000100)
    font = ptr(bind(ct, "CTFontCreateWithName", ptr, ptr, number, ptr)(name, size, None))
    key = ptr.in_dll(ct, "kCTFontAttributeName")
    attributes = bind(cf, "CFDictionaryCreate", ptr, ptr, ptr, ptr, integer, ptr, ptr)(
        None, ctypes.byref(key), ctypes.byref(font), 1, None, None)

    def fits(value):
        text = string(None, value.encode(), 0x08000100)
        label = attributed(None, text, attributes)
        line = create_line(label)
        width = line_width(line, None, None, None)
        for ref in (line, label, text):
            release(ref)
        return width <= available

    if fits(title):
        visible = title
    elif not fits("…"):
        visible = ""
    else:
        # Core Foundation's grapheme boundaries are UTF-16 offsets, including for joined emoji.
        text = string(None, title.encode(), 0x08000100)
        utf16 = title.encode("utf-16-le")
        lo, hi = 0, len(utf16) // 2
        while lo < hi:
            cluster = cluster_at(text, (lo + hi) // 2)
            end = cluster.location + cluster.length
            prefix = utf16[:2 * end].decode("utf-16-le").rstrip()
            if fits(prefix + "…"):
                lo = end
            else:
                hi = cluster.location
        visible = utf16[:2 * lo].decode("utf-16-le").rstrip() + "…"
        release(text)
    for ref in (attributes, font, name):
        release(ref)
    return visible
