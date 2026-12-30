"""Component Studio. Run directly on desktop or bundle this file for the web."""

from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = PROJECT_ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timezone
from importlib.resources import files
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from yuktara.theme import dp
from yuktara.ui import Arrangement, compose as public_ui
from components._base import _interactive
import components as ui
from components import _studio as studio
from compose.dsl import UI
from compose.modifier import Modifier
from compose.application import DesktopApp, TitleBar, WebFrame, WebStyle
from compose.composition_local import LocalOverlayManager
from compose.state import composable, mutable_state_of
from core.theme import NativeTheme
from layout import Alignment, Insets, LayoutNode, MainAxisAlignment

WEB = sys.platform == "emscripten"
RENDERER_NAME = "CanvasKit" if WEB else "Native raster"
_DEFAULT_THEME = NativeTheme()
LOGO_SVG = (
    files("assets").joinpath("logos", "company-logo.svg").read_text(encoding="utf-8")
)


def _text(
    text: str,
    *,
    role: str = "body",
    color: int | None = None,
    weight: str = "normal",
    theme: NativeTheme = _DEFAULT_THEME,
) -> LayoutNode:
    return UI.Text(
        text,
        role=role,
        color=theme.foreground if color is None else color,
        font_weight=weight,
        wrap=False,
        theme=theme,
    )


def _company_logo(width: float = 42, height: float = 38) -> LayoutNode:
    node = LayoutNode.box(
        width=width,
        height=height,
        accessibility_role="image",
        accessibility_label="Yuktara Technologies",
        accessibility_hidden=False,
    )
    node.paint_callback = lambda renderer, target: renderer.draw_svg(
        LOGO_SVG,
        target.bounds.x,
        target.bounds.y,
        target.bounds.width,
        target.bounds.height,
        color=0xFF635BFF,
    )
    return node


_GLYPHS = {
    "star": "M12 3 14.9 8.9 21.4 9.8 16.7 14.4 17.8 21 12 17.9 6.2 21 7.3 14.4 2.6 9.8 9.1 8.9Z",
    "moon": "M20.8 13.2A9 9 0 0 1 10.8 3.2 9 9 0 1 0 20.8 13.2Z",
}


def _icon(name, t, *, color=None, size=17):
    if name in _GLYPHS:
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
               f'<path d="{_GLYPHS[name]}" stroke="currentColor" stroke-linejoin="round" '
               'stroke-width="1.8" fill="none"/></svg>')
        node = LayoutNode.box(width=size, height=size, accessibility_hidden=True)
        node.paint_callback = lambda renderer, target: renderer.draw_svg(
            svg, target.bounds.x, target.bounds.y, size, size, color=color or t.muted)
        return node
    return public_ui.Icon(name, size=dp(size), tint=color or t.muted, theme=t)


def _action(t, label, action, *children, enabled=True, active=False, **style):
    """A named action with shared pointer feedback and keyboard focus."""
    node = LayoutNode.row(*children, cross_align=Alignment.CENTER,
                          main_align=MainAxisAlignment.CENTER, accessibility_label=label,
                          accessibility_selected=active, **style)
    return _interactive(node, t, disabled=not enabled, on_click=lambda _event=None: action())


def _icon_action(t, label, icon, action, *, enabled=True, active=False):
    color = t.primary if active else t.muted if enabled else t.disabled_text
    return _action(t, label, action, _icon(icon, t, size=18, color=color),
                   active=active, enabled=enabled, width=40, height=40, radius=t.radius_medium,
                   background=t.primary_soft if active else t.surface)


def _caption(t, label):
    return _text(label, role="body-small", weight="normal", color=t.muted, theme=t)


def _company_brand(t):
    return LayoutNode.row(
        _company_logo(32, 32),
        _text("Yuktara", role="title", weight="bold", theme=t),
        LayoutNode.box(width=1, height=20, background=t.outline_variant),
        _text("Component Studio", weight="semibold", color=t.muted, theme=t),
        spacing=12, cross_align=Alignment.CENTER,
        accessibility_role="toolbar", accessibility_label="Yuktara Technologies",
    )


_NAV_ITEMS = (
    ("Accessibility", "eye"), ("Navigation", "menu"), ("Buttons & selection", "circle-check"),
    ("Layout", "layout-grid"), ("Data & tables", "folder"), ("Documents", "file-text"),
    ("Text & media", "play"), ("Forms & input", "check"), ("Charts & progress", "activity"),
    ("Overlays & feedback", "bell"), ("Motion", "refresh-cw"), ("Pickers & system", "calendar-days"),
    ("Design tools", "settings"),
)




CATEGORIES = studio.CATEGORIES
_API_COMPONENT_NAMES = frozenset(studio.FAMILY)
PAGES = tuple(title for title, _ in CATEGORIES)
PAGE_SIZE = 18


@dataclass(frozen=True)
class Page:
    title: str
    icon: str
    builder: str


_SECTIONS = (
    Page("Overview", "house", "overview"),
    Page("Buttons & Actions", "check", "buttons"),
    Page("Selection & Sliders", "activity", "selection"),
    Page("Inputs & Forms", "file-text", "inputs"),
    Page("Navigation & Cards", "layout-grid", "navigation_cards"),
    Page("Data, Charts & Media", "folder", "data_charts"),
    Page("Overlays & Dialogs", "bell", "overlays"),
    Page("All Components", "search", "catalog"),
)
_SECTIONS_BY_TITLE = {page.title: page for page in _SECTIONS}
GALLERY_PAGES = tuple(_SECTIONS_BY_TITLE)


@dataclass(frozen=True)
class Location:
    page: str = "Overview"
    query: str = ""
    family: int = 0
    number: int = 1
    detail: str = ""


FAMILY = {
    name: title.split("·", 1)[-1].strip()
    for title, members in CATEGORIES
    for name in members
}
VERDICTS = ("Ready", "Needs work")
STORAGE_KEY = "yuktara.component-reviews.v1"


@dataclass
class Review:
    reviewer: str
    verdict: str
    notes: str
    updated: str


@dataclass(frozen=True)
class Appearance:
    windows: TitleBar = TitleBar.NATIVE
    macos: TitleBar = TitleBar.NATIVE
    dark: bool = False
    web: WebFrame = WebFrame.FULL

    def __post_init__(self):
        if not isinstance(self.dark, bool):
            raise ValueError("Invalid theme")
        self.mode()

    def mode(self):
        return TitleBar.for_platform(windows=self.windows, macos=self.macos)

    def web_style(self):
        return WebStyle(
            frame=self.web,
            scheme="dark" if self.dark else "light",
            toolbar=self.web != WebFrame.FULL,
        )

    def snippet(self):
        theme = "dark" if self.dark else "light"
        return (
            "from compose.application import DesktopApp, TitleBar, WebFrame, WebStyle\n"
            "from core.theme import NativeTheme\n\n"
            "app = DesktopApp(\n"
            f"    theme=NativeTheme.{theme}(),\n"
            f"    title_bar_dark={self.dark},\n"
            f"    web_style=WebStyle(frame=WebFrame.{self.web.name}, scheme='{theme}', "
            f"toolbar={self.web_style().toolbar}),\n"
            "    title_bar_mode=TitleBar.for_platform(\n"
            f"        windows=TitleBar.{self.windows.name},\n"
            f"        macos=TitleBar.{self.macos.name},\n"
            "    ),\n)"
        )


@dataclass
class Workspace:
    reviews: dict[str, Review] = field(default_factory=dict)
    pins: list[str] = field(default_factory=list)
    history: list[tuple[str, str, str]] = field(default_factory=list)
    appearance: Appearance | None = None

    def encode(self):
        return json.dumps({"version": 1, **asdict(self)}, ensure_ascii=False, indent=2)

    @classmethod
    def decode(cls, raw):
        data = json.loads(raw)
        if not isinstance(data, dict) or data.get("version") != 1:
            raise ValueError("Unsupported workspace")
        reviews, pins, history = data["reviews"], data["pins"], data["history"]
        if (
            not isinstance(reviews, dict)
            or not isinstance(pins, list)
            or not isinstance(history, list)
        ):
            raise ValueError("Invalid workspace")
        result = cls()
        appearance = data.get("appearance")
        if appearance is not None:
            result.appearance = Appearance(
                windows=TitleBar(appearance["windows"]),
                macos=TitleBar(appearance["macos"]),
                dark=appearance["dark"],
                web=WebFrame(appearance.get("web", "full")),
            )
        for name, values in reviews.items():
            review = Review(**values)
            if review.verdict not in VERDICTS or not all(
                isinstance(v, str) for v in asdict(review).values()
            ):
                raise ValueError("Invalid review")
            result.reviews[name] = review
        if not all(isinstance(name, str) for name in pins):
            raise ValueError("Invalid pins")
        result.pins = list(dict.fromkeys(pins))
        for entry in history[:100]:
            if (
                not isinstance(entry, list)
                or len(entry) != 3
                or not all(isinstance(v, str) for v in entry)
            ):
                raise ValueError("Invalid activity")
            result.history.append(tuple(entry))
        return result


class SaveConflict(Exception):
    """A second writer changed the same record after it was opened."""

    def __init__(self, latest, key):
        super().__init__(
            f"{key} changed in another session. Review the latest version before retrying."
        )
        self.latest = latest
        self.key = key


def merge_workspace(base, proposed, latest):
    """Apply only this session's edits to the snapshot read under the writer lock."""
    reviews = latest.reviews.copy()
    for name in base.reviews.keys() | proposed.reviews.keys():
        old, new = base.reviews.get(name), proposed.reviews.get(name)
        if old == new:
            continue
        if reviews.get(name) not in (old, new):
            raise SaveConflict(latest, name)
        if new is None:
            reviews.pop(name, None)
        else:
            reviews[name] = new

    appearance = latest.appearance
    if proposed.appearance != base.appearance:
        if appearance not in (base.appearance, proposed.appearance):
            raise SaveConflict(latest, "Appearance")
        appearance = proposed.appearance

    added = [n for n in proposed.pins if n not in base.pins]
    removed = set(base.pins) - set(proposed.pins)
    pins = added + [n for n in latest.pins if n not in removed and n not in added]
    # _record prepends exactly one event. Appearance-only commits retain the list.
    events = [] if proposed.history == base.history else proposed.history[:1]
    return Workspace(reviews, pins, (events + latest.history)[:100], appearance)


@contextmanager
def desktop_writer(directory):
    # Lock a stable sibling because replacing the data file changes its identity.
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "reviews.lock").open("a+b") as lock:
        if sys.platform == "win32":
            import msvcrt

            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(lock, fcntl.LOCK_EX)
        yield  # Closing the descriptor releases the lock even on exceptions.


class LocalStore:
    """One private workspace for the current desktop user or browser origin."""

    def __init__(self, directory=None):
        self.directory = (
            Path(directory) if directory else Path.home() / ".yuktara" / "studio"
        )

    def load(self):
        if WEB:
            from backends.storage import read

            raw = read(STORAGE_KEY)
            return Workspace.decode(raw) if isinstance(raw, str) else Workspace()
        path = self.directory / "reviews.json"
        return (
            Workspace.decode(path.read_text(encoding="utf-8"))
            if path.exists()
            else Workspace()
        )

    def save(self, base, proposed):
        with desktop_writer(self.directory):
            merged = merge_workspace(base, proposed, self.load())
            temp = NamedTemporaryFile(
                dir=self.directory, delete=False, mode="w", encoding="utf-8"
            )
            try:
                with temp:
                    temp.write(merged.encode())
                    temp.flush()
                    os.fsync(temp.fileno())
                Path(temp.name).replace(self.directory / "reviews.json")
            finally:
                Path(temp.name).unlink(missing_ok=True)
            return merged

    async def save_web(self, base, proposed):
        from backends.storage import update

        return await update(
            STORAGE_KEY, lambda: merge_workspace(base, proposed, self.load())
        )


def _component_preview(name: str, theme: NativeTheme = _DEFAULT_THEME) -> LayoutNode:
    return studio.preview(name, theme)[0]


def _panel(
    title: str, *children: LayoutNode, theme: NativeTheme = _DEFAULT_THEME
) -> LayoutNode:
    node = UI.Column(
        _text(title, role="label", color=theme.muted, weight="semibold", theme=theme),
        UI.Row(
            *children,
            horizontalArrangement=Arrangement.spacedBy("12dp"),
            flexWrap=True,
            wrapSpacing=dp(12),
        ),
        verticalArrangement=Arrangement.spacedBy("12dp"),
    )
    node = (
        Modifier()
        .padding(dp(16))
        .background(theme.surface, radius=dp(theme.radius_large))
        .apply(node, theme)
    )
    node.shadow_elevation = 1
    return node


def _inventory_panel(title, names, theme=_DEFAULT_THEME, *, actions=None, hosts=None, report=None,
                     footer=None) -> LayoutNode:
    cards = []
    for name in names:
        preview, _ = studio.preview(name, theme, hosts=hosts, report=report)
        stage = LayoutNode.row(
            preview, clip_children=True, height=136, padding=Insets.all(16),
            background=theme.background, radius=theme.radius_large,
            main_align=MainAxisAlignment.CENTER, cross_align=Alignment.CENTER,
            accessibility_label=f"{name} preview",
        )
        if footer:
            details = [stage, footer(name)]
        else:
            details = [_text(name, weight="semibold", theme=theme), stage]
            if actions:
                details.append(actions(name))
        card = LayoutNode.column(
            *details, spacing=theme.space_2, padding=Insets.all(theme.space_2),
            background=theme.surface, shadow_elevation=1,
            radius=theme.radius_large + theme.space_2, accessibility_role="group", accessibility_label=name,
        )
        cards.append(card)
    grid = LayoutNode("grid", cards, grid_columns=6, grid_min_column_width=256,
                      grid_column_gap=16, grid_row_gap=16, accessibility_role="group",
                      accessibility_label=title)
    if footer:
        return grid
    return LayoutNode.column(_text(title, role="title", weight="semibold", theme=theme),
                             grid, spacing=12)


class ComponentGallery:
    """Own one studio's navigation, search field, theme and demonstration state."""

    def __init__(
        self,
        theme=None,
        *,
        initial_page="Overview",
        window=None,
        store=None,
        services=None,
    ):
        self.window = window
        self.services = services
        self.appearance = mutable_state_of(theme or NativeTheme())
        page = initial_page if initial_page in GALLERY_PAGES else "Overview"
        self.location = mutable_state_of(Location(page))
        self.store = store
        self.storage_error = ""
        try:
            workspace = store.load() if store else Workspace()
        except Exception as exc:
            # A malformed file or blocked browser storage must never be overwritten.
            workspace = Workspace()
            self.storage_error = f"Storage unavailable. Changes are session only. {exc}"
        self.workspace = mutable_state_of(workspace)
        preferences = workspace.appearance or Appearance(dark=self.theme.is_dark)
        self.preferences = mutable_state_of(preferences)
        if WEB and services is not None:
            services.set_web_style(preferences.web_style())
        if workspace.appearance is not None:
            self.appearance.value = (
                NativeTheme.dark() if preferences.dark else NativeTheme.light()
            )
            if window is not None:
                window.configure_native_title_bar(
                    mode=preferences.mode(), dark=preferences.dark
                )
        self.selected = mutable_state_of("Button")
        self.recent = list(dict.fromkeys(n for n, action, _ in workspace.history
                                        if action == "Viewed" and n in FAMILY))[:8]
        self.inspecting = mutable_state_of(False)
        self.list_view = mutable_state_of(False)
        self.drawer = mutable_state_of(False)
        self.edits = {}
        self.preview_hosts = {"window": window, "services": services}
        self.drafts = {}
        self.draft_bases = {}
        self.conflicts = mutable_state_of(frozenset())
        self.appearance_base = workspace.appearance
        self.saving = False
        self.filter_by = mutable_state_of("All")
        self.pinned_only = mutable_state_of(False)
        self.visible_rows = mutable_state_of(6)
        self.queue_sort = (None, False)
        self._create_controls(self.theme)

    @property
    def theme(self):
        return self.appearance.value

    @property
    def form_values(self):
        name = self.selected.value
        if name not in self.drafts:
            saved = self.workspace.value.reviews.get(name)
            self.draft_bases[name] = saved
            self.drafts[name] = self._fields(saved)
        return self.drafts[name]

    @staticmethod
    def _fields(saved):
        return (
            {}
            if not saved
            else {
                "Full name": saved.reviewer,
                "Notes": saved.notes,
                "Verdict": saved.verdict,
            }
        )

    def _adopt(self, latest, base, proposed):
        # An unrelated pin can bring in a remote review while its form is open.
        # Refresh untouched forms, but keep dirty forms tied to the original version.
        conflicts = set()
        for name, draft in self.drafts.items():
            old = self.draft_bases[name]
            saved = latest.reviews.get(name)
            own_edit = proposed.reviews.get(name) != base.reviews.get(name)
            if draft == self._fields(old) or (
                own_edit
                and saved
                and draft.get("Full name", "").strip() == saved.reviewer
                and draft.get("Notes", "").strip() == saved.notes
                and draft.get("Verdict", VERDICTS[0]) == saved.verdict
            ):
                draft.clear()
                draft.update(self._fields(saved))
                self.draft_bases[name] = saved
            elif own_edit:
                self.draft_bases[name] = saved
            elif old != saved:
                conflicts.add(name)
        if proposed.appearance != base.appearance:
            self.appearance_base = latest.appearance
        self.workspace.value = latest
        self.conflicts.value = frozenset(conflicts)

    def resolve_review(self, name, *, keep):
        saved = self.workspace.value.reviews.get(name)
        if not keep:
            self.drafts[name] = self._fields(saved)
        self.draft_bases[name] = saved
        self.conflicts.value = self.conflicts.value - {name}
        self.report(
            "Draft retained. Save to replace the stored review."
            if keep
            else "Saved version loaded."
        )

    def _commit(self, workspace, message):
        if self.saving:
            self.report("A save is in progress. Retry when it finishes.")
            return False
        base = self.workspace.value

        def failed(exc):
            if isinstance(exc, SaveConflict):
                self._adopt(exc.latest, base, base)
            self.report(f"Could not save changes. {exc}")
            return False

        def complete(latest):
            self._adopt(latest, base, workspace)
            self.report(
                message
                if self.store and not self.storage_error
                else f"{message} (session only)"
            )
            return True

        if not self.store or self.storage_error:
            return complete(workspace)
        if WEB:
            import asyncio

            async def save():
                try:
                    latest = await self.store.save_web(base, workspace)
                except Exception as exc:
                    failed(exc)
                else:
                    complete(latest)
                finally:
                    self.saving = False

            self.saving = True
            self.report("Saving changes…")
            asyncio.ensure_future(save())
            return True
        try:
            latest = self.store.save(base, workspace)
        except Exception as exc:
            return failed(exc)
        return complete(latest)

    def _record(self, name, action, **changes):
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        current = self.workspace.value
        history = [(name, action, stamp), *current.history[:99]]
        return self._commit(
            replace(current, history=history, **changes), f"{name} · {action}"
        )

    def toggle_pin(self, name):
        pins = self.workspace.value.pins.copy()
        if name in pins:
            pins.remove(name)
            return self._record(name, "Unpinned", pins=pins)
        return self._record(name, "Pinned", pins=[name, *pins])

    def save_review(self):
        name = self.selected.value
        draft = {
            "Full name": "",
            "Notes": "",
            "Verdict": VERDICTS[0],
            **self.form_values,
        }
        if self.draft_bases[name] != self.workspace.value.reviews.get(name):
            self.report(
                "This review changed elsewhere. Choose the saved version or keep your draft."
            )
            return False
        reviewer, notes = draft["Full name"].strip(), draft["Notes"].strip()
        if not reviewer:
            self.report("Enter your full name before saving.")
            return False
        if draft["Verdict"] == "Needs work" and not notes:
            self.report("Describe what needs work before saving.")
            return False
        review = Review(
            reviewer, draft["Verdict"], notes, datetime.now(timezone.utc).isoformat()
        )
        return self._record(
            name,
            f"Reviewed · {review.verdict}",
            reviews={**self.workspace.value.reviews, name: review},
        )

    def delete_review(self, name):
        if name in self.conflicts.value:
            self.report("Resolve the changed review before deleting it.")
            return False
        reviews = self.workspace.value.reviews.copy()
        if reviews.pop(name, None) is None:
            return False
        return self._record(name, "Review deleted", reviews=reviews)

    def export(self):
        if self.services is None:
            self.report("Open Component Studio to export a workspace.")
            return
        name = datetime.now().strftime("yuktara-reviews-%Y%m%d-%H%M%S.json")
        message = "Download requested" if WEB else "Workspace exported"
        self.services.save_text(
            name, self.workspace.value.encode(), self._completed(message)
        )

    def _completed(self, message):
        def finish(error):
            if error:
                self.report(error)
            else:
                self.show_toast(message)

        return finish

    def _apply_system_theme(self):
        mode = self.services.system_theme
        if mode:
            self.switch_theme(mode)
            self.report(f"Applied system appearance ({mode})")
        else:
            self.report("System appearance unavailable.")

    def review(self, name):
        self.selected.value = name
        self.navigate("Inputs & Forms")
        self.report(f"Reviewing {name}")

    def _pin_button(self, name):
        pinned = name in self.workspace.value.pins
        return (public_ui.FilledTonalButton if pinned else public_ui.OutlinedButton)(
            lambda: self.toggle_pin(name),
            'Unpin' if pinned else 'Pin',
            content_padding=public_ui.PaddingValues.symmetric(horizontal=dp(12), vertical=dp(8)),
            theme=self.theme,
        )

    def _review_button(self, name):
        label = "Edit review" if name in self.workspace.value.reviews else "Review"
        return public_ui.Button(
            lambda: self.review(name),
            label,
            content_padding=public_ui.PaddingValues.symmetric(horizontal=dp(12), vertical=dp(8)),
            theme=self.theme,
        )

    def _actions(self, name):
        return LayoutNode.row(
            self._review_button(name), self._pin_button(name), spacing=8
        )

    def _create_controls(self, theme):
        self.feedback = _text(
            self.storage_error or "Select a component name to inspect it.",
            role="caption",
            color=theme.muted,
            theme=theme,
        )
        self.search = self._search_bar(self.location.value.query, theme)

    def _search_bar(self, value, theme):
        return ui.SearchBar(
            value=value,
            label=None,
            modifier=Modifier().width(dp(224)),
            placeholder="Search components",
            on_change=self._filter,
            theme=theme,
        ).build()

    def report(self, message):
        # Keep feedback local so an edit or drag never rebuilds the active page.
        self.feedback.text = message
        self.feedback.accessibility_label = message

    def navigate(self, page):
        self.drawer.value = False
        current = self.location.value
        if current.query:
            self.search = self._search_bar("", self.theme)
        self.report(f"Viewing {page}")
        self.location.value = Location(page, family=current.family)

    def _filter(self, query):
        self.report(
            f"Search results for “{query}”"
            if query.strip()
            else "Viewing All Components"
        )
        self.location.value = Location(
            "All Components" if query.strip() else "Overview", query, self.location.value.family
        )

    def switch_theme(self, mode):
        dark = mode == "dark"
        if dark == self.theme.is_dark:
            return
        if self.window is not None:
            self.window.configure_native_title_bar(dark=dark)
        theme = NativeTheme.dark() if dark else NativeTheme.light()
        self._create_controls(theme)
        self.preferences.value = replace(self.preferences.value, dark=dark)
        if WEB and self.services is not None:
            self.services.set_web_style(self.preferences.value.web_style())
        self.appearance.value = theme
        self.report(f"{mode.title()} theme selected")

    def _modal(self, factory, *, sheet=False):
        manager = LocalOverlayManager.current
        if manager is None:
            self.report("Open the interactive gallery to use overlays.")
            return

        def close(message=None):
            manager.dismiss(handle, reason="selected")
            if message:
                self.report(message)

        content = factory(close).build()
        if sheet:
            handle = manager.show(
                content, kind="custom", placement="bottom", modal=True
            )
        else:
            handle = manager.show_dialog(content)

    def open_alert(self):
        name = self.selected.value

        def confirm(close):
            close()
            self.delete_review(name)

        self._modal(
            lambda close: ui.AlertDialog(
                title=f"Delete the review for {name}?",
                subtitle="This removes the saved verdict and notes. Your pins are kept.",
                destructive=True,
                confirm_label="Delete review",
                cancel_label="Cancel",
                on_confirm=lambda _e=None: confirm(close),
                on_cancel=lambda _e=None: close("Dialog cancelled."),
                theme=self.theme,
            )
        )

    def open_sheet(self):
        def sheet(close):
            return ui.BottomSheet(
                title="Theme details",
                content=LayoutNode.column(
                    _text(
                        f"Primary color  #{self.theme.primary & 0xFFFFFF:06X}",
                        theme=self.theme,
                    ),
                    _text(f"Renderer  {RENDERER_NAME}", theme=self.theme),
                    public_ui.Button(
                        lambda: close(),
                        content=lambda: (public_ui.Icon('check', size=dp(18)), public_ui.Text('Done')),
                        theme=self.theme,
                    ),
                    spacing=12,
                ),
                theme=self.theme,
            )

        self._modal(sheet, sheet=True)

    def show_toast(self, message):
        manager = LocalOverlayManager.current
        if manager is not None:
            manager.show_toast(
                ui.Toast(message, icon="circle-check", theme=self.theme).build(),
                duration_ms=2200,
            )
        self.report(message)

    def open_spotlight(self):
        def palette(close):
            def command(action):
                def run():
                    close()
                    action()

                return run

            pages = [
                (
                    page.title,
                    "Navigate",
                    page.icon,
                    command(lambda p=page: self.navigate(p.title)),
                )
                for page in _SECTIONS
            ]
            mode = "light" if self.theme.is_dark else "dark"
            return ui.Spotlight(
                commands=(
                    *pages,
                    (
                        "Switch Theme",
                        "Appearance",
                        "settings",
                        command(lambda: self.switch_theme(mode)),
                    ),
                    ("Export reviews", "Action", "save", command(self.export)),
                ),
                theme=self.theme,
            )

        self._modal(palette)

    def _status(self, name):
        review = self.workspace.value.reviews.get(name)
        return review.verdict if review else "Pending"

    def _queue(self):
        return [
            name
            for name in sorted(FAMILY)
            if (not self.pinned_only.value or name in self.workspace.value.pins)
            and (
                self.filter_by.value == "All"
                or self._status(name) == self.filter_by.value
            )
        ]

    def _next_pending(self):
        current = self.selected.value
        pending = {
            name
            for name in self._queue()
            if name != current and self._status(name) == "Pending"
        }
        if not pending:
            return None
        # Include the current row as a pivot even when saving removed it from Pending.
        order = sorted(pending | {current})
        column, descending = self.queue_sort
        if column is not None:

            def key(name):
                return (name, FAMILY[name], "Pending")[column].casefold()

            order.sort(key=key, reverse=descending)
        return order[(order.index(current) + 1) % len(order)]

    def _next_button(self):
        pending = self._next_pending()
        return public_ui.Button(
            lambda: self.review(pending),
            'Next pending' if pending else 'No other pending',
            enabled=pending is not None,
            theme=self.theme,
        )

    def _export_button(self):
        return public_ui.OutlinedButton(lambda: self.export(), 'Export JSON', theme=self.theme)

    def _delete_button(self):
        return public_ui.OutlinedButton(
            lambda: self.open_alert(),
            'Delete review',
            enabled=not (self.selected.value not in self.workspace.value.reviews),
            theme=self.theme,
        )

    def _cards(self, title, names, empty):
        t = self.theme
        if not names:
            return _panel(title, _text(empty, color=t.muted, theme=t), theme=t)
        return _inventory_panel(title, names, theme=t, actions=self._actions)

    def _button(self, label, action, *, active=False):
        return (public_ui.Button if active else public_ui.OutlinedButton)(
            lambda: action(),
            label,
            content_padding=public_ui.PaddingValues.symmetric(horizontal=dp(12), vertical=dp(8)),
            theme=self.theme,
        )

    def _links(self, names):
        return LayoutNode.row(*(self._button(n, lambda n=n: self.show(n)) for n in names),
                              flex_wrap=True, spacing=8, wrap_spacing=8)

    def show(self, name):
        self.selected.value = name
        self.drawer.value = False
        self.inspecting.value = False
        self.recent = [name, *(n for n in self.recent if n != name)][:8]
        self.location.value = replace(self.location.value, detail=name)
        self._record(name, "Viewed")

    def _browse(self):
        self.location.value = replace(self.location.value, detail="")
        self.drawer.value = False

    def _matches(self, loc):
        if loc.query.strip():
            return studio.search(loc.query)
        if loc.page == "All Components":
            return CATEGORIES[loc.family][1]
        featured = ("Button", "Switch", "Slider", "TextField", "Checkbox", "SegmentedButton",
                    "Dropdown", "Stepper", "Tabs", "Badge", "AvatarGroup", "BarChart")
        return [*featured, *sorted(studio.WIDGETS.difference(featured))]

    def _card_footer(self, name, *, summary=False):
        t = self.theme
        pinned = name in self.workspace.value.pins
        label = ui.Text(name, weight="semibold", truncate=True, wrap=False, theme=t).build()
        if summary:
            category = ui.Text(FAMILY[name], role="caption", color=t.muted, theme=t,
                               truncate=True, wrap=False).build()
            label = LayoutNode.column(label, category, spacing=4)
        label.weight = 1
        inspect = _action(t, f"Inspect {name}", lambda: self.show(name), label,
                          _icon("chevron-right", t, size=16), weight=1, height=60 if summary else 40,
                          padding=Insets.symmetric(horizontal=8), radius=t.radius_medium, background=t.surface)
        favorite = _icon_action(t, f"{'Unpin' if pinned else 'Pin'} {name}", "star",
                                lambda: self.toggle_pin(name), active=pinned)
        return LayoutNode.row(inspect, favorite, spacing=4, cross_align=Alignment.CENTER)

    def _view_switch(self):
        t = self.theme
        return LayoutNode.row(
            _icon_action(t, "Grid view", "layout-grid", lambda: setattr(self.list_view, "value", False),
                         active=not self.list_view.value),
            _icon_action(t, "List view", "menu", lambda: setattr(self.list_view, "value", True),
                         active=self.list_view.value),
            radius=t.radius_medium + 2, padding=Insets.all(2), background=t.surface,
            shadow_elevation=1, accessibility_label="View options",
        )

    def _pager(self, page, total):
        t = self.theme
        return LayoutNode.row(
            _icon_action(t, "Previous page", "chevron-left", lambda: self._set_page_number(page-1),
                         enabled=page > 1),
            _text(f"{page} / {total}", role="body-small", weight="semibold", theme=t),
            _icon_action(t, "Next page", "chevron-right", lambda: self._set_page_number(page+1),
                         enabled=page < total),
            cross_align=Alignment.CENTER, spacing=8, radius=t.radius_medium, background=t.surface,
            shadow_elevation=1, padding=Insets.all(2),
        )

    def _gallery(self):
        loc, t = self.location.value, self.theme
        names = self._matches(loc)
        title = "Component gallery" if loc.page == "Overview" else PAGES[loc.family]
        if loc.query.strip():
            title = "Search results"
        start = (loc.number - 1) * PAGE_SIZE
        total = (len(names) + PAGE_SIZE - 1) // PAGE_SIZE
        heading = LayoutNode.column(
            ui.Text(title, role="headline-medium", weight="bold", theme=t).build(),
            _caption(t, f"{len(names)} components" if len(names) != 1 else "1 component"),
            spacing=4,
        )
        panels = [LayoutNode.row(
            heading, LayoutNode.row(self._view_switch(),
                *([self._pager(loc.number, total)] if total > 1 else []), spacing=12),
            main_align=MainAxisAlignment.SPACE_BETWEEN, cross_align=Alignment.CENTER,
            flex_wrap=True, spacing=12, wrap_spacing=12,
        )]
        if not names:
            panels.append(LayoutNode.column(
                _icon("search", t, size=26), _text("No components found", weight="bold", theme=t),
                self._button("Clear search", lambda: self.navigate("Overview")),
                cross_align=Alignment.CENTER, spacing=16, padding=Insets.all(32),
                background=t.surface, radius=t.radius_large))
        else:
            visible = names[start:start+PAGE_SIZE]
            if self.list_view.value:
                panels.append(LayoutNode.column(
                    *(self._card_footer(n, summary=True) for n in visible),
                    background=t.surface, padding=Insets.all(10), radius=t.radius_large,
                    shadow_elevation=1, accessibility_label="Component list",
                ))
            else:
                panels.append(_inventory_panel("Live examples", visible, theme=t, footer=self._card_footer,
                                               hosts=self.preview_hosts, report=self.report))
            if total > 1:
                panels.append(LayoutNode.row(self._pager(loc.number, total),
                                             main_align=MainAxisAlignment.CENTER))
        return panels


    def overview(self):
        return self._gallery()

    def _copy(self, text):
        if self.services is None:
            self.report("Clipboard unavailable in this host")
            return
        self.services.copy_text(text, lambda error: self.report(str(error) if error else "Copied"))

    def _detail(self, name):
        t = self.theme
        meta = studio.metadata(name)
        adapter = studio.ADAPTERS[name]
        values = self.edits.setdefault(name, {})
        stage = LayoutNode.column(padding=Insets.all(20), min_height=180, clip_children=True,
                                  main_align=MainAxisAlignment.CENTER, cross_align=Alignment.CENTER,
                                  background=t.background, radius=max(0, t.radius_extra_large - t.space_4),
                                  accessibility_label="Live preview")
        import textwrap
        def lines(text):
            return [ui.Text(line or " ", role="body-small", selectable=True, theme=t).build()
                    for part in text.splitlines()
                    for line in (textwrap.wrap(part, 48, replace_whitespace=False,
                                               subsequent_indent="    ") or [""])]
        code = LayoutNode.column(spacing=2)
        status = ui.Text("", role="caption", theme=t).build()
        message = ui.Text("", role="caption", theme=t, color=t.muted).build()
        message.accessibility_live = "polite"

        def refresh(candidate=None):
            options = values if candidate is None else candidate
            node, error = studio.preview(name, t, options, self.preview_hosts,
                                         lambda text: setattr(message, "text", text))
            if candidate is not None:
                if error:
                    message.text = error
                    return
                values.update(candidate)
            stage.children[:] = [node]
            code.children[:] = lines(adapter.example(values))
            status.text = "Preview unavailable" if error else meta.status
            status.text_color = t.danger if error else t.muted
            message.text = ""

        def edit(key, raw, parse):
            try:
                value = parse(raw)
            except (ValueError, TypeError) as exc:
                message.text = f"{key} · {exc}"
                return
            refresh({**values, key: value})

        controls = LayoutNode.column(spacing=12)
        def reset():
            values.clear()
            controls.children[:] = self._editors(name, values, edit)
            refresh()
        controls.children[:] = self._editors(name, values, edit)
        refresh()
        def command(label, action, icon=None):
            children = [_icon(icon, t, color=t.primary, size=16)] if icon else []
            children.append(_text(label, role="body-small", weight="semibold", color=t.primary, theme=t))
            return _action(t, label, action, *children, height=40, spacing=8, radius=t.radius_medium,
                           background=t.surface, padding=Insets.symmetric(horizontal=12))

        inspector = LayoutNode.column(
            LayoutNode.row(_text("Properties", role="title", weight="bold", theme=t),
                           command("Reset", reset, "refresh-cw"),
                           main_align=MainAxisAlignment.SPACE_BETWEEN, cross_align=Alignment.CENTER),
            controls, spacing=20, padding=Insets.all(16), background=t.surface,
            radius=0, accessibility_label="Property inspector")

        def section(title, *nodes, action=None):
            header = LayoutNode.row(_text(title, weight="semibold", theme=t),
                                    *([action] if action else []),
                                    main_align=MainAxisAlignment.SPACE_BETWEEN,
                                    cross_align=Alignment.CENTER, flex_wrap=True)
            return LayoutNode.column(header, *nodes, spacing=12, padding=Insets.all(t.space_4),
                                     background=t.surface, shadow_elevation=1, radius=t.radius_extra_large)


        def copy(label, get):
            return command(label, lambda: self._copy(get()))
        imports = f"from {'yuktara.ui' if name in public_ui.WIDGETS else 'components'} import {name}"
        docs = [ui.Text(f"{k}  ·  {studio.parameter_help(k, p)}", theme=t, role="body-small").build()
                for k,p in meta.properties]
        content = [
            LayoutNode.row(command("Back", self._browse, "arrow-left"), self._actions(name),
                           main_align=MainAxisAlignment.SPACE_BETWEEN, cross_align=Alignment.CENTER,
                           flex_wrap=True, spacing=8, wrap_spacing=8),
            LayoutNode.column(
                LayoutNode.row(ui.Text(name, role="headline-medium", weight="bold", theme=t).build(), status,
                               spacing=12, cross_align=Alignment.CENTER, flex_wrap=True),
                ui.Text(meta.description, theme=t, color=t.muted).build(), spacing=8),
            section("Live preview" if name in studio.WIDGETS else "Reference", stage, message,
                    action=command("Replay", refresh, "refresh-cw")),

            section("Python", code, LayoutNode.row(copy("Copy example", lambda: adapter.example(values)),
                    copy("Copy import", lambda: imports), flex_wrap=True, spacing=8, wrap_spacing=8)),
            section("API", LayoutNode.column(*lines(meta.signature), spacing=2),
                    copy("Copy signature", lambda: meta.signature),
                    ui.Text("Variants  ·  " + (", ".join(meta.variants) or "No declared variants"),
                            theme=t).build(), *docs),
            section("Related", self._links(meta.related)),
        ]
        return content, inspector

    def _editors(self, name, values, edit):
        t = self.theme
        editors = []
        for key, value, choices, parse in studio.editable(name, values):
            def update(raw, k=key, converter=parse):
                edit(k, raw, converter)
            if isinstance(value, bool):
                node = ui.Switch(key, checked=value, on_change=update, theme=t).build()
            elif choices:
                node = ui.Dropdown(options=choices, value=str(value), label=key,
                                   on_change=update, modifier=Modifier().width(dp(220)), theme=t).build()
            else:
                text = studio.display_value(key, value)
                node = ui.TextField(label=key, value=text, on_change=update, modifier=Modifier().width(dp(220)), theme=t).build()
            editors.append(node)
        return editors or [ui.Text("No editable scalar properties.", theme=t, role="caption").build()]


    def buttons(self):
        t = self.theme
        name = self.selected.value
        platform = []
        if self.services is not None:
            platform.append(
                _panel(
                    "Device controls",
                    public_ui.Button(
                        lambda: self.services.copy_text(f"from {('component' if name in public_ui.__all__ else 'components')} import {name}", self._completed('Import copied')),
                        'Copy import',
                        theme=t,
                    ),
                    public_ui.FilledTonalButton(
                        lambda: self.services.toggle_fullscreen(self._completed('Fullscreen change requested')),
                        'Toggle fullscreen',
                        theme=t,
                    ),
                    public_ui.OutlinedButton(lambda: self._apply_system_theme(), 'Use system theme', theme=t),
                    theme=t,
                )
            )
        platform.append(self._title_bar_panel())
        return [
            _panel(
                f"{name}   /   {self._status(name)}",
                self._actions(name),
                self._delete_button(),
                self._next_button(),
                theme=t,
            ),
            _panel(
                "Workspace",
                self._export_button(),
                public_ui.FilledTonalButton(lambda: self.open_sheet(), 'Theme details', theme=t),
                public_ui.OutlinedButton(lambda: self.navigate('Overlays & Dialogs'), 'Activity log', theme=t),
                theme=t,
            ),
            *platform,
            self._cards("Preview", [name], ""),
        ]

    def preview_appearance(self, settings):
        if self.window is not None:
            self.window.configure_native_title_bar(
                mode=settings.mode(), dark=settings.dark
            )
        self.switch_theme("dark" if settings.dark else "light")
        self.preferences.value = settings
        if WEB and self.services is not None:
            self.services.set_web_style(settings.web_style())
        self.report("Preview updated. Save appearance to keep these settings.")

    def save_appearance(self):
        if self.appearance_base != self.workspace.value.appearance:
            self.report(
                "Appearance changed elsewhere. Revert to the saved settings before editing."
            )
            return False
        return self._commit(
            replace(self.workspace.value, appearance=self.preferences.value),
            "Appearance saved",
        )

    def revert_appearance(self):
        self.appearance_base = self.workspace.value.appearance
        self.preview_appearance(self.appearance_base or Appearance())

    def _title_bar_panel(self):
        t = self.theme
        settings = self.preferences.value
        saved = self.workspace.value.appearance or Appearance()
        active = "Configure desktop and web"
        if WEB and self.services is not None:
            blur = self.services.supports_css("backdrop-filter", "blur(1px)")
            active = (
                "Browser supports backdrop blur" if blur else "Solid glass fallback"
            )
        if self.window is not None and len(TitleBar.options()) > 1:
            effect = self.window.applied_title_bar_mode.replace("_", " ").title()
            active = f"Active effect: {effect}"

        def picker(label, key, options):
            def option(mode):
                selected = getattr(settings, key) == mode
                return (public_ui.Button if selected else public_ui.OutlinedButton)(
                    lambda: self.preview_appearance(replace(settings, **{key: mode})),
                    mode.value.replace('_', ' ').title(),
                    content_padding=public_ui.PaddingValues.symmetric(horizontal=dp(12), vertical=dp(8)),
                    theme=t,
                )

            return LayoutNode.row(
                _text(label, role="label", theme=t),
                *(option(mode) for mode in options),
                spacing=8,
                flex_wrap=True,
                wrap_spacing=8,
                cross_align=Alignment.CENTER,
            )

        controls = [
            public_ui.Button(
                lambda: self.save_appearance(),
                'Save appearance',
                content_padding=public_ui.PaddingValues.symmetric(horizontal=dp(12), vertical=dp(8)),
                theme=t,
            ),
            public_ui.OutlinedButton(
                lambda: self.revert_appearance(),
                'Revert',
                content_padding=public_ui.PaddingValues.symmetric(horizontal=dp(12), vertical=dp(8)),
                enabled=not (settings == saved and self.appearance_base == self.workspace.value.appearance),
                theme=t,
            ),
            public_ui.OutlinedButton(
                lambda: self.preview_appearance(Appearance()),
                'Reset defaults',
                content_padding=public_ui.PaddingValues.symmetric(horizontal=dp(12), vertical=dp(8)),
                theme=t,
            ),
        ]
        if self.services is not None:
            controls.append(
                public_ui.FilledTonalButton(
                    lambda: self.services.copy_text(settings.snippet(), self._completed('Window setup copied')),
                    'Copy code',
                    content_padding=public_ui.PaddingValues.symmetric(horizontal=dp(12), vertical=dp(8)),
                    theme=t,
                )
            )
        return _panel(
            f"Window appearance   /   {active}",
            LayoutNode.column(
                LayoutNode.row(*controls, spacing=8, flex_wrap=True, wrap_spacing=8),
                picker("Web", "web", WebFrame),
                picker("Windows", "windows", TitleBar.options("win32")),
                picker("macOS", "macos", TitleBar.options("darwin")),
                spacing=12,
                weight=1,
            ),
            theme=t,
        )

    def selection(self):
        t = self.theme
        names = self._queue()
        filters = _panel(
            "Review queue",
            public_ui.SegmentedButton(
                self.filter_by.value,
                lambda value: setattr(self.filter_by, 'value', value),
                options=('All', 'Pending', *VERDICTS),
                theme=t,
            ),
            ui.Switch(
                "Pinned only",
                checked=self.pinned_only.value,
                on_change=lambda value: setattr(self.pinned_only, "value", value),
                theme=t,
            ).build(),
            theme=t,
        )
        if not names:
            return [
                filters,
                _panel(
                    "No matches",
                    _text("Change the filters to see more components.", theme=t),
                    theme=t,
                ),
            ]

        def select(index):
            self.queue_sort = (grid.sort_column, grid.descending)
            self.review(names[index])

        grid = ui.DataGrid(
            headers=("Component", "Family", "Review"),
            rows=[(n, FAMILY[n], self._status(n)) for n in names],
            modifier=Modifier().width(dp(660)),
            body_height=44 * self.visible_rows.value,
            striped=True,
            sort_column=self.queue_sort[0],
            descending=self.queue_sort[1],
            on_select=select,
            theme=t,
        )
        return [
            filters,
            _panel(
                f"{len(names)} components   /   Select a row to review",
                _text(f"Visible rows   {self.visible_rows.value}", theme=t),
                ui.Slider(
                    value=self.visible_rows.value,
                    minimum=3,
                    maximum=10,
                    step=1,
                    on_change=lambda v: setattr(self.visible_rows, "value", int(v)),
                    theme=t,
                ).build(),
                theme=t,
            ),
            grid.build(),
        ]

    def inputs(self):
        t = self.theme
        name = self.selected.value
        draft = self.form_values
        saved = self.workspace.value.reviews.get(name)
        kind = studio.target_for(name)
        summary = (
            f"Saved as {saved.verdict} by {saved.reviewer}"
            if saved
            else "No saved review"
        )
        conflicts = []
        if name in self.conflicts.value:
            conflicts.append(
                _panel(
                    "Review changed in another session. Your draft is still below.",
                    public_ui.OutlinedButton(
                        lambda: self.resolve_review(name, keep=False),
                        'Load saved version',
                        theme=t,
                    ),
                    public_ui.Button(lambda: self.resolve_review(name, keep=True), 'Keep my draft', theme=t),
                    theme=t,
                )
            )
        return [
            *conflicts,
            _panel(
                f"Review {name}   /   {FAMILY[name]}",
                ui.TextField(
                    label="Full name",
                    placeholder="Your name",
                    required=True,
                    modifier=Modifier().width(dp(320)),
                    value=draft.get("Full name", ""),
                    max_length=64,
                    on_change=lambda v: draft.update({"Full name": v}),
                    theme=t,
                ).build(),
                public_ui.SegmentedButton(
                    draft.get('Verdict', VERDICTS[0]),
                    lambda v: draft.update(Verdict=v),
                    options=VERDICTS,
                    theme=t,
                ),
                theme=t,
            ),
            _panel(
                "Notes required for Needs work",
                ui.TextArea(
                    label="Notes",
                    placeholder="What did you observe?",
                    rows=3,
                    modifier=Modifier().width(dp(460)),
                    value=draft.get("Notes", ""),
                    on_change=lambda v: draft.update(Notes=v),
                    theme=t,
                ).build(),
                theme=t,
            ),
            _panel(
                summary,
                public_ui.Button(lambda: self.save_review(), 'Save review', theme=t),
                self._pin_button(name),
                self._delete_button(),
                self._next_button(),
                theme=t,
            ),
            _panel(
                f"{kind.__module__}.{name}", _component_preview(name, theme=t), theme=t
            ),
        ]

    def navigation_cards(self):
        state = self.workspace.value
        recent = sorted(
            (n for n in state.reviews if n in FAMILY),
            key=lambda n: state.reviews[n].updated,
            reverse=True,
        )
        pins = [n for n in state.pins if n in FAMILY]
        return [
            self._cards(
                "Recently reviewed", recent[:6], "Saved reviews will appear here."
            ),
            self._cards(
                "Pinned", pins[:12], "Choose Pin on any component to add a shortcut."
            ),
            _panel(
                "Find more",
                public_ui.Button(lambda: self.navigate('All Components'), 'All components', theme=self.theme),
                self._next_button(),
                theme=self.theme,
            ),
        ]

    def data_charts(self):
        t = self.theme
        rows = []
        for title, members in CATEGORIES:
            statuses = [self._status(name) for name in members]
            rows.append(
                (
                    title.split("\u00b7", 1)[-1].strip(),
                    len(members),
                    statuses.count("Ready"),
                    statuses.count("Needs work"),
                    statuses.count("Pending"),
                )
            )
        return [
            _panel(
                "Catalog distribution in family order",
                ui.BarChart(
                    "Components per family",
                    data=[row[1] for row in rows],
                    modifier=Modifier().size(dp(440), dp(140)),
                    theme=t,
                ).build(),
                self._export_button(),
                theme=t,
            ),
            _panel(
                "Select a family to browse its components",
                ui.DataGrid(
                    headers=("Family", "Total", "Ready", "Needs work", "Pending"),
                    rows=rows,
                    modifier=Modifier().width(dp(660)),
                    column_widths=(240, 90, 90, 130, 110),
                    striped=True,
                    on_select=self._select_family,
                    theme=t,
                ).build(),
                theme=t,
            ),
        ]

    def overlays(self):
        t = self.theme
        events = [
            ui.TimelineEvent(name, stamp[:19].replace("T", " ") + " UTC", action)
            for name, action, stamp in self.workspace.value.history
            if name in FAMILY
        ]
        log = (
            ui.Timeline(
                events=events, on_select=lambda event: self.review(event.title), theme=t
            ).build()
            if events
            else _text("Pin a component or save a review to start the log.", theme=t)
        )
        return [
            _panel(
                f"Workspace   /   {self.selected.value}",
                self._delete_button(),
                self._export_button(),
                public_ui.FilledTonalButton(lambda: self.open_sheet(), 'Theme details', theme=t),
                theme=t,
            ),
            _panel("Recent activity   /   Last 100 changes", log, theme=t),
        ]

    def _page(self, page: str) -> LayoutNode:
        """Return an entire family for scripts/render_component_catalogue.py."""
        return _inventory_panel(page, dict(CATEGORIES)[page], theme=self.theme)

    def catalog(self):
        t = self.theme
        loc = self.location.value
        query = loc.query.strip().casefold()
        panels = []
        if query:
            names = sorted(
                name for name in _API_COMPONENT_NAMES if query in name.casefold()
            )
            if not names:
                return [
                    _panel(
                        "No components found",
                        _text("Try Button, Card, Slider or Chart.", theme=t),
                        theme=t,
                    )
                ]
            title = f"{len(names)} results for “{loc.query.strip()}”"
        else:

            def family_button(index, title):
                selected = index == loc.family
                label = title.split("·", 1)[-1].strip()
                return (public_ui.Button if selected else public_ui.FilledTonalButton)(
                    lambda: self._select_family(index),
                    label,
                    content_padding=public_ui.PaddingValues.symmetric(horizontal=dp(12), vertical=dp(8)),
                    theme=t,
                )

            panels.append(
                _panel(
                    "Component families",
                    *(family_button(i, title) for i, title in enumerate(PAGES)),
                    theme=t,
                )
            )
            title, names = CATEGORIES[loc.family]

        total = (len(names) + PAGE_SIZE - 1) // PAGE_SIZE
        start = (loc.number - 1) * PAGE_SIZE
        if total > 1:
            panels.append(
                ui.Pagination(
                    current=loc.number,
                    total=total,
                    theme=t,
                    on_change=lambda number: self._set_page_number(number),
                ).build()
            )
        panels.append(
            _inventory_panel(
                title, names[start : start + PAGE_SIZE], theme=t, actions=self._actions
            )
        )
        return panels

    def _select_family(self, index):
        if self.location.value.query:
            self.search = self._search_bar("", self.theme)
        self.drawer.value = False
        self.location.value = Location("All Components", family=index)
        self.report(PAGES[index])

    def _set_page_number(self, number):
        self.location.value = replace(self.location.value, number=number, detail="")

    def _sidebar(self, location):
        t = self.theme

        def link(label, action, selected=False, icon=None, count=None):
            ink = t.primary if selected else t.foreground
            text = ui.Text(label, weight="semibold" if selected else "normal",
                           role="body-small", color=ink, truncate=True, wrap=False, theme=t).build()
            text.weight = 1
            children = [_icon(icon, t, color=t.primary if selected else t.muted)] if icon else []
            children.append(text)
            if count is not None:
                children.append(_caption(t, str(count)))
            return _action(t, label, action, *children, active=selected, height=40, spacing=12,
                           padding=Insets.symmetric(horizontal=12), radius=t.radius_medium,
                           background=t.primary_soft if selected else t.surface)

        def heading(label):
            return LayoutNode.row(_text(label, role="label", weight="semibold", color=t.muted, theme=t), padding=Insets(16, 8, 4, 12))

        rows = [link("All components", lambda: self.navigate("Overview"),
                     location.page == "Overview" and not location.detail,
                     "layout-grid", len(studio.WIDGETS))]
        if location.query.strip():
            matches = self._matches(location)
            rows.append(heading(f"{len(matches)} matches"))
            rows.extend(link(n, lambda n=n: self.show(n), location.detail == n)
                        for n in matches[:40])
        pins = [n for n in self.workspace.value.pins if n in FAMILY]
        for title, names in (("Favorites", pins), ("Recently viewed", self.recent)):
            if names:
                rows.append(heading(title))
                rows.extend(link(n, lambda n=n: self.show(n), location.detail == n) for n in names)
        rows.append(heading("Categories"))
        for i, (_, names) in enumerate(CATEGORIES):
            label, icon = _NAV_ITEMS[i]
            selected = location.page == "All Components" and not location.query and location.family == i
            rows.append(link(label, lambda i=i: self._select_family(i), selected, icon, len(names)))
            if selected:
                rows.extend(link(n, lambda n=n: self.show(n), location.detail == n) for n in names)
        rows.append(heading("Recently updated"))
        for name in ("Spreadsheet", "OfficeRibbon", "RichTextEditor", "TreeTable"):
            rows.append(link(name, lambda name=name: self.show(name), location.detail == name))
        rows.append(heading("Workspace"))
        rows.extend(link(p.title, lambda page=p.title: self.navigate(page),
                         location.page == p.title, p.icon) for p in _SECTIONS[1:-1])
        rows.append(self._export_button())
        body = LayoutNode.column(*rows, spacing=2, padding=Insets(right=6))
        return LayoutNode.column(self.search, LayoutNode.scroll(body, scroll_axis="vertical", weight=1,
                                 key="studio-navigation"), width=256, padding=Insets.all(16),
                                 background=t.surface, radius=0, spacing=16, accessibility_role="navigation")

    def _theme_toggle(self):
        t = self.theme
        mode = "light" if t.is_dark else "dark"
        return _icon_action(t, f"Switch to {mode} mode", "sun" if t.is_dark else "moon",
                            lambda: self.switch_theme(mode))

    def _header(self):
        t = self.theme
        shortcut = LayoutNode.box(_caption(t, "Ctrl K"), padding=Insets.symmetric(horizontal=8, vertical=2),
                                  background=t.surface_container_high, radius=t.radius_small)
        commands = _action(t, "Commands", self.open_spotlight, _icon("search", t),
                           _text("Commands", role="body-small", theme=t), shortcut,
                           padding=Insets.symmetric(horizontal=12), height=40,
                           spacing=12, radius=t.radius_medium, background=t.surface_container_low,
                           border_width=0)
        return LayoutNode.row(_company_brand(t), LayoutNode.box(weight=1), commands, self._theme_toggle(),
                              height=64, padding=Insets.symmetric(horizontal=16), spacing=12,
                              radius=0, cross_align=Alignment.CENTER, background=t.surface)


    def _status_bar(self):
        t = self.theme
        mode = "Dark" if t.is_dark else "Light"
        self.feedback.weight = 1
        self.feedback.text_clip = True
        self.feedback.text_max_lines = 1
        self.feedback.text_wrap = False
        bar = LayoutNode.row(
            self.feedback,
            _text(
                f"{mode} · {len(CATEGORIES)} categories",
                role="caption",
                color=t.muted,
                theme=t,
            ),
            padding=Insets.symmetric(horizontal=16, vertical=6),
            min_height=30, radius=0,
            background=t.surface,
            cross_align=Alignment.CENTER,
        )
        return bar

    def _shortcut(self, event):
        from components._keys import _MOD_CTRL, _KEY_LEFT, _KEY_RIGHT
        key = event.key
        if not key.modifiers & _MOD_CTRL:
            return False
        if key.keycode == ord("k"):
            self.open_spotlight()
        elif key.keycode == ord("b"):
            self.drawer.value = not self.drawer.value
        elif key.keycode in (_KEY_LEFT, _KEY_RIGHT):
            loc = self.location.value
            names = self._matches(loc)
            if not names:
                return False
            index = names.index(loc.detail) if loc.detail in names else -1
            self.show(names[(index + (1 if key.keycode == _KEY_RIGHT else -1)) % len(names)])
        else:
            return False
        return True

    def _screen(self):
        location = self.location.value
        inspector = None
        if location.detail:
            panels, inspector = self._detail(location.detail)
        elif location.page in ("Overview", "All Components"):
            panels = self._gallery()
        else:
            panels = getattr(self, _SECTIONS_BY_TITLE[location.page].builder)()
        if self.storage_error:
            panels.insert(0, ui.Text(self.storage_error, theme=self.theme).build())
        content = LayoutNode.column(*panels, spacing=20, padding=Insets.all(24))
        viewport = LayoutNode.scroll(content, weight=1, scroll_axis="vertical",
            key=f"studio:{location.detail or location.page}:{location.family}:{location.number}:{self.list_view.value}",
            accessibility_role="region", accessibility_label=location.detail or location.page)
        sidebar = self._sidebar(location)
        wide = [sidebar, viewport]
        compact = viewport
        if inspector:
            side = LayoutNode.scroll(inspector, width=284, scroll_axis="vertical",
                                     accessibility_label="Inspector")
            wide.append(side)
            tabs = public_ui.SegmentedButton(
                'Properties' if self.inspecting.value else 'Preview',
                lambda value: setattr(self.inspecting, 'value', value == 'Properties'),
                options=('Preview', 'Properties'),
                theme=self.theme,
            )
            compact = LayoutNode.column(tabs, LayoutNode.scroll(inspector, scroll_axis="vertical", weight=1)
                if self.inspecting.value else viewport, weight=1)
        desktop = LayoutNode.row(*wide, weight=1, cross_align=Alignment.STRETCH)
        medium = LayoutNode.row(sidebar, compact, weight=1, cross_align=Alignment.STRETCH)
        def drawer():
            self.drawer.value = not self.drawer.value
        t = self.theme
        small_header = LayoutNode.row(
            _icon_action(t, "Browse", "x" if self.drawer.value else "menu", drawer),
            _text("Studio", role="title", weight="bold", theme=t), LayoutNode.box(weight=1),
            _icon_action(t, "Commands", "search", self.open_spotlight), self._theme_toggle(),
            cross_align=Alignment.CENTER, padding=Insets.symmetric(horizontal=12),
            spacing=8, height=60, background=t.surface, radius=0)

        small = LayoutNode.column(small_header, compact, spacing=8)
        if self.drawer.value:
            small.children[-1] = LayoutNode.row(sidebar, weight=1, cross_align=Alignment.STRETCH)
        normal = LayoutNode.column(self._header(), desktop)
        middle = LayoutNode.column(self._header(), medium)
        body = ui.Responsive(variants=((0, small), (840, middle), (1160, normal)),
                             theme=self.theme).build()
        body.weight = 1
        root = LayoutNode.column(body, self._status_bar(), background=self.theme.background,
            accessibility_role="main", accessibility_label="Yuktara Component Studio")
        root.on_shortcut = self._shortcut
        return root


    def build(self) -> LayoutNode:
        return composable(self._screen)()


def build_component_gallery(
    theme=None, *, initial_page="Overview", window=None
) -> LayoutNode:
    """Build a standalone studio for native, browser and offscreen hosts."""
    return ComponentGallery(theme, initial_page=initial_page, window=window).build()


def main(*, max_frames=None) -> None:
    app = DesktopApp(
        title="YUKTARA Technologies",
        resizable=True,
        icon_path=str(files("assets").joinpath("logos", "company-logo.ico")),
        title_bar_mode=TitleBar.NATIVE,
        title_bar_dark=False,
    )
    app.run(
        lambda: ComponentGallery(
            window=app.window, store=LocalStore(), services=app.services
        ).build(),
        max_frames=max_frames,
    )


if __name__ == "__main__":
    main()
