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

import component as public_ui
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
        weight=weight,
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


def _company_brand(theme: NativeTheme) -> LayoutNode:
    wordmark = LayoutNode.column(
        ui.Text(
            "YUKTARA",
            role="label",
            color=theme.foreground,
            weight="bold",
            wrap=False,
            theme=theme,
        ).build(),
        ui.Text(
            "TECHNOLOGIES",
            role="caption",
            color=theme.muted,
            weight="semibold",
            wrap=False,
            theme=theme,
        ).build(),
        spacing=0,
    )
    return LayoutNode.row(
        _company_logo(),
        wordmark,
        spacing=8,
        cross_align=Alignment.CENTER,
        accessibility_role="toolbar",
        accessibility_label="Yuktara Technologies",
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
            spacing=12,
            flex_wrap=True,
            wrap_spacing=12,
        ),
        spacing=12,
    )
    node = (
        Modifier()
        .padding(18)
        .background(theme.surface, radius=theme.radius_large)
        .border(1, theme.outline_variant, radius=theme.radius_large)
        .apply(node, theme)
    )
    node.shadow_elevation = 1
    return node


def _inventory_panel(title, names, theme=_DEFAULT_THEME, *, actions=None, hosts=None, report=None) -> LayoutNode:
    previews = []
    for name in names:
        previews.append(
            LayoutNode.column(
                _text(name, role="label", theme=theme),
                LayoutNode.row(
                    studio.preview(name, theme, hosts=hosts, report=report)[0],
                    clip_children=True,
                    width=212,
                    height=112,
                    main_align=MainAxisAlignment.CENTER,
                    cross_align=Alignment.CENTER,
                ),
                *([actions(name)] if actions else []),
                spacing=7,
                padding=Insets.all(10),
                width=232,
                background=theme.surface_container_low,
                border_color=theme.outline_variant,
                border_width=1,
                radius=12,
            )
        )
    return LayoutNode.column(
        _text(title, role="title", theme=theme),
        LayoutNode.row(
            *previews,
            spacing=10,
            flex_wrap=True,
            wrap_spacing=10,
            cross_align=Alignment.STRETCH,
        ),
        spacing=12,
        padding=Insets.all(16),
        background=theme.surface,
        border_color=theme.outline_variant,
        border_width=1,
        radius=16,
        accessibility_role="group",
        accessibility_label=title,
    )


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
        return ui.Button(
            "Unpin" if pinned else "Pin",
            variant="secondary" if pinned else "outline",
            size="small",
            on_click=lambda _: self.toggle_pin(name),
            theme=self.theme,
        ).build()

    def _review_button(self, name):
        label = "Edit review" if name in self.workspace.value.reviews else "Review"
        return ui.Button(
            label, size="small", on_click=lambda _: self.review(name), theme=self.theme
        ).build()

    def _actions(self, name):
        return LayoutNode.row(
            self._review_button(name), self._pin_button(name), spacing=8
        )

    def _create_controls(self, theme):
        self.feedback = _text(
            self.storage_error or "Try a preview or select Inspect. Ctrl + arrows moves between examples.",
            role="caption",
            color=theme.muted,
            theme=theme,
        )
        self.search = self._search_bar(self.location.value.query, theme)

    def _search_bar(self, value, theme):
        return ui.SearchBar(
            value=value,
            label=None,
            width=224,
            placeholder="Name or property",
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
            "All Components", query, self.location.value.family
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
                    ui.Button(
                        "Done",
                        icon="check",
                        on_click=lambda _e=None: close(),
                        theme=self.theme,
                    ).build(),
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
        return ui.Button(
            "Next pending" if pending else "No other pending",
            disabled=pending is None,
            on_click=lambda _: self.review(pending),
            theme=self.theme,
        ).build()

    def _export_button(self):
        return ui.Button(
            "Export JSON",
            variant="outline",
            on_click=lambda _: self.export(),
            theme=self.theme,
        ).build()

    def _delete_button(self):
        return ui.Button(
            "Delete review",
            disabled=self.selected.value not in self.workspace.value.reviews,
            variant="outline",
            on_click=lambda _: self.open_alert(),
            theme=self.theme,
        ).build()

    def _cards(self, title, names, empty):
        t = self.theme
        if not names:
            return _panel(title, _text(empty, color=t.muted, theme=t), theme=t)
        return _inventory_panel(title, names, theme=t, actions=self._actions)

    def _button(self, label, action, *, active=False):
        return ui.Button(label, size="small", variant="primary" if active else "outline",
                         theme=self.theme, on_click=lambda e=None: action()).build()

    def _links(self, names):
        return LayoutNode.row(*(self._button(n, lambda n=n: self.show(n)) for n in names),
                              flex_wrap=True, spacing=6, wrap_spacing=6)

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
        featured = ("Button", "Switch", "Slider", "TextField", "Checkbox", "SegmentedControl",
                    "Dropdown", "Stepper", "Tabs", "Badge", "AvatarGroup", "BarChart")
        return [*featured, *sorted(studio.WIDGETS.difference(featured))]

    def _gallery(self):
        loc = self.location.value
        names = self._matches(loc)
        title = "Components" if loc.page == "Overview" else PAGES[loc.family]
        if loc.query.strip():
            title = "Search results"
        start = (loc.number-1)*PAGE_SIZE
        total = (len(names)+PAGE_SIZE-1)//PAGE_SIZE
        panels = [LayoutNode.row(_text(f"{title}  ·  {len(names)}", role="title", theme=self.theme),
                                 flex_wrap=True, spacing=10)]
        if loc.page == "Overview":
            pins = [n for n in self.workspace.value.pins if n in FAMILY]
            if pins or self.recent:
                panels.append(_panel("Favorites and recent views",
                                     self._links(tuple(dict.fromkeys(pins+self.recent))[:8]), theme=self.theme))
            host_count = sum(bool(studio.ADAPTERS[n].hosts) for n in studio.WIDGETS)
            panels.append(ui.Text(
                f"{len(studio.WIDGETS)} widgets  ·  {host_count} use host services  ·  "
                f"{len(FAMILY)-len(studio.WIDGETS)} supporting exports",
                role="caption", color=self.theme.muted, theme=self.theme).build())
            panels.append(_panel("Recently updated", self._links(
                ("Spreadsheet", "OfficeRibbon", "RichTextEditor", "TreeTable")), theme=self.theme))
        if total > 1:
            pager = ui.Pagination(current=loc.number, total=total, theme=self.theme,
                                  on_change=self._set_page_number).build()
            pager.flex_wrap = True
            pager.wrap_spacing = 4
            panels.append(pager)
        if not names:
            panels.append(_text("No matches. Try loading, Button or Slider.", theme=self.theme))
        else:
            def actions(name):
                return LayoutNode.row(self._button("Inspect", lambda: self.show(name), active=True),
                                      self._pin_button(name), spacing=6)
            panels.append(_inventory_panel("Live examples", names[start:start+PAGE_SIZE],
                                           theme=self.theme, actions=actions, hosts=self.preview_hosts,
                                           report=self.report))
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
        stage = LayoutNode.column(padding=Insets.all(16), min_height=110, clip_children=True,
                                  background=t.surface_container_low, radius=t.radius_medium,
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
        inspector = LayoutNode.column(
            LayoutNode.row(_text("Properties", role="title", theme=t), self._button("Reset", reset),
                           spacing=12, cross_align=Alignment.CENTER), controls, spacing=16,
            padding=Insets.all(14), background=t.surface, radius=t.radius_large,
            border_width=1, border_color=t.outline_variant, accessibility_label="Property inspector")
        def section(title, *nodes):
            return LayoutNode.column(_text(title, role="label", weight="semibold", theme=t), *nodes,
                                     spacing=10, padding=Insets.all(16), background=t.surface,
                                     border_width=1, border_color=t.outline_variant, radius=t.radius_large)
        def copy(label, get):
            return self._button(label, lambda: self._copy(get()))
        imports = f"from components import {name}"
        docs = [ui.Text(f"{k}  ·  {studio.parameter_help(k, p)}", theme=t, role="body-small").build()
                for k,p in meta.properties]
        content = [
            LayoutNode.row(self._button("Back", self._browse), self._actions(name),
                           flex_wrap=True, spacing=8, wrap_spacing=6),
            ui.Text(name, role="headline", weight="bold", theme=t).build(), status,
            ui.Text(meta.description, theme=t).build(),
            section("Live preview" if name in studio.WIDGETS else "Reference", stage, message,
                    self._button("Replay", refresh)),
            section("Python", code, LayoutNode.row(copy("Copy example", lambda: adapter.example(values)),
                    copy("Copy import", lambda: imports), flex_wrap=True, spacing=8, wrap_spacing=6)),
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
                                   on_change=update, width=220, theme=t).build()
            else:
                text = studio.display_value(key, value)
                node = ui.TextField(label=key, value=text, on_change=update, width=220, theme=t).build()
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
                    ui.Button(
                        "Copy import",
                        on_click=lambda _: self.services.copy_text(
                            f"from {'component' if name in public_ui.__all__ else 'components'} import {name}",
                            self._completed("Import copied"),
                        ),
                        theme=t,
                    ).build(),
                    ui.Button(
                        "Toggle fullscreen",
                        variant="secondary",
                        on_click=lambda _: self.services.toggle_fullscreen(
                            self._completed("Fullscreen change requested")
                        ),
                        theme=t,
                    ).build(),
                    ui.Button(
                        "Use system theme",
                        variant="outline",
                        on_click=lambda _: self._apply_system_theme(),
                        theme=t,
                    ).build(),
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
                ui.Button(
                    "Theme details",
                    variant="secondary",
                    on_click=lambda _: self.open_sheet(),
                    theme=t,
                ).build(),
                ui.Button(
                    "Activity log",
                    variant="outline",
                    on_click=lambda _: self.navigate("Overlays & Dialogs"),
                    theme=t,
                ).build(),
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
                return ui.Button(
                    mode.value.replace("_", " ").title(),
                    size="small",
                    variant="primary" if selected else "outline",
                    on_click=lambda _: self.preview_appearance(
                        replace(settings, **{key: mode})
                    ),
                    theme=t,
                ).build()

            return LayoutNode.row(
                _text(label, role="label", theme=t),
                *(option(mode) for mode in options),
                spacing=6,
                flex_wrap=True,
                wrap_spacing=6,
                cross_align=Alignment.CENTER,
            )

        controls = [
            ui.Button(
                "Save appearance",
                size="small",
                on_click=lambda _: self.save_appearance(),
                theme=t,
            ).build(),
            ui.Button(
                "Revert",
                size="small",
                variant="outline",
                disabled=settings == saved
                and self.appearance_base == self.workspace.value.appearance,
                on_click=lambda _: self.revert_appearance(),
                theme=t,
            ).build(),
            ui.Button(
                "Reset defaults",
                size="small",
                variant="outline",
                on_click=lambda _: self.preview_appearance(Appearance()),
                theme=t,
            ).build(),
        ]
        if self.services is not None:
            controls.append(
                ui.Button(
                    "Copy code",
                    variant="secondary",
                    size="small",
                    on_click=lambda _: self.services.copy_text(
                        settings.snippet(), self._completed("Window setup copied")
                    ),
                    theme=t,
                ).build()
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
            ui.SegmentedControl(
                ("All", "Pending", *VERDICTS),
                value=self.filter_by.value,
                on_change=lambda value: setattr(self.filter_by, "value", value),
                theme=t,
            ).build(),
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
            width=660,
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
        kind = getattr(ui, name)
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
                    ui.Button(
                        "Load saved version",
                        variant="outline",
                        on_click=lambda _: self.resolve_review(name, keep=False),
                        theme=t,
                    ).build(),
                    ui.Button(
                        "Keep my draft",
                        on_click=lambda _: self.resolve_review(name, keep=True),
                        theme=t,
                    ).build(),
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
                    width=320,
                    value=draft.get("Full name", ""),
                    max_length=64,
                    on_change=lambda v: draft.update({"Full name": v}),
                    theme=t,
                ).build(),
                ui.SegmentedControl(
                    VERDICTS,
                    value=draft.get("Verdict", VERDICTS[0]),
                    on_change=lambda v: draft.update(Verdict=v),
                    theme=t,
                ).build(),
                theme=t,
            ),
            _panel(
                "Notes required for Needs work",
                ui.TextArea(
                    label="Notes",
                    placeholder="What did you observe?",
                    rows=3,
                    width=460,
                    value=draft.get("Notes", ""),
                    on_change=lambda v: draft.update(Notes=v),
                    theme=t,
                ).build(),
                theme=t,
            ),
            _panel(
                summary,
                ui.Button(
                    "Save review", on_click=lambda _: self.save_review(), theme=t
                ).build(),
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
                ui.Button(
                    "All components",
                    on_click=lambda _: self.navigate("All Components"),
                    theme=self.theme,
                ).build(),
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
                    width=440,
                    height=140,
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
                    width=660,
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
                ui.Button(
                    "Theme details",
                    variant="secondary",
                    on_click=lambda _: self.open_sheet(),
                    theme=t,
                ).build(),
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
                return ui.Button(
                    label,
                    size="small",
                    variant="primary" if selected else "secondary",
                    on_click=lambda _: self._select_family(index),
                    theme=t,
                ).build()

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
        def link(label, action, selected=False):
            node = ui.Text(label, weight="semibold" if selected else "normal", role="body-small",
                           color=t.primary if selected else t.foreground, theme=t).build()
            node.padding = Insets.symmetric(horizontal=10, vertical=8)
            node.radius = t.radius_medium
            node.background = t.primary_soft if selected else None
            resting = node.background
            node.on_pointer_enter = lambda e: setattr(node, "background", t.surface_container_high)
            node.on_pointer_leave = lambda e: setattr(node, "background", resting)
            node.on_click = lambda e=None: action()
            node.accessibility_role = "button"
            node.accessibility_label = label
            node.accessibility_selected = selected
            node.focus_ring_color = t.focus
            return node
        def heading(label):
            return _text(label, role="caption", color=t.muted, weight="bold", theme=t)
        rows = [link("All widgets", lambda: self.navigate("Overview"),
                     location.page == "Overview" and not location.detail)]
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
        rows.append(heading("Browse by category"))
        for i, (title, names) in enumerate(CATEGORIES):
            selected = location.page == "All Components" and not location.query and location.family == i
            rows.append(link(f"{title}  ·  {len(names)}", lambda i=i: self._select_family(i), selected))
            if selected:
                rows.extend(link("   "+n, lambda n=n: self.show(n), location.detail == n) for n in names)
        rows.append(heading("Workspace"))
        rows.extend(link(p.title, lambda page=p.title: self.navigate(page)) for p in _SECTIONS[1:-1])
        rows.append(self._export_button())
        body = LayoutNode.column(*rows, spacing=4)
        return LayoutNode.column(self.search, LayoutNode.scroll(body, scroll_axis="vertical", weight=1,
                                 key="studio-navigation"), width=254, padding=Insets.all(12),
                                 background=t.surface, spacing=10, accessibility_role="navigation")


    def _header(self):
        t = self.theme
        return ui.AppBar(
            "Component Studio",
            leading=_company_brand(t),
            actions=(
                ui.Button(
                    "Commands · Ctrl+K",
                    variant="glass",
                    size="small",
                    icon="search",
                    on_click=lambda _: self.open_spotlight(),
                    theme=t,
                ).build(),
                ui.SegmentedControl(
                    ("Light", "Dark"),
                    value="Dark" if t.is_dark else "Light",
                    on_change=lambda value: self.switch_theme(value.lower()),
                    theme=t,
                ).build(),
                ui.Badge(
                    f"{len(_API_COMPONENT_NAMES)} exports", variant="primary", theme=t
                ),
            ),
            prominent=True,
            glass=False,
            theme=t,
        ).build()

    def _status_bar(self):
        t = self.theme
        mode = "Dark" if t.is_dark else "Light"
        self.feedback.weight = 1
        self.feedback.text_clip = True
        bar = LayoutNode.row(
            self.feedback,
            _text(
                f"{mode} · {len(CATEGORIES)} categories",
                role="caption",
                color=t.muted,
                theme=t,
            ),
            padding=Insets.symmetric(horizontal=16, vertical=6),
            min_height=30,
            background=t.surface,
            cross_align=Alignment.CENTER,
        )
        bar.paint_callback = lambda r, node: r.draw_line(
            node.bounds.x,
            node.bounds.y,
            node.bounds.right,
            node.bounds.y,
            t.outline_variant,
            stroke_width=1,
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
        content = LayoutNode.column(*panels, spacing=14, padding=Insets.all(16))
        viewport = LayoutNode.scroll(content, weight=1, scroll_axis="vertical",
            key=f"studio:{location.detail or location.page}:{location.family}:{location.number}",
            accessibility_role="region", accessibility_label=location.detail or location.page)
        sidebar = self._sidebar(location)
        wide = [sidebar, viewport]
        compact = viewport
        if inspector:
            side = LayoutNode.scroll(inspector, width=268, scroll_axis="vertical",
                                     accessibility_label="Inspector")
            wide.append(side)
            tabs = ui.SegmentedControl(("Preview", "Properties"),
                value="Properties" if self.inspecting.value else "Preview",
                on_change=lambda value: setattr(self.inspecting, "value", value == "Properties"),
                theme=self.theme).build()
            compact = LayoutNode.column(tabs, LayoutNode.scroll(inspector, scroll_axis="vertical", weight=1)
                if self.inspecting.value else viewport, weight=1)
        desktop = LayoutNode.row(*wide, weight=1, cross_align=Alignment.STRETCH)
        medium = LayoutNode.row(sidebar, compact, weight=1, cross_align=Alignment.STRETCH)
        def drawer():
            self.drawer.value = not self.drawer.value
        small_header = LayoutNode.row(self._button("Browse", drawer),
            self._button("Light" if self.theme.is_dark else "Dark",
                         lambda: self.switch_theme("light" if self.theme.is_dark else "dark")),
            self._button("Commands", self.open_spotlight), spacing=6, flex_wrap=True, wrap_spacing=4)
        small = LayoutNode.column(small_header, sidebar if self.drawer.value else compact, spacing=8)
        sidebar.weight = 0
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
