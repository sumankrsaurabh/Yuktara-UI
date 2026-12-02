"""A small interactive task planner built with Yuktara UI's native runtime."""
from __future__ import annotations

from yuktara_ui import (
    Alignment,
    Card,
    Composable,
    ProgressBar,
    ScrollView,
    UI,
    run_app,
)


class FocusBoard(Composable):
    """Track a short daily task list and browse project summaries."""

    def render(self):
        tasks = self.state(
            ("Review the project brief", "Prototype the glass surface", "Write release notes"),
            key="tasks",
        )
        completed = self.state(frozenset(), key="completed")
        selected_page = self.state("Today", key="selected-page")

        done_count = len(completed.value)
        total_count = len(tasks.value)

        def add_task(_event=None):
            next_task = f"New focus task {len(tasks.value) + 1}"
            tasks.value = (*tasks.value, next_task)

        def toggle_task(task):
            if task in completed.value:
                completed.value = completed.value - {task}
            else:
                completed.value = completed.value | {task}

        navigation = UI.Row(
            UI.Button(
                "Today",
                variant="primary" if selected_page.value == "Today" else "outline",
                on_click=lambda _event: setattr(selected_page, "value", "Today"),
            ),
            UI.Button(
                "Projects",
                variant="primary" if selected_page.value == "Projects" else "outline",
                on_click=lambda _event: setattr(selected_page, "value", "Projects"),
            ),
            spacing=12,
        )

        if selected_page.value == "Today":
            page_content = [
                Card(
                    (
                        UI.Text("A little progress adds up.", role="title"),
                        UI.Text(
                            f"{done_count} of {total_count} tasks complete",
                            role="body",
                            color=0xFF526174,
                        ),
                        ProgressBar(
                            value=done_count,
                            maximum=max(total_count, 1),
                            label="Daily task progress",
                        ).build(),
                    ),
                    variant="glass",
                    spacing=16,
                ).build(),
                UI.Row(
                    UI.Text("Your focus list", role="h3"),
                    UI.Button("Add task", on_click=add_task, size="small"),
                    spacing=16,
                    cross_align=Alignment.CENTER,
                ),
            ]
            for task in tasks.value:
                is_done = task in completed.value
                page_content.append(
                    Card(
                        (
                            UI.Row(
                                UI.Column(
                                    UI.Text(
                                        task,
                                        role="title",
                                        color=0xFF526174 if is_done else None,
                                    ),
                                    UI.Text(
                                        "Completed" if is_done else "Ready when you are",
                                        role="caption",
                                    ),
                                    spacing=4,
                                ),
                                UI.Button(
                                    "Undo" if is_done else "Done",
                                    variant="secondary" if is_done else "outline",
                                    size="small",
                                    on_click=lambda _event, item=task: toggle_task(item),
                                ),
                                spacing=16,
                                cross_align=Alignment.CENTER,
                            ),
                        ),
                        variant="filled",
                        padding=16,
                    ).build()
                )
        else:
            page_content = [
                UI.Text("Projects", role="h3"),
                Card(
                    (
                        UI.Text("Yuktara UI", role="title"),
                        UI.Text(
                            "Native components, thoughtful motion, and a polished glass surface.",
                            role="body",
                        ),
                        UI.Text(f"{done_count} focus tasks completed", role="caption"),
                    ),
                    variant="glass",
                ).build(),
                Card(
                    (
                        UI.Text("Next up", role="title"),
                        UI.Text(
                            "Keep the task list small, finish one thing, then add another.",
                            role="body",
                        ),
                    ),
                    variant="filled",
                ).build(),
            ]

        content = UI.Column(*page_content, spacing=16, padding=4)
        return UI.Column(
            UI.Row(
                UI.Column(
                    UI.Text("Focus Board", role="headline"),
                    UI.Text("A calm place to make progress.", role="body"),
                    spacing=4,
                ),
                UI.Text("YUKTARA", role="label"),
                spacing=20,
                cross_align=Alignment.CENTER,
            ),
            navigation,
            ScrollView(content, height=520).build(),
            width="100%",
            height="100%",
            padding=28,
            spacing=20,
        )


def main() -> None:
    run_app(FocusBoard().build, title="Yuktara Focus Board", width=1040, height=760)


if __name__ == "__main__":
    main()
