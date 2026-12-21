def raster_alpha(source, view):
    try:
        import skia
        dom = skia.SVGDOM.MakeFromStream(skia.MemoryStream.MakeCopy(source.encode("utf-8")))
        if dom is None:
            return None
        scale = 8
        width, height = max(1, round(view.width * scale)), max(1, round(view.height * scale))
        surface = skia.Surface.MakeRasterN32Premul(width, height)
        if surface is None:
            return None
        dom.setContainerSize(skia.Size.Make(view.width, view.height))
        canvas = surface.getCanvas()
        canvas.scale(scale, scale)
        dom.render(canvas)
        pixels = bytearray(width * height)
        info = skia.ImageInfo.Make(width, height, skia.ColorType.kAlpha_8_ColorType,
                                   skia.AlphaType.kPremul_AlphaType)
        if not surface.makeImageSnapshot().readPixels(info, pixels, width, 0, 0):
            return None
    except Exception:
        return None
    return pixels, width, height, scale
