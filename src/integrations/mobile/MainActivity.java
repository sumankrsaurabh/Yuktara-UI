package com.yuktara.nativepreview;

import android.app.Activity;
import android.content.res.Configuration;
import android.os.Bundle;
import android.text.Editable;
import android.text.InputFilter;
import android.text.InputType;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.View;
import android.widget.*;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Native Android controls. Android owns IME, touch, accessibility and view state. */
public final class MainActivity extends Activity {
    private static final int FILL = -1, WRAP = -2;

    private int dp(double value) {
        return Math.round((float)value * getResources().getDisplayMetrics().density);
    }

    @Override public void onCreate(Bundle state) {
        boolean dark = (getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK)
                == Configuration.UI_MODE_NIGHT_YES;
        setTheme(dark ? android.R.style.Theme_Material_NoActionBar
                      : android.R.style.Theme_Material_Light_NoActionBar);
        super.onCreate(state);
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(
                getAssets().open("screen.json"), StandardCharsets.UTF_8))) {
            JSONObject screen = new JSONObject(reader.readLine());
            setTitle(screen.getString("title"));
            ScrollView scroll = new ScrollView(this);
            scroll.setId(0x00ffffff);
            scroll.setFillViewport(true);
            scroll.setFitsSystemWindows(true);
            scroll.addView(build(screen.getJSONObject("root")), new ScrollView.LayoutParams(FILL, WRAP));
            setContentView(scroll);
        } catch (Exception e) {
            throw new IllegalStateException("Invalid Yuktara screen", e);
        }
    }

    private void mirror(JSONObject item, String text) {
        int id = item.optInt("target");
        if (id != 0) {
            TextView target = findViewById(id);
            if (target != null) target.setText(item.optString("prefix") + text);
        }
    }

    private View build(JSONObject item) throws JSONException {
        String kind = item.getString("kind");
        int id = item.getInt("id");
        View view;
        if (kind.equals("row") || kind.equals("column")) {
            boolean row = kind.equals("row");
            LinearLayout stack = new LinearLayout(this);
            stack.setOrientation(row ? LinearLayout.HORIZONTAL : LinearLayout.VERTICAL);
            stack.setGravity(Gravity.START | (row ? Gravity.CENTER_VERTICAL : Gravity.TOP));
            JSONArray p = item.getJSONArray("padding");
            stack.setPaddingRelative(dp(p.getDouble(0)), dp(p.getDouble(1)),
                    dp(p.getDouble(2)), dp(p.getDouble(3)));
            JSONArray children = item.getJSONArray("children");
            for (int i = 0; i < children.length(); i++) {
                LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(row ? 0 : FILL, WRAP, row ? 1 : 0);
                if (i > 0) {
                    int gap = dp(item.getDouble("spacing"));
                    if (row) params.setMarginStart(gap);
                    else params.topMargin = gap;
                }
                stack.addView(build(children.getJSONObject(i)), params);
            }
            return stack;
        } else if (kind.equals("text")) {
            TextView text = new TextView(this);
            text.setText(item.getString("value"));
            text.setFreezesText(true);
            boolean heading = item.getString("role").matches("headline|title|display");
            text.setTextSize(heading ? 26 : 16);
            if (heading) text.setTypeface(null, android.graphics.Typeface.BOLD);
            view = text;
        } else if (kind.equals("button")) {
            Button button = new Button(this);
            button.setAllCaps(false);
            button.setText(item.getString("label"));
            button.setOnClickListener(v -> {
                TextView target = findViewById(item.optInt("target"));
                try {
                    long number = Long.parseLong(target.getText().toString());
                    target.setText(Long.toString(Math.addExact(number, item.optLong("amount"))));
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
            String caption = item.getString("label");
            if (!caption.isEmpty()) {
                TextView label = new TextView(this);
                label.setText(caption);
                label.setLabelFor(id);
                group.addView(label);
            }
            EditText input = new EditText(this);
            input.setId(id);
            input.setHint(item.getString("placeholder"));
            input.setSingleLine(!item.optBoolean("multiline"));
            int type = InputType.TYPE_CLASS_TEXT;
            if (item.optBoolean("secure")) {
                type |= InputType.TYPE_TEXT_VARIATION_PASSWORD;
                input.setSaveEnabled(false);
            } else if (item.optBoolean("numeric")) {
                type = InputType.TYPE_CLASS_NUMBER;
                if (item.optBoolean("decimal")) type |= InputType.TYPE_NUMBER_FLAG_DECIMAL;
                if (item.optBoolean("signed")) type |= InputType.TYPE_NUMBER_FLAG_SIGNED;
            } else if (item.optBoolean("email")) type |= InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS;
            else if (item.optBoolean("multiline")) type |= InputType.TYPE_TEXT_FLAG_MULTI_LINE;
            input.setInputType(type);
            if (!item.isNull("limit")) input.setFilters(new InputFilter[]{
                new InputFilter.LengthFilter(item.getInt("limit"))
            });
            input.setText(item.getString("value"));
            input.setEnabled(!item.optBoolean("disabled"));
            if (item.optBoolean("readonly")) {
                input.setKeyListener(null);
                input.setTextIsSelectable(true);
            }
            input.addTextChangedListener(new TextWatcher() {
                public void beforeTextChanged(CharSequence s, int a, int b, int c) {}
                public void onTextChanged(CharSequence s, int a, int b, int c) {}
                public void afterTextChanged(Editable value) { mirror(item, value.toString()); }
            });
            group.addView(input, FILL, WRAP);
            return group;
        } else throw new JSONException("Unknown control " + kind);
        view.setId(id);
        view.setEnabled(!item.optBoolean("disabled"));
        return view;
    }
}
