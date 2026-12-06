use yuktara_core::{NodeId, Size};
use crate::{
    Align, compute_layout, Direction, Dimension, Justify, LayoutNode, LayoutStyle, Position,
};

fn node(id: u64, width: Dimension, height: Dimension) -> LayoutNode {
    LayoutNode::new(NodeId(id), LayoutStyle { width, height, ..LayoutStyle::default() })
}

#[test]
fn column_places_children_in_order_with_gap() {
    let mut root = node(0, Dimension::Auto, Dimension::Auto);
    root.style.align = Align::Start;
    root.style.gap = 10.0;
    root.push(node(1, Dimension::Px(40.0), Dimension::Px(20.0)));
    root.push(node(2, Dimension::Px(50.0), Dimension::Px(30.0)));

    compute_layout(&mut root, Size::new(200.0, 160.0)).unwrap();
    assert_eq!(root.children[0].bounds.origin.y, 0.0);
    assert_eq!(root.children[1].bounds.origin.y, 30.0);
    assert_eq!(root.children[1].bounds.size.height, 30.0);
}

#[test]
fn row_centers_children_on_cross_axis() {
    let mut root = node(0, Dimension::Auto, Dimension::Auto);
    root.style.direction = Direction::Row;
    root.style.align = Align::Center;
    root.push(node(1, Dimension::Px(40.0), Dimension::Px(20.0)));

    compute_layout(&mut root, Size::new(200.0, 100.0)).unwrap();
    assert_eq!(root.children[0].bounds.origin.y, 40.0);
}

#[test]
fn justify_space_between_distributes_remaining_space() {
    let mut root = node(0, Dimension::Auto, Dimension::Auto);
    root.style.justify = Justify::SpaceBetween;
    root.style.align = Align::Start;
    root.push(node(1, Dimension::Px(20.0), Dimension::Px(20.0)));
    root.push(node(2, Dimension::Px(20.0), Dimension::Px(20.0)));

    compute_layout(&mut root, Size::new(100.0, 100.0)).unwrap();
    assert_eq!(root.children[1].bounds.origin.y, 80.0);
}

#[test]
fn absolute_children_do_not_consume_flow_space() {
    let mut root = node(0, Dimension::Auto, Dimension::Auto);
    root.style.align = Align::Start;
    let mut overlay = node(2, Dimension::Px(10.0), Dimension::Px(10.0));
    overlay.style.position = Position::Absolute;
    overlay.style.offset_y = 50.0;
    root.push(node(1, Dimension::Px(20.0), Dimension::Px(20.0)));
    root.push(overlay);

    compute_layout(&mut root, Size::new(100.0, 100.0)).unwrap();
    assert_eq!(root.children[0].bounds.origin.y, 0.0);
    assert_eq!(root.children[1].bounds.origin.y, 50.0);
}

#[test]
fn padding_reduces_content_bounds() {
    let mut root = node(0, Dimension::Auto, Dimension::Auto);
    root.style.padding = yuktara_core::Insets::all(12.0);
    root.style.align = Align::Start;
    root.push(node(1, Dimension::Px(20.0), Dimension::Px(20.0)));

    compute_layout(&mut root, Size::new(100.0, 100.0)).unwrap();
    assert_eq!(root.children[0].bounds.origin.x, 12.0);
    assert_eq!(root.children[0].bounds.origin.y, 12.0);
}

#[test]
fn empty_container_is_valid() {
    let mut root = node(0, Dimension::Auto, Dimension::Auto);
    let result = compute_layout(&mut root, Size::new(0.0, 0.0)).unwrap();
    assert_eq!(result.nodes_visited, 1);
}
