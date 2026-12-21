def css_color(argb):
    return f"#{argb & 0xffffff:06x}{(argb >> 24) & 255:02x}"


