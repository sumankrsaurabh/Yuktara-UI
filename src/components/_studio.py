"""Data-only gallery recipes. The gallery creates fresh controls on selection."""
from core.units import dp
from dataclasses import dataclass
from enum import Enum
from functools import lru_cache
from importlib.resources import files
import inspect
import json
import math
import re
from types import ModuleType

import components as ui
from yuktara.ui import compose as public
from compose.modifier import Modifier
from ._catalog import CatalogComponent


GROUPS = {
    "Accessibility and Interaction": "accessibility gestures",
    "Adaptive Layout and Navigation": "adaptive navigation panes tabs",
    "Buttons and Selection": "button _button_groups selection",
    "Containers and Layout": "containers",
    "Data, Tables and Lists": "data_views lists lazy",
    "Document and Spreadsheet": "office rich_text_editor sheet",
    "Display, Text and Media": "display media",
    "Forms and Input": "forms text_input extended",
    "Charts and Progress": "charts",
    "Surfaces, Overlays and Feedback": "activity data_display dropdown overlays patterns surfaces",
    "Motion": "motion",
    "Pickers and System Integration": "pickers system",
    "Core Types and Design Helpers": "",
}
MODULES = {m: title for title, modules in GROUPS.items() for m in modules.split()}
SPECIAL = {name: list(GROUPS)[i] for i, names in {
    2: "Stepper RangeSlider",
    3: "Box Center AspectRatio Divider VerticalDivider Scaffold BoxWithConstraints",
    4: "DataTable ScrollView Pagination FilterControl SortControl KeyValueList",
    8: "CircularProgressIndicator DownloadProgress ProgressBar StepProgress UploadProgress",
}.items() for name in names.split()}
REGISTRIES = {key: {} for key in ("widgets", "layout", "themes", "enums", "helpers",
                                   "modules", "data", "constants", "base")}


def classify(obj):
    if isinstance(obj, ModuleType):
        return "modules"
    if obj is ui.WidgetComponent:
        return "base"
    if inspect.isclass(obj):
        if issubclass(obj, Enum):
            return "enums"
        if obj is ui.NativeTheme:
            return "themes"
        if obj.__module__.startswith("layout.") or obj.__module__ == "components.containers":
            return "layout"
        return "widgets" if issubclass(obj, ui.WidgetComponent) else "data"
    return "helpers" if callable(obj) else "constants"


def target_for(name):
    return getattr(public if name in public.WIDGETS else ui, name)


def discover():
    groups = {title: [] for title in GROUPS}
    for name in dict.fromkeys((*ui.__all__, *public.WIDGETS)):
        obj = target_for(name)
        kind = "widgets" if name in public.WIDGETS else classify(obj)
        REGISTRIES[kind][name] = obj
        module = getattr(obj, "__module__", "").split(".")[-1]
        if name in public.WIDGETS:
            module = getattr(getattr(ui, name, None), "__module__", "").split(".")[-1]
            if name.endswith("Button"):
                module = "button"
            elif name.endswith(("Drawer", "TabRow", "AppBar")):
                module = "navigation"
            elif name.endswith(("Chip", "Control")):
                module = "selection"
            elif name.endswith(("TextField", "SearchBar", "MenuBox", "Field")):
                module = "text_input"
            elif name.endswith(("Tooltip", "Host", "Sheet", "Item")):
                module = "surfaces"
            elif name.endswith(("Scaffold", "Box", "Divider", "Canvas")):
                module = "containers"
            elif name.endswith("Indicator"):
                module = "charts"
        title = SPECIAL.get(name, MODULES.get(module))
        if kind not in ("widgets", "layout", "data") or not title:
            title = "Core Types and Design Helpers"
        groups[title].append(name)
    return tuple((title, tuple(sorted(names))) for title, names in groups.items())


CATEGORIES = discover()
FAMILY = {n: title for title, names in CATEGORIES for n in names}
WIDGETS = frozenset(public.WIDGETS) | frozenset(n for n in ui.__all__ if inspect.isclass(getattr(ui, n))
                    and issubclass(getattr(ui, n), ui.WidgetComponent) and n != "WidgetComponent")


@dataclass(frozen=True)
class Host:
    name: str


@dataclass(frozen=True)
class Child:
    name: str
    args: tuple


CALL = Host("callback")
LOGO = Host("logo")
RECIPES = {}


def sample(names, /, **values):
    for name in names.split():
        RECIPES.setdefault(name, {}).update(values)


sample("SplitButton", label="Save draft", on_click=CALL)
sample("Icon", name="folder")
sample("Checkbox TriStateCheckbox Switch Toggle RadioButton", label="Send notifications")
sample("DropdownMenuItem MenuItem", label="Rename")
sample("FormField", label="Project", value="Launch plan")
sample("AppBar AccordionItem ListTile", title="Design files")
sample("TreeItem", label="Projects")
sample("BodyText CaptionText DisplayText HeadlineText Label OverlineText RichText Text TitleText",
       text="Design for every screen")
sample("HelperText ValidationMessage", text="Enter a valid email address")
sample("RadioGroup Dropdown DropdownMenu DropdownPopup",
       options=("Draft", "Ready", "Sent"), value="Ready")
sample("MultiSelect", items=("Design", "Research", "Engineering"), selected=("Design",))
sample("ChoiceChip Chip FilterChip InputChip SuggestionChip", title="Design")
sample("Badge Tag Pill Ribbon StatusBadge StatusIndicator TimelineIndicator", title="Published")
sample("CountBadge AvatarBadge", title="8")
sample("Slider VolumeSlider VerticalSlider BrightnessSlider ProgressBar GaugeChart ProgressChart CircularProgressIndicator", value=65)
sample("Tabs NavigationBar NavigationDrawer NavigationMenu NavigationRail Sidebar Breadcrumbs",
       items=("Home", "Projects", "Team"))
sample("Tabs", selected=1)
sample("TextField TextArea", value="Launch plan", label="Project")
sample("EmailField", value="team@example.org")
sample("SearchBar", placeholder="Find a project")
sample("TimeInput", value="09:30")
sample("MonthPicker", value=7)
sample("NumberPicker Dial Stepper RatingBar RatingIndicator", value=4)
sample("WheelPicker", items=("Small", "Medium", "Large"))
sample("CalendarDay", value=12)
sample("TextScale", scale=1.25)
sample("RichTextEditor", value="Quarterly review\nRevenue grew across all regions.", rows=5, modifier=Modifier().width(dp(440)))
sample("FormulaBar", address="B3", formula="=SUM(B1:B2)", modifier=Modifier().width(dp(430)))
sample("OfficeRibbon", tabs=("Home", "Insert"), groups=(Child("RibbonGroup", ("Edit", (
    Child("RibbonCommand", ("Save", CALL, "save")),))),))
sample("Spreadsheet", rows=200, columns=12, visible_columns=4, modifier=Modifier().size(dp(440), dp(260)))
sample("SpreadsheetGrid DataGrid Table TreeTable", headers=("Project", "Tasks"),
       rows=(("Launch", 12), ("Research", 8), ("Design", 4)))
sample("DataGrid", modifier=Modifier().width(dp(380)))
sample("SpreadsheetGrid", modifier=Modifier().size(dp(380), dp(170)))
sample("TreeTable", parents=(None, 0, 0), expanded=(0,))
sample("DataTable", columns=("Project", "Tasks"), rows=(("Launch", "12"), ("Research", "8")))
sample("TableCell", text="Research")
sample("TableRow TableHeader TableFooter", children=("Project", "Tasks"))
sample("KeyValueList", items=(("Owner", "Alex"), ("Status", "Open")))
sample("Accordion", items=(Child("AccordionItem", ("Project details", "Launch in May")),))
sample("TreeView", items=(Child("TreeItem", ("Projects", (Child("TreeItem", ("Launch",)),), True)),))
sample("NotificationCenter", notifications=(Child("NotificationItem", ("Design", "Review requested", "Now")),))
sample("Timeline", events=(Child("TimelineEvent", ("Draft saved",)), Child("TimelineEvent", ("Review requested",))))
sample("NotificationItem", title="New comment", message="Review requested", timestamp="Now")
sample("TimelineEvent", title="Draft saved")
sample("TabItem NavigationItem RibbonCommand", label="Projects")
sample("RibbonGroup", label="Edit", commands=(Child("RibbonCommand", ("Save",)),))
sample("Column Row FlowRow FlowColumn Grid ConstraintLayout GoldenSplit", children=("Workspace", "Activity"))
sample("Stack", children=("Layers",))
sample("Box Center Container GridItem Positioned AspectRatio GroupBox Card OutlinedCard ElevatedCard GlassCard Surface ScrollView",
       child="Project summary")
sample("Spacer", modifier=Modifier().size(dp(64), dp(24)))
sample("AdaptiveWorkspace SplitPane ListDetailPane", leading="Projects", trailing="Launch plan", leading_width=120)
sample("SupportingPane", content="Launch plan", supporting="Activity", modifier=Modifier().width(dp(120)))
sample("AdaptiveLayout Responsive", compact="Compact workspace", medium="Expanded workspace")
sample("HorizontalPager VerticalPager SwipeablePager", pages=("Overview", "Activity"))
sample("Reorderable ReorderableList LazyColumn LazyRow LazyHorizontalGrid LazyVerticalGrid LazyStaggeredGrid MasonryGrid ExpandableList Carousel",
       items=("Research", "Design", "Launch"))
sample("SwipeableListItem", title="Launch plan", action="Archive")
sample("SwipeToReveal", child="Swipe left", action="Archive")
sample("Dismissible SwipeToDismiss SwipeAnimation", child="Swipe to dismiss", on_dismiss=CALL)
sample("DragHandle", on_move=CALL)
sample("PullToRefresh", child="Pull down to refresh", on_refresh=CALL)
sample("Focusable Hoverable", child="Project details", on_change=CALL)
sample("TouchTarget", child="Add", label="Add item", on_click=CALL)
sample("Draggable ScrollContainer Zoomable ResponsiveVariant AdaptiveVariant ResponsiveContainer BoxWithConstraints "
       "SafeArea WindowInsets FocusManager FocusRequester HighContrastMode ReducedMotion Semantics LiveRegion "
       "RTLContainer ErrorBoundary KeyboardActions TextScale TooltipProvider ContentDescription", child="Project summary")
sample("AccessibilityHeading", title="Project summary")
sample("TooltipProvider", tooltip="View summary")
sample("ContentDescription", description="Project summary")
sample("SystemBackHandler", child="Press Escape to return", on_back=CALL)
sample("StickyHeader StickyFooter", title="Projects", content="Research\nDesign\nLaunch", height=64)
sample("AnimatedVisibility AnimatedContainer AnimatedContent Crossfade ExpandTransition FadeTransition SlideTransition "
       "ScaleTransition RotationTransition SharedElement MotionLayout Ripple SpringAnimation", child="Launch plan", duration=0.65)
sample("AnimatedVisibility", visible=True)
sample("AnimatedContainer", width=180, height=64, background=0xFF675ACB)
sample("Crossfade", previous="Draft")
sample("MotionLayout SharedElement", start=(-64, 0, 0.7, 0))
sample("AnimatedIcon", icon="save", title="Save")
sample("Barcode QRCode", value="YUKTARA", size=144)
sample("Form", children=(Child("TextField", ("Alex",)),))
sample("FormGroup", fields=(Child("FormField", ("Name",)),))
sample("InputAccessory", child="Message", trailing="Send")
sample("NavigationScaffold Scaffold", top_bar="Projects", content="Launch plan")
sample("StackedBarChart", data=((12, 7), (14, 8), (9, 6)))
sample("Toast Snackbar", message="Saved to workspace")
sample("Popover Popup BottomSheet SideSheet CoachMark", content="Review the latest changes")
sample("FilePicker DocumentPicker", service=Host("window"))
sample("MapView", center=(22.57, 88.36), service=Host("map_service"))
sample("WebViewContainer", url="about:blank", service=Host("web_service"))
sample("VideoPlayer MediaControls", player=Host("player"))
sample("CameraPreview", view=Host("camera_view"))
sample("Lottie", draw_frame=Host("draw_frame"))
sample("ClipboardAction", service=Host("services"), value="Launch plan")
sample("golden_rect", short_side=120)
sample("golden_split", total=320)
sample("inner_radius", outer_radius=16, inset=4)
sample("nested_radius", inner_radius=8, inset=4)
sample("nested_radius_for_insets", inner_radius=8)
sample("modular_scale", base=16, step=2)
sample("snap_to_grid", value=23)
sample("column row stack", children=("Research", "Design"))
sample(
    "ButtonGroup",
    buttons=(
        Child("Button", (CALL, "Save")),
        Child("Button", (CALL, "Share")),
    ),
)
sample("SelectionGroup", children=(Child("Checkbox", ("Email",)), Child("Checkbox", ("SMS",))))
sample("Avatar", name="Alex Rivera")
sample("Card ElevatedCard GlassCard OutlinedCard", accessibility_label="Project summary")
sample("AvatarGroup", names=("Alex Rivera", "Sam Lee", "Nia Park"))
sample("CharacterCounter", current=42, maximum=120)
sample("SelectableListItem ListDetailItem", title="Launch plan")
sample("StatGroup", stats=(Child("Stat", ("Projects", "12")), Child("Stat", ("Tasks", "48"))))
sample("Tooltip", text="Save a copy")
sample("ContextMenu ContextPopup", items=(Child("MenuItem", ("Open",)), Child("MenuItem", ("Rename",))))
sample("ResponsiveGrid", children=("Design", "Research"))
sample("GroupedList", items=("Research", "Design"), title="Projects")
sample("Pagination", total=8, current=2)
sample("BiometricPrompt CameraCapture HapticFeedback KeyboardController LocationPicker PermissionDialog ShareSheet SystemBars",
       service=Host("device_service"))
sample("Image AsyncImage Thumbnail CoverImage ImageViewer", source=LOGO)
sample("Gallery ImageGallery ImageCarousel", items=(LOGO, LOGO))
sample("Axis GridLines ChartLegend ChartTooltip Crosshair RadarChart BubbleChart ScatterChart", title="Quarterly activity")
sample("CodeField NumberField OTPField PhoneField SecureField URLField", placeholder="Enter a value")
sample("ActionCard AdaptiveNavigation Alert AlertDialog AreaChart AudioPlayer BackNavigation Banner "
       "BarChart Calendar CalendarHeader CandlestickChart ChartCard ColorPicker ConfirmationDialog "
       "Countdown DateInput DatePicker DatePickerDialog DateRangeField DateRangePicker Dialog DisclosureGroup "
       "Divider DonutChart DotBadge DownloadProgress EmptyState ErrorState ExpandableCard "
       "FilterControl LineChart MediaCard MetricCard Modal NotificationIndicator "
       "PhoneField PieChart ProductCard ProfileCard RangeSlider Scrim SelectableCard Shimmer Skeleton SortControl "
       "Sparkline Spotlight Stat StepProgress SystemBars TimePicker Timer UploadProgress VerticalDivider WeekPicker YearPicker")


# Public previews use exactly the same functions as application code.
for _name in public.WIDGETS:
    RECIPES[_name] = {}

sample("Button FilledTonalButton OutlinedButton TextButton ElevatedButton ExtendedFloatingActionButton",
       text="Save draft", on_click=CALL)
sample("IconButton IconToggleButton FloatingActionButton", icon="plus", content_description="Add")
sample("IconToggleButton", checked=False)
sample("Text", text="Design for every screen")
sample("Image", source=LOGO)
sample("Icon", image_vector="folder", content_description="Folder")
sample("Checkbox TriStateCheckbox Switch RadioButton", label="Send notifications")
sample("Chip FilterChip AssistChip SuggestionChip InputChip Badge", label="Design")
sample("Dropdown DropdownMenu ExposedDropdownMenuBox SegmentedButton",
       options=("Draft", "Ready", "Sent"), value="Ready")
sample("LazyColumn LazyRow LazyHorizontalGrid LazyVerticalGrid NavigationBar NavigationRail NavigationDrawer "
       "ModalNavigationDrawer PermanentNavigationDrawer DismissibleNavigationDrawer TabRow PrimaryTabRow SecondaryTabRow",
       items=("Home", "Projects", "Team"))
sample("Column Row", content=("Workspace", "Activity"))
sample("Box Surface Card ElevatedCard OutlinedCard Scaffold BottomSheetScaffold BottomAppBar ModalBottomSheet "
       "Dialog AlertDialog SnackbarHost BadgedBox", content="Project summary")
sample("BadgedBox", badge="3")
sample("Card ElevatedCard OutlinedCard", accessibility_label="Project summary")
sample("Spacer", modifier=Modifier().size(dp(64), dp(24)))
sample("TextField OutlinedTextField TextArea", value="Launch plan", label="Project")
sample("DockedSearchBar SearchBar", placeholder="Find a project")
sample("Slider CircularProgressIndicator LinearProgressIndicator", value=65)
sample("RangeSlider", start=20, end=70)
sample("ListItem TopAppBar", title="Project files")
sample("Tooltip PlainTooltip RichTooltip", text="Save changes")
sample("Snackbar", message="Changes saved")


def source(value):
    if isinstance(value, Modifier):
        width, height = value.content_size()
        def unit(amount):
            if isinstance(amount, str):
                return f"percent({amount.removesuffix('%')})"
            return f"dp({amount!r})"

        if height is None:
            return f"Modifier().width({unit(width)})"
        if width is None:
            return f"Modifier().height({unit(height)})"
        return f"Modifier().size({unit(width)}, {unit(height)})"
    if isinstance(value, Host):
        return {"callback": "lambda *args: print(*args)", "logo": "str(files('assets').joinpath('logos', 'company-logo.png'))"}.get(value.name, value.name)
    if isinstance(value, Child):
        namespace = "ui" if hasattr(ui, value.name) else "widgets"
        return f"{namespace}.{value.name}(" + ", ".join(map(source, value.args)) + ")"
    if isinstance(value, tuple):
        return "(" + ", ".join(map(source, value)) + ("," if len(value) == 1 else "") + ")"
    if isinstance(value, Enum):
        return f"ui.{type(value).__name__}.{value.name}"
    return repr(value)


class PreviewUnavailable(Exception):
    pass


@dataclass(frozen=True)
class Adapter:
    name: str
    recipe: tuple

    @property
    def hosts(self):
        return tuple(dict.fromkeys(v.name for _, v in self.recipe
                                   if isinstance(v, Host) and v not in (CALL, LOGO)))

    def example(self, changes=None):
        name = self.name
        args = dict(self.recipe)
        args.update(changes or {})
        lines = [f"from yuktara.ui import {name}" if name in public.WIDGETS else f"from components import {name}"]
        kind = classify(target_for(name))
        if kind in ("modules", "constants", "base"):
            return lines[0] + f"\nresult = {name}"
        if kind == "enums":
            return lines[0] + f"\nresult = {name}.{next(iter(getattr(ui, name))).name}"
        if name == "nested_radius_for_insets":
            params = [source(args["inner_radius"]), "4"]
        elif name in ("row", "column", "stack"):
            params = ["*" + source(args["children"])]
        else:
            params = [k + "=" + source(v) for k, v in args.items()]
        call = name + "(" + (("\n    " + ",\n    ".join(params) + ",\n") if params else "") + ")"
        if "widgets." in call:
            lines.append("import yuktara.ui as widgets")
        if "ui." in call:
            lines.append("import components as ui")
        if "Modifier()" in call:
            lines.append("from yuktara.ui import Modifier")
            units = [unit for unit in ("dp", "percent") if unit + "(" in call]
            if units:
                lines.append("from yuktara.theme import " + ", ".join(units))
        if "files('assets')" in call:
            lines.append("from importlib.resources import files")
        if name in WIDGETS and name not in public.WIDGETS:
            call += ".build()"
        if self.hosts:
            lines.append("def preview(" + ", ".join(self.hosts) + "):")
            lines.append("    return " + call.replace("\n", "\n    "))
        else:
            lines.append("result = " + call)
        return "\n".join(lines)

    def build(self, theme, changes=None, hosts=None, report=None):
        name = self.name
        target = target_for(name)
        hosts = hosts or {}
        def resolve(value):
            if isinstance(value, Host):
                if value == CALL:
                    return lambda *args: report(str(args)[:100] if args else "Activated") if report else None
                if value == LOGO:
                    return str(files("assets").joinpath("logos", "company-logo.png"))
                if hosts.get(value.name) is None:
                    raise PreviewUnavailable("Requires " + value.name.replace("_", " "))
                return hosts[value.name]
            if isinstance(value, Child):
                cls = getattr(ui, value.name, None) or target_for(value.name)
                kwargs = {"theme": theme} if value.name in WIDGETS else {}
                return cls(*map(resolve, value.args), **kwargs)
            if isinstance(value, tuple):
                return tuple(map(resolve, value))
            return value
        values = {k: resolve(v) for k,v in self.recipe}
        values.update(changes or {})
        if name in public.WIDGETS:
            return target(theme=theme, **values)
        if name in WIDGETS:
            if target.build in (ui.WidgetComponent.build, CatalogComponent.build):
                raise PreviewUnavailable("No specialized preview implementation")
            return target(theme=theme, **values).build()
        kind = classify(target)
        if kind == "modules":
            result = ", ".join(getattr(target, "__all__", ()) or
                               sorted(k for k in vars(target) if not k.startswith("_")))
        elif kind == "base":
            result = "Subclass WidgetComponent and define build()."
        elif kind == "enums":
            result = " · ".join(member.name for member in target)
        elif not callable(target):
            result = target
        elif name == "nested_radius_for_insets":
            result = target(values["inner_radius"], 4)
        elif name in ("row", "column", "stack"):
            return target(*values["children"])
        else:
            result = target(**values)
        if isinstance(result, ui.LayoutNode):
            return result
        return ui.Text(str(result)[:600], theme=theme, selectable=True).build()


def _adapter(name):
    values = dict(RECIPES.get(name, {}))
    if name in WIDGETS:
        for p in inspect.signature(target_for(name)).parameters.values():
            if p.name.startswith("on_") and p.name not in ("on_error", "on_result", "on_edit"):
                values.setdefault(p.name, CALL)
    return Adapter(name, tuple(values.items()))


ADAPTERS = {name: _adapter(name) for name in FAMILY}


@dataclass(frozen=True)
class Metadata:
    description: str
    signature: str
    properties: tuple
    status: str
    related: tuple
    variants: tuple


@lru_cache(maxsize=None)
def metadata(name):
    target = target_for(name)
    adapter = ADAPTERS[name]
    kind = classify(target)
    signature = inspect.signature(target) if callable(target) and kind != "enums" else None
    params = dict(signature.parameters) if signature else {}
    fields = {k: p for k,p in params.items() if p.kind not in (p.VAR_POSITIONAL,p.VAR_KEYWORD)}
    for key, value in adapter.recipe:
        fields.setdefault(key, None)
    doc = (target.__doc__ or "").strip().split("\n\n")[0]
    if doc.startswith(getattr(target, "__name__", name)+"(") or kind == "constants":
        doc = ""
    label = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", name).replace("_", " ")
    description = doc or {
        "Button": "Run a command using a text label and optional icons.",
        "Switch": "Turn a setting on or off. Changes are sent to on_checked_change.",
        "Slider": "Drag the thumb or press the arrow keys to choose a value within a range.",
        "Spreadsheet": "Edit cells and formulas using A1 addresses and a movable column window.",
        "SheetModel": "Store sparse cell values and calculate arithmetic and SUM formulas.",
        "TextField": "Enter or edit a single line of text with optional validation feedback.",
        "Checkbox": "Select an independent option or indicate a mixed selection.",
    }.get(name, f"{label} · {FAMILY[name].lower()}.")
    variants = ("underline", "pill") if name == "Tabs" else ()
    if "variant" in fields and getattr(target, "VARIANTS", None):
        variants = tuple(sorted(target.VARIANTS))
    status = kind.title() + " reference"
    if name in WIDGETS:
        if name in public.WIDGETS:
            status = "Public composable"
        elif adapter.hosts:
            status = "Host required"
        elif name in ("QRCode", "Barcode"):
            status = "Optional encoder"
        elif name not in RECIPES or target.build in (ui.WidgetComponent.build, CatalogComponent.build):
            status = "Unverified"
        elif target.__name__ != name:
            status = "Alias of " + target.__name__
        else:
            status = "Preview available"
    related = [n for n in FAMILY if n != name and FAMILY[n] == FAMILY[name]]
    related.sort(key=lambda n: (getattr(target_for(n), "__module__", None) != getattr(target, "__module__", None), n))
    return Metadata(description, name + (str(signature) if signature else ""),
                    tuple(fields.items()), status, tuple(related[:4]), variants)


def search(query, names=None):
    term = query.strip().casefold()
    names = FAMILY if names is None else names
    return sorted((n for n in names if term in n.casefold() or
                   any(term in k.casefold() for k,_ in metadata(n).properties)),
                  key=lambda n: (term not in n.casefold(), n))


def preview(name, theme, changes=None, hosts=None, report=None):
    try:
        node = ADAPTERS[name].build(theme, changes, hosts, report)
        if not isinstance(node, ui.LayoutNode):
            raise TypeError("Builder did not return a layout node")
        return node, None
    except Exception as exc:
        reason = str(exc) if isinstance(exc, PreviewUnavailable) else f"{type(exc).__name__}: {exc}"
        error = f"{name} preview unavailable · {reason}"
        return ui.Text(error, theme=theme, color=theme.danger, wrap=True).build(), error


HELP = {
    "theme": "NativeTheme supplying colors, spacing and typography.",
    "key": "Stable identity used when the layout is updated.",
    "modifier": "Applies layout and appearance rules.",
    "label": "Text identifying the control.",
    "enabled": "Allows interaction when true.",
    "disabled": "Prevents user interaction.",
    "loading": "Displays the busy indicator.",
    "child": "Nested component, layout node or text.",
    "children": "Ordered content inside this layout.",
    "value": "Initial or controlled value.",
    "selected": "Active item, index or selection flag.",
    "variant": "Visual treatment of the control.",
    "spacing": "Gap between children in logical pixels.",
    "width": "Preferred width in logical pixels.",
    "height": "Preferred height in logical pixels.",
    "service": "Host object providing the requested platform operation.",
    "duration": "Transition time in seconds.",
}


def parameter_help(key, parameter):
    if key.startswith("on_"):
        return "Callback invoked on " + key[3:].replace("_", " ")
    if key in HELP:
        return HELP[key]
    if parameter and parameter.annotation != inspect.Parameter.empty:
        return key.replace("_", " ").capitalize() + " · " + str(parameter.annotation)
    return key.replace("_", " ").capitalize() + " · see example"


def _color(raw):
    value = raw.lstrip("#")
    if len(value) not in (6, 8):
        raise ValueError("Use #RRGGBB or #AARRGGBB")
    return int(value if len(value) == 8 else "FF"+value, 16)


def _list(raw):
    result = json.loads(raw)
    if not isinstance(result, list) or not all(isinstance(v, str) for v in result):
        raise ValueError("Enter a JSON array of strings")
    return tuple(result)


def _float(raw):
    number = float(raw)
    if not math.isfinite(number):
        raise ValueError("Enter a finite number")
    return number


COLORS = {"color", "background", "foreground", "border_color"}


def display_value(key, value):
    if key in COLORS and type(value) is int:
        return f"#{value:08X}"
    return json.dumps(value, ensure_ascii=False) if isinstance(value, tuple) else str(value)


def editable(name, changes):
    meta = metadata(name)
    args = dict(ADAPTERS[name].recipe)
    args.update(changes)
    if name in ("LayoutNode", "WidgetComponent", "NativeTheme"):
        return
    for key, p in meta.properties:
        if key in ("key", "theme", "modifier", "source", "kind") or key.startswith("on_"):
            continue
        value = args.get(key, p.default if p else None)
        choices = ()
        if key in COLORS and (value is None or type(value) is int):
            yield key, value if value is not None else "", (), _color
            continue
        if isinstance(value, Enum):
            enum = type(value)
            yield key, value.name, tuple(enum.__members__), enum.__getitem__
            continue
        if key == "variant":
            choices = meta.variants
        elif key == "icon" or (name == "Icon" and key == "image_vector"):
            from ._lucide import _SUPPORTED
            choices = tuple(sorted(_SUPPORTED))
        elif key in ("value", "selected") and isinstance(value, str):
            options = args.get("options", args.get("items", ()))
            if value in options and all(isinstance(v,str) for v in options):
                choices = options
        elif key == "active_tab":
            choices = args.get("tabs", ())
        elif key == "align" and isinstance(value, str):
            choices = ("start", "center", "end")
        if type(value) in (str, int, float, bool):
            if type(value) is float and not math.isfinite(value):
                continue
            yield key, value, choices, _float if type(value) is float else type(value)
        elif isinstance(value, tuple) and value and all(isinstance(v,str) for v in value):
            yield key, value, (), _list
