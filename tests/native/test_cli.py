from __future__ import annotations

from yuktara_ui import cli


def test_doctor_reports_cpu_renderer_and_gpu_boundary(monkeypatch, capsys) -> None:
    from yuktara_ui.native import dependencies

    monkeypatch.setattr(cli, "_package_version", lambda: "test")
    monkeypatch.setattr(
        "importlib.util.find_spec",
        lambda _module_name: None,
    )
    monkeypatch.setattr(dependencies, "available_sdl3_runtime", lambda: None)

    assert cli._cmd_doctor() == 0

    output = capsys.readouterr().out
    assert "Default renderer: Skia CPU raster" in output
    assert "OpenGL + Skia GPU renderer: experimental backend implemented" in output
    assert "SDL3 C runtime: not found" in output
