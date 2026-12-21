KEYS = {"Enter":13, "Escape":27, "Tab":9, "Backspace":8, "Delete":127,
        "ArrowLeft":1073741904, "ArrowRight":1073741903, "ArrowDown":1073741905,
        "ArrowUp":1073741906, "Home":1073741898, "End":1073741901}


NAMES = {value: key for key, value in KEYS.items()}


def key_name(code):
    if code in NAMES:
        return NAMES[code]
    return chr(code) if 0 < code <= 0x10ffff else str(code)
