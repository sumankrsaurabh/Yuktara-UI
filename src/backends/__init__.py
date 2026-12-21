"""Load only the requested window host."""


def launch(app, root_builder, max_frames, on_lifecycle):
    import sys
    if sys.platform == "emscripten":
        from .web_canvaskit import mount
        return mount(app,root_builder,on_lifecycle)
    from .sdl3_skia import launch as native
    return native(app,root_builder,max_frames,on_lifecycle)
