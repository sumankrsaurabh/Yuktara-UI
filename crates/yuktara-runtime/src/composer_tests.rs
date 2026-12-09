use crate::Composer;

#[test]
fn remember_preserves_value_between_compositions() {
    let mut composer = Composer::new();
    let first = composer.compose(|scope| {
        let value = scope.remember(|| 40_u32);
        *value += 1;
        *value
    });
    let second = composer.compose(|scope| {
        let value = scope.remember(|| 0_u32);
        *value += 1;
        *value
    });
    assert_eq!(first, 41);
    assert_eq!(second, 42);
    assert_eq!(composer.slot_count(), 1);
}

#[test]
fn remember_reinitializes_when_slot_type_changes() {
    let mut composer = Composer::new();
    composer.compose(|scope| { *scope.remember(|| 12_u32) });
    let text = composer.compose(|scope| scope.remember(|| String::from("fresh")).clone());
    assert_eq!(text, "fresh");
}

#[test]
fn clear_releases_all_slots() {
    let mut composer = Composer::new();
    composer.compose(|scope| { scope.remember(|| vec![1, 2, 3]).len() });
    assert_eq!(composer.slot_count(), 1);
    composer.clear();
    assert_eq!(composer.slot_count(), 0);
}
