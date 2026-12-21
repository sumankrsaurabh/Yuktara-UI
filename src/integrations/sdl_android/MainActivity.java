package com.yuktara.sdl;

import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;
import org.libsdl.app.SDLActivity;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.IOException;

public final class MainActivity extends SDLActivity {
    @Override protected String[] getLibraries() { return new String[]{"SDL3"}; }

    // SDLActivity calls this on SDL's main thread after the surface is ready.
    @Override protected void main() {
        if (!Python.isStarted()) Python.start(new AndroidPlatform(this));
        File archive = new File(getCacheDir(), "yuktara.zip");
        try (InputStream src = getAssets().open("yuktara.zip");
             FileOutputStream dest = new FileOutputStream(archive)) {
            byte[] buffer = new byte[65536];
            int count;
            while ((count = src.read(buffer)) > 0) dest.write(buffer, 0, count);
        } catch (IOException e) {
            throw new IllegalStateException("Cannot load Python application", e);
        }
        Python.getInstance().getModule("yuktara_entry").callAttr("main", archive.getAbsolutePath());
    }
}
