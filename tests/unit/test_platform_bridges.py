from components import Button
from core.accessibility import SemanticNode
from core.theme import NativeTheme, SystemThemeObserver, detect_system_dark
from integrations.accessibility_bridge import create_accessibility_bridge
from backends.sdl3_skia import resolve_renderer_backend
from layout import Rect


def test_resolve_renderer_backend_defaults_to_gpu_on_desktop(monkeypatch):
    monkeypatch.delenv("YUKTARA_UI_GPU_BACKEND", raising=False)
    assert resolve_renderer_backend(None) == "opengl"
    assert resolve_renderer_backend("auto") == "opengl"
    assert resolve_renderer_backend("cpu") == "cpu"
    assert resolve_renderer_backend("opengl", android=True) == "cpu"

    monkeypatch.setenv("YUKTARA_UI_GPU_BACKEND", "cpu")
    assert resolve_renderer_backend("auto") == "cpu"


def test_system_theme_observer_notifies_on_appearance_change(monkeypatch):
    state = [False]
    seen = []
    observer = SystemThemeObserver(detector=lambda: state[0])
    assert observer.is_dark is False
    assert observer.theme == NativeTheme.light()

    unsubscribe = observer.subscribe(seen.append)
    assert observer.poll() is False
    assert seen == []

    state[0] = True
    assert observer.poll() is True
    assert observer.is_dark is True
    assert observer.theme == NativeTheme.dark()
    assert seen == [NativeTheme.dark()]

    unsubscribe()
    state[0] = False
    assert observer.poll() is True
    assert seen == [NativeTheme.dark()]

    monkeypatch.setenv("YUKTARA_UI_SYSTEM_DARK", "true")
    assert detect_system_dark() is True


def test_widget_component_bridges_to_reactivity_component_instance():
    btn = Button("Save")
    instance = btn.as_component_instance()
    node = instance.mount()
    assert node is not None
    assert instance.mounted is True
    assert instance.build_count == 1
    instance.unmount()
    assert instance.mounted is False


def test_accessibility_bridges_map_roles_across_os_platforms():
    root = SemanticNode(
        role="group",
        label="Form",
        children=(
            SemanticNode(role="button", label="Submit", bounds=Rect(0, 0, 80, 32), actions=("activate",)),
            SemanticNode(role="textbox", label="Email", value="a@b.com"),
        ),
    )
    win = create_accessibility_bridge("win32").sync(root)
    assert win["platform"] == "windows-uia"
    assert win["children"][0]["role"] == "UIA_ButtonControlTypeId"
    assert win["children"][1]["role"] == "UIA_EditControlTypeId"

    mac = create_accessibility_bridge("darwin").sync(root)
    assert mac["platform"] == "macos-nsaccessibility"
    assert mac["children"][0]["role"] == "NSAccessibilityButtonRole"
    assert mac["children"][1]["role"] == "NSAccessibilityTextFieldRole"

    linux = create_accessibility_bridge("linux").sync(root)
    assert linux["platform"] == "linux-atspi"
    assert linux["children"][0]["role"] == "ATSPI_ROLE_PUSH_BUTTON"
    assert linux["children"][1]["role"] == "ATSPI_ROLE_TEXT"
