"""Numbered executable entry point for the complete Yuktara-UI showcase."""

from showcase import DEFAULT_CLOCK, build_showcase_app, flush_recompositions


if __name__ == "__main__":
    root = build_showcase_app()

    # Step one animation & recomposition frame tick
    DEFAULT_CLOCK.tick(0.016)
    recomposed = flush_recompositions()

    print(f"Built root LayoutNode: kind={root.kind!r}, role={root.accessibility_role!r}")
    print(f"Top-level children: {len(root.children)}, recomposed scopes: {recomposed}")