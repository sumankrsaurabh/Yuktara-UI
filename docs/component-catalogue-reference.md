# Yuktara UI component catalogue

This catalogue is the implementation target for the approved six-page visual reference.

## Visual language

- Native Python components rendered by SDL3 + Skia; no browser or WebView surface.
- Calm light appearance: cool neutral application canvas, white component surfaces, deep navy primary actions, restrained mint/sage selection accents.
- Typography uses a strong page title, compact uppercase specimen labels, clear section headings, readable body copy and quiet captions.
- Surfaces use a small, consistent elevation vocabulary: outlined, glass and elevated; selected, clickable and disabled states remain visually distinct.
- All corners resolve through the shared continuous-superellipse geometry and nested-surface inset math. Components must not invent their own unrelated corner curves.
- Spacing, control heights, type metrics, state layers, shadows and colors come from shared design tokens.

## Catalogue information architecture

| Section | Reference content |
|---|---|
| Surfaces | Outlined, glass, elevated, clickable, selected and disabled cards; headline, body and caption typography |
| Actions | Primary, tonal, outline, ghost and disabled buttons; icon and floating actions; active and assist chips |
| Inputs | Text field, multiline editor, search and secure fields; focused and validation states |
| Selection | Checkbox, indeterminate checkbox, switch, radio group/cards, segmented control, tabs, slider/range and stepper |
| Layout | Row, column, stack, center, scaffold, image crops and responsive composition |
| Structure | App bar, list rows, drawer, menu, empty state, skeleton, avatar, tooltip and forms |
| Data | Tables, tree view, key-value lists, code blocks and disclosure content |
| Feedback | Progress, metrics, status dots, badges, banners, alerts, notifications and loading indicators |
| Navigation | Breadcrumbs, pagination, progress steps, bottom navigation, wizard and page dots |
| Overlays | Dialogs, destructive confirmation, context menu, command palette, toast, snackbar and sheets |
| More | The 50 additional specimens in the reference, including date, color, rating, OTP, file drop, calendar, timeline, media and profile patterns |

## Interaction contract

Every interactive specimen must use the production widget implementation and real native input dispatch. Its states must be reachable through the same callbacks, focus handling, keyboard navigation, accessibility semantics and event lifecycle as an application using the library. Gallery-only drawing shortcuts are not accepted as component implementations.

## Responsive and rendering contract

The gallery is a two-pane desktop composition: a persistent category rail and a scrollable content region. The content region owns scrolling; the sidebar remains stable. At compact widths, the category rail should collapse to a compact navigation treatment rather than shrinking specimen controls below their minimum hit targets.

Visual regression captures should cover the default light theme, dark theme, focus/hover/pressed/disabled states, and at least compact and expanded window sizes. A reference image is not considered implemented merely because the gallery can display a static picture: specimens must remain native, composable and testable.


## Supplemental specimens: 01–50

The More page contains these numbered reference patterns. Each tile is a composition of exported native widgets where the library does not yet expose a dedicated semantic widget; such compositions must not be documented as new public widget APIs.

1. Split button
2. Toggle button group
3. Loading button
4. Floating action button
5. Danger button
6. Text link
7. Number field with unit
8. Tag input
9. PIN / OTP input
10. Date field
11. Combobox suggestions
12. File drop zone
13. Color swatches
14. Rating
15. Password strength
16. Valid field
17. Filter chips
18. Indeterminate checkbox
19. Radio cards
20. Switch with description
21. Spinner
22. Progress ring
23. Indeterminate bar
24. Banner
25. Error alert
26. Success alert
27. Notification badge
28. Status dots
29. Avatar with status
30. Skeleton card
31. Bottom navigation
32. Wizard steps
33. Page dots
34. Timeline
35. Menu bar
36. Context menu
37. Command palette
38. Page header
39. Calendar
40. Stacked bar
41. Key-value list
42. Code block
43. Keyboard keys
44. Labeled divider
45. Sparkline bars
46. Media card
47. Quote
48. Destructive dialog
49. Profile row
50. Slider with value bubble

