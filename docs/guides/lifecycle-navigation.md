# Activity, navigation, and saved state

`Activity` (also exported as `ComponentActivity`) owns a desktop window,
lifecycle registry, and activity-scoped `ViewModelStore`. `ViewModelProvider`
retains one model per type/key and clears it when its owner is destroyed.

`NavController` and `NavHost` map route names to screen builders. Each back
stack entry owns a lifecycle, model store, and `SavedStateHandle`; popping an
entry clears its models. `view_model()` resolves from the current composition
owner. `saved_state_view_model()` passes the current handle into its factory.

Saved-state handles accept serializable primitive, list, and mapping values.
`Activity.save_state()` returns an in-memory snapshot for application-managed
persistence; the framework does not write it to disk.

Runnable examples: [`counter_activity.py`](../../examples/counter_activity.py)
and [`navigation_app.py`](../../examples/navigation_app.py). This is a Python
desktop lifecycle model and does not provide Android configuration-change
behavior.
