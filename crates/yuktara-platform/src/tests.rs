use super::*;

#[test]
fn capabilities_are_explicit_and_conservative_by_default() {
    let capabilities = PlatformCapabilities::default();
    assert!(!capabilities.pointer_hover);
    assert!(!capabilities.clipboard);
    assert!(!capabilities.multiple_windows);
}

#[test]
fn web_host_can_expose_capabilities_without_changing_shared_types() {
    let kind = PlatformKind::Web;
    let capabilities = PlatformCapabilities {
        pointer_hover: true,
        hardware_keyboard: true,
        accessibility: true,
        ..PlatformCapabilities::default()
    };
    assert_eq!(kind, PlatformKind::Web);
    assert!(capabilities.pointer_hover);
}
