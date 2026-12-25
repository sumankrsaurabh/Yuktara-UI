package com.yuktara.nativepreview;

import android.app.Activity;
import android.content.res.Configuration;
import android.graphics.Typeface;
import android.os.Bundle;
import android.text.Editable;
import android.text.InputFilter;
import android.text.InputType;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.CompoundButton;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Switch;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.HashSet;
import java.util.Set;

/** Native Android controls. Android owns IME, touch, accessibility and view state. */
public final class MainActivity extends Activity {
    private static final int FILL = -1;
    private static final int WRAP = -2;
    private static final int SCROLL_ROOT_ID = 0x00ffffff;
    private static final int MAX_JSON_CHARS = 256 * 1024;
    private static final int MAX_DEPTH = 64;
    private static final int MAX_NODES = 2000;

    private final Set<Integer> seenIds = new HashSet<>();
    private int nodeCount = 0;

    private int dp(double value) {
        if (!Double.isFinite(value) || value < 0.0) {
            throw new IllegalArgumentException("dp value must be finite and non-negative");
        }
        return Math.round((float) value * getResources().getDisplayMetrics().density);
    }

    private String readAssetText(String name) throws IOException {
        StringBuilder out = new StringBuilder();
        char[] buffer = new char[4096];
        try (BufferedReader reader = new BufferedReader(
                new InputStreamReader(getAssets().open(name), StandardCharsets.UTF_8))) {
            int read;
            while ((read = reader.read(buffer)) != -1) {
                if (out.length() + read > MAX_JSON_CHARS) {
                    throw new IllegalStateException(name + " exceeds maximum allowed size");
                }
                out.append(buffer, 0, read);
            }
        }
        return out.toString();
    }

    private int registerId(JSONObject item) throws JSONException {
        int id = item.getInt("id");
        if (id <= 0 || id == SCROLL_ROOT_ID) {
            throw new JSONException("Invalid view id: " + id);
        }
        if (!seenIds.add(id)) {
            throw new JSONException("Duplicate view id: " + id);
        }
        return id;
    }

    @Override
    public void onCreate(Bundle state) {
        boolean dark = (getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK)
                == Configuration.UI_MODE_NIGHT_YES;
        setTheme(dark ? android.R.style.Theme_Material_NoActionBar
                      : android.R.style.Theme_Material_Light_NoActionBar);
        super.onCreate(state);
        seenIds.clear();
        nodeCount = 0;
        try {
            JSONObject screen = new JSONObject(readAssetText("screen.json"));
            setTitle(screen.optString("title", "Yuktara Preview"));
            ScrollView scroll = new ScrollView(this);
            scroll.setId(SCROLL_ROOT_ID);
            scroll.setFillViewport(true);
            scroll.setFitsSystemWindows(true);
            scroll.addView(
                    build(screen.getJSONObject("root"), 0),
                    new ScrollView.LayoutParams(FILL, WRAP)
            );
            setContentView(scroll);
        } catch (Exception e) {
            throw new IllegalStateException("Invalid Yuktara screen", e);
        }
    }

    private void mirror(JSONObject item, String text) {
        int id = item.optInt("target", 0);
        if (id > 0) {
            View candidate = findViewById(id);
            if (candidate instanceof TextView) {
                ((TextView) candidate).setText(item.optString("prefix", "") + text);
            }
        }
    }

    private View build(JSONObject item, int depth) throws JSONException {
        if (depth > MAX_DEPTH) {
            throw new JSONException("Screen tree exceeds maximum depth of " + MAX_DEPTH);
        }
        if (++nodeCount > MAX_NODES) {
            throw new JSONException("Screen tree exceeds maximum node count of " + MAX_NODES);
        }

        String kind = item.getString("kind");
        int id = registerId(item);
        View view;

        if (kind.equals("row") || kind.equals("column")) {
            boolean row = kind.equals("row");
            LinearLayout stack = new LinearLayout(this);
            stack.setId(id);
            stack.setOrientation(row ? LinearLayout.HORIZONTAL : LinearLayout.VERTICAL);
            stack.setGravity(Gravity.START | (row ? Gravity.CENTER_VERTICAL : Gravity.TOP));

            JSONArray p = item.getJSONArray("padding");
            if (p.length() != 4) {
                throw new JSONException("padding must have exactly 4 entries");
            }
            stack.setPaddingRelative(
                    dp(p.getDouble(0)),
                    dp(p.getDouble(1)),
                    dp(p.getDouble(2)),
                    dp(p.getDouble(3))
            );

            int gap = dp(item.optDouble("spacing", 0.0));
            JSONArray children = item.getJSONArray("children");
            for (int i = 0; i < children.length(); i++) {
                LinearLayout.LayoutParams params =
                        new LinearLayout.LayoutParams(row ? 0 : FILL, WRAP, row ? 1 : 0);
                if (i > 0) {
                    if (row) params.setMarginStart(gap);
                    else params.topMargin = gap;
                }
                stack.addView(build(children.getJSONObject(i), depth + 1), params);
            }
            stack.setEnabled(!item.optBoolean("disabled", false));
            return stack;
        } else if (kind.equals("text")) {
            TextView text = new TextView(this);
            text.setText(item.getString("value"));
            text.setFreezesText(true);
            String role = item.optString("role", "body");
            boolean heading = role.matches("headline|title|display");
            text.setTextSize(heading ? 26 : 16);
            if (heading) text.setTypeface(null, Typeface.BOLD);
            view = text;
        } else if (kind.equals("button")) {
            Button button = new Button(this);
            button.setAllCaps(false);
            button.setText(item.getString("label"));
            button.setOnClickListener(v -> {
                int targetId = item.optInt("target", 0);
                if (targetId <= 0) return;
                View candidate = findViewById(targetId);
                if (!(candidate instanceof TextView)) return;
                TextView target = (TextView) candidate;
                try {
                    long number = Long.parseLong(target.getText().toString());
                    target.setText(Long.toString(Math.addExact(number, item.optLong("amount", 0L))));
                } catch (NumberFormatException | ArithmeticException ignored) {
                    target.announceForAccessibility("Number unavailable");
                }
            });
            view = button;
        } else if (kind.equals("switch") || kind.equals("checkbox")) {
            CompoundButton toggle = kind.equals("switch") ? new Switch(this) : new CheckBox(this);
            toggle.setText(item.getString("label"));
            toggle.setMinHeight(dp(48));
            toggle.setChecked(item.getBoolean("checked"));
            toggle.setOnCheckedChangeListener((v, checked) -> mirror(item, checked ? "True" : "False"));
            view = toggle;
        } else if (kind.equals("input")) {
            LinearLayout group = new LinearLayout(this);
            group.setOrientation(LinearLayout.VERTICAL);
            String caption = item.optString("label", "");
            if (!caption.isEmpty()) {
                TextView label = new TextView(this);
                label.setText(caption);
                label.setLabelFor(id);
                group.addView(label);
            }
            EditText input = new EditText(this);
            input.setId(id);
            input.setHint(item.optString("placeholder", ""));
            boolean multiline = item.optBoolean("multiline", false);
            input.setSingleLine(!multiline);
            int type = InputType.TYPE_CLASS_TEXT;
            if (item.optBoolean("secure", false)) {
                type |= InputType.TYPE_TEXT_VARIATION_PASSWORD;
                input.setSaveEnabled(false);
            } else if (item.optBoolean("numeric", false)) {
                type = InputType.TYPE_CLASS_NUMBER;
                if (item.optBoolean("decimal", false)) type |= InputType.TYPE_NUMBER_FLAG_DECIMAL;
                if (item.optBoolean("signed", false)) type |= InputType.TYPE_NUMBER_FLAG_SIGNED;
            } else if (item.optBoolean("email", false)) {
                type |= InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS;
            } else if (multiline) {
                type |= InputType.TYPE_TEXT_FLAG_MULTI_LINE;
            }
            input.setInputType(type);
            if (item.has("limit") && !item.isNull("limit")) {
                int limit = item.getInt("limit");
                if (limit < 0) {
                    throw new JSONException("input limit must be non-negative: " + limit);
                }
                input.setFilters(new InputFilter[]{new InputFilter.LengthFilter(limit)});
            }
            input.setText(item.optString("value", ""));
            input.setEnabled(!item.optBoolean("disabled", false));
            if (item.optBoolean("readonly", false)) {
                input.setKeyListener(null);
                input.setTextIsSelectable(true);
            }
            input.addTextChangedListener(new TextWatcher() {
                @Override public void beforeTextChanged(CharSequence s, int a, int b, int c) {}
                @Override public void onTextChanged(CharSequence s, int a, int b, int c) {}
                @Override public void afterTextChanged(Editable value) {
                    mirror(item, value.toString());
                }
            });
            group.addView(input, FILL, WRAP);
            return group;
        } else {
            throw new JSONException("Unknown control " + kind);
        }

        view.setId(id);
        view.setEnabled(!item.optBoolean("disabled", false));
        return view;
    }
}