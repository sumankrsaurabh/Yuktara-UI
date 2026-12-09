# Optional font assets

Inter is the framework's only implicit/default font. No other font family is
loaded as an automatic fallback.

Additional font families are opt-in: an application must explicitly select
the family with FontConfig(family=...) and provide any required font file
through font_path / font_files. The optional Yuktara UI Sans files may be
placed in this directory and selected explicitly as Yuktara UI Sans or
Yuktara UI Sans Display. Alternatively, set YUKTARA_UI_FONT_DIR to the
directory containing the licensed OTF files.

When redistributing these fonts, include OFL.txt and retain the upstream
copyright and attribution notices embedded in the font files.
