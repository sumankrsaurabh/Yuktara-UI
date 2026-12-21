"""Application-owned custom layout using only the public layout API."""
from layout import Constraints, CustomLayout, Insets, LayoutEngine, LayoutNode, Rect, Size


def measure_row(children, constraints, measure_child):
    sizes = [measure_child(child, constraints.loosen()) for child in children]
    gap = 12.0
    return Size(
        sum(size.width for size in sizes) + gap * max(0, len(sizes) - 1),
        max((size.height for size in sizes), default=0.0),
    )


def place_row(children, content_bounds):
    x = content_bounds.x
    placements = []
    for child in children:
        size = child.measured_size
        placements.append(Rect(x, content_bounds.y, size.width, size.height))
        x += size.width + 12.0
    return placements


policy = CustomLayout(measure=measure_row, place=place_row)
root = LayoutNode(
    "custom",
    [LayoutNode.box(width=96, height=44), LayoutNode.box(width=128, height=44)],
    padding=Insets.all(8),
    custom_layout=policy,
)

engine = LayoutEngine()
engine.measure(root, Constraints())
engine.arrange(root, Rect(0, 0, root.measured_size.width, root.measured_size.height))
print([child.bounds for child in root.children])
