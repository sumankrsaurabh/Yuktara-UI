# Public composable inventory

The [upgrade plan](UI_UPGRADE_PLAN.md) defines the migration and release checks. All functions below expose keyword-only modifier, key and theme. The table lists positional arguments first, followed by every widget-specific keyword option. A star marks variadic children. Regenerate this snapshot from the public signatures when the catalog changes.

| Composable | Positional arguments | Keyword options |
|---|---|---|
| AlertDialog | title | subtitle, content, icon, confirm_label, cancel_label, on_confirm, on_cancel, destructive, glass |
| AssistChip | on_click, label | enabled, selected, leading_icon, trailing_icon, on_remove, elevated, shape, show_checkmark |
| Badge | label | dot |
| BadgedBox | content | badge |
| BottomAppBar | actions | content, floating_action_button |
| BottomSheetScaffold | content | top_bar, bottom_bar, drawer, bottom_sheet |
| Box | content | align |
| Button | on_click, text | enabled, shape, colors, elevation, content_padding, interaction_source, content |
| Canvas | on_draw | - |
| Card | content | enabled, content_padding, color, radius, elevation, glass, title, subtitle, on_click, selected, accessibility_label |
| Carousel | items, active_index, on_index_change | - |
| Checkbox | checked, on_checked_change | enabled, label, indeterminate, description |
| Chip | on_click, label | enabled, selected, leading_icon, trailing_icon, on_remove, elevated, shape, show_checkmark |
| CircularProgressIndicator | value | maximum, size, stroke_width, color, label |
| Column | *children | spacing, content |
| DatePicker | value, on_value_change | enabled, date_format, label, helper_text, error_text, expanded, min_date, max_date, overlay_manager |
| DateRangePicker | value, on_value_change | min_date, max_date |
| Dialog | title | subtitle, content, icon, confirm_label, cancel_label, on_confirm, on_cancel, destructive, glass |
| DismissibleNavigationDrawer | items, selected, on_select | - |
| DockedSearchBar | value, on_value_change | enabled, label, placeholder, error, read_only, on_submit, field_options, decoration |
| Dropdown | value, on_value_change | enabled, options, placeholder, label, leading_icon, helper_text, error, required, optional_text, searchable |
| DropdownMenu | value, on_value_change | enabled, options, placeholder, label, leading_icon, helper_text, error, required, optional_text, searchable |
| ElevatedButton | on_click, text | enabled, shape, colors, elevation, content_padding, interaction_source, content |
| ElevatedCard | content | enabled, content_padding, color, radius, elevation, glass, title, subtitle, on_click, selected, accessibility_label |
| ExposedDropdownMenuBox | value, on_value_change | enabled, options, placeholder, label, leading_icon, helper_text, error, required, optional_text, searchable |
| ExtendedFloatingActionButton | on_click, text | enabled, shape, container_color, content_color, elevation, content |
| FilledTonalButton | on_click, text | enabled, shape, colors, content_padding, interaction_source, content |
| FilterChip | on_click, label | enabled, selected, leading_icon, trailing_icon, on_remove, elevated, shape, show_checkmark |
| FloatingActionButton | on_click, icon | content_description, enabled, shape, container_color, content_color, elevation |
| HorizontalDivider | - | inset, color, thickness |
| Icon | image_vector | size, tint, content_description |
| IconButton | on_click, icon | content_description, enabled, colors, interaction_source |
| IconToggleButton | checked, on_checked_change, icon | content_description, enabled, colors |
| Image | source | alt, radius, fit, border, elevation |
| InputChip | on_click, label | enabled, selected, leading_icon, trailing_icon, on_remove, elevated, shape, show_checkmark |
| LazyColumn | items | spacing, item_count, item_builder, item_extent, overscan, native_colors |
| LazyHorizontalGrid | items | rows, item_count, item_builder, item_extent, overscan, gap, title |
| LazyRow | items | spacing, item_count, item_builder, item_extent, overscan, native_colors |
| LazyVerticalGrid | items | columns, item_count, item_builder, item_extent, overscan, gap, title, min_column_width |
| LinearProgressIndicator | value | maximum, label, color |
| ListItem | on_click, title | enabled, subtitle, leading, trailing, selected |
| ModalBottomSheet | title | content, show_handle, glass |
| ModalNavigationDrawer | items, selected, on_select | - |
| NavigationBar | items, selected, on_select | glass |
| NavigationDrawer | items, selected, on_select | - |
| NavigationRail | items, selected, on_select | header |
| OutlinedButton | on_click, text | enabled, shape, colors, border, content_padding, interaction_source, content |
| OutlinedCard | content | enabled, content_padding, color, radius, elevation, glass, title, subtitle, on_click, selected, accessibility_label |
| OutlinedTextField | value, on_value_change | enabled, label, placeholder, error, read_only, on_submit, field_options, decoration |
| PermanentNavigationDrawer | items, selected, on_select | - |
| PlainTooltip | text | title |
| PrimaryTabRow | items, selected, on_selected_change | scrollable |
| RadioButton | selected, on_click | enabled, label |
| RangeSlider | start, end, on_value_change | enabled, minimum, maximum, step |
| RichTooltip | title | text, action_label, on_action |
| Row | *children | spacing, align, flex_wrap, wrap_spacing, content |
| Scaffold | content | top_bar, bottom_bar, drawer |
| ScrollField | value, on_value_change | options, mode, label, minimum, maximum, step |
| SearchBar | value, on_value_change | enabled, label, placeholder, error, read_only, on_submit, field_options, decoration |
| SecondaryTabRow | items, selected, on_selected_change | scrollable |
| SegmentedButton | value, on_value_change | enabled, options, multiple, expand |
| Slider | value, on_value_change | enabled, minimum, maximum, step |
| Snackbar | message | action_label, on_action, icon, title |
| SnackbarHost | snackbar | content |
| Spacer | - | - |
| SuggestionChip | on_click, label | enabled, selected, leading_icon, trailing_icon, on_remove, elevated, shape, show_checkmark |
| Surface | content | content_padding, color, radius, outlined, elevation, glass |
| Switch | checked, on_checked_change | enabled, label, show_icon |
| TabRow | items, selected, on_selected_change | scrollable |
| Text | text | role, color, size, font_weight, align, wrap, letter_spacing, line_height, max_lines, font_family, truncate, selectable |
| TextButton | on_click, text | enabled, shape, colors, content_padding, interaction_source, content |
| TextField | value, on_value_change | enabled, label, placeholder, error, read_only, on_submit, field_options, decoration |
| TimePicker | hour, minute, on_value_change | title |
| Tooltip | text | title |
| TopAppBar | title | leading, actions, prominent, glass, elevation, draggable |
| TriStateCheckbox | checked, on_checked_change | enabled, label, indeterminate, description |
| VerticalDivider | - | inset, color, thickness |
