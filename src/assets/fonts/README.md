# Bundled fonts

Source Sans 3 is the sole font family used throughout the framework. It is the
current version of the Source Sans family, following Source Sans Pro. Bundled
static faces include regular, medium, semibold, bold, and matching italics.

Source Sans 3 is Copyright 2010-2020 Adobe and distributed under the SIL Open
Font License, Version 1.1. See `OFL.txt` and preserve the license when
redistributing the font files.

Applications can explicitly select another typeface through `FontConfig`.

`FontConfig` also includes platform Unicode fallbacks for emoji, symbols, CJK,
and wide-Unicode scripts. The resolver discovers common emoji and script fonts
on Windows, macOS, and Linux and automatically selects the face that covers
each grapheme cluster.
