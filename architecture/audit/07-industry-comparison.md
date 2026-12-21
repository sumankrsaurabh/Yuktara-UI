# Industry comparison

This is an architectural comparison, not a claim of feature parity. The aim is to identify necessary contracts while preserving Yuktara's Python/native identity.

| Capability | Yuktara | Compose | Flutter | SwiftUI | React | Qt |
|---|---|---|---|---|---|---|
| Declarative authoring | Partial function/object DSL plus widgets | Strong composable model | Strong widget tree | Strong value-view model | Strong virtual tree | Retained QObject/widgets with declarative options |
| State/invalidation | State, scopes, scheduler; granularity needs work | Fine-grained snapshot/recomposition | Reactive rebuild patterns | Property-driven invalidation | Fiber scheduling/reconciliation | Signals/properties/events |
| Identity/keys | Keys and retained reconciliation | Explicit identity | Keys in lists | Identity/value semantics | Keys/reconciliation | Object identity/parent ownership |
| Layout | Broad engine; no formal measurable/placeable API | Constraint/measure/place | RenderBox constraints/size | Layout protocol | Host/layout dependent | Layout managers |
| Rendering | Skia/SDL native path | Platform renderers | Engine pipeline | Platform renderer | Host renderer | Native paint engines |
| Theme/tokens | NativeTheme plus legacy Theme and LayoutRules | Locals/custom themes | Inherited/theme patterns | Environment values | Context/design systems | Palettes/style engines |
| Accessibility | Semantic fields; native provider unverified | Mature platform bridge | Semantics bridge | Platform bridge | Host dependent | Platform APIs |
| Tooling | Docs/examples; no inspector evidenced | Preview/inspection ecosystem | DevTools | Xcode previews/instruments | DevTools | Designer/profiler |
| Testing | Unit foundation; native/golden gaps | UI/screenshot/integration | Widget/golden/integration | XCTest/UI tests | Component/browser tests | UI/integration tooling |

## Essential capabilities

1. One composition/state identity model with local invalidation.
2. Explicit measure, placement, and custom-layout contracts.
3. One theme/token provider and component recipes.
4. Deterministic event, focus, overlay, lifecycle, and thread ownership.
5. Native accessibility provider boundary, not only semantic metadata.
6. Fake backend, golden, native smoke, and performance regression tests.
7. Stable exports, diagnostics, deprecation, and extension APIs.

## Recommended capabilities

Slot-based components; lazy virtualization with stable keys; inspector/debug tree; recomposition and layout counters; structured effects; density/text scale/RTL/localization/high-contrast policies; generated API reference; executable examples.

## Advanced capabilities

GPU render-graph optimization, concurrent layout, retained paint records, advanced gesture arenas, remote inspection, and multiplatform backends are reasonable only after the essential contracts are measured and stable.

## Unnecessary complexity now

Do not begin with a compiler/plugin, custom reactive language, universal multiplatform abstraction, or massive component catalog. Those would amplify current ambiguity before ownership, layout, theme, and testing contracts are settled.

