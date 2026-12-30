# Bundled fonts

Inter is the default family. Its regular, medium, semibold and bold faces
are Copyright 2016 The Inter Project Authors, under the SIL Open Font License
1.1 in OFL.txt. Source Sans 3 supplies matching italic weights and fallback
glyphs. Change FONT_FAMILY in src/themes/project.py to switch families.

Source Sans 3 is Copyright 2010-2020 Adobe and distributed under the SIL Open
Font License, Version 1.1. See `OFL.txt` and preserve the license when
redistributing the font files.

Applications can explicitly select another typeface through `FontConfig`.

`FontConfig` also includes platform Unicode fallbacks for emoji, symbols, CJK,
and wide-Unicode scripts. The resolver discovers common emoji and script fonts
on Windows, macOS, and Linux and automatically selects the face that covers
each grapheme cluster.
