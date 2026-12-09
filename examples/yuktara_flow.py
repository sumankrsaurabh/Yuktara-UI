"""Yuktara Flow: a local-first personal workspace built with Yuktara UI.

Run with ``python -m examples.yuktara_flow``. Tasks are stored locally in the user's
home directory and remain available after the application closes.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta
import json
from pathlib import Path
from uuid import uuid4

from yuktara_ui import (
    Alignment,
    Alert,
    AppBar,
    Badge,
    Button,
    Card,
    Checkbox,
    Composable,
    DataTable,
    DatePicker,
    Dropdown,
    Icon,
    LocalTheme,
    MainAxisAlignment,
    MetricCard,
    NavigationDrawer,
    NavigationItem,
    ProgressBar,
    RadioGroup,
    SearchBar,
    ScrollView,
    Switch,
    Text,
    TextArea,
    TextField,
    column,
    row,
    run_app,
)


PRIORITIES = ("Urgent", "High", "Normal", "Low")
STATUSES = ("Open", "In progress", "Done")
@dataclass(frozen=True)
class Task:
    id: str
    title: str
    project: str
    priority: str
    due: str
    status: str = "Open"
    tags: tuple[str, ...] = ()
    notes: str = ""


def _data_file() -> Path:
    return Path.home() / ".yuktara" / "deskflow.json"


def _starter_tasks() -> tuple[Task, ...]:
    today = date.today()
    return (
        Task("seed-1", "Prepare the weekly project update", "Studio refresh", "High", (today + timedelta(days=1)).isoformat(), "In progress", ("writing", "weekly"), "Summarize completed work, risks, and next steps."),
        Task("seed-2", "Review the onboarding flow", "Website launch", "Normal", (today + timedelta(days=2)).isoformat(), "Open", ("product",), "Check the first-run experience from a new user's point of view."),
        Task("seed-3", "Send the revised estimate", "Client work", "Urgent", today.isoformat(), "Open", ("client", "email"), "Confirm the revised scope and delivery dates before sending."),
        Task("seed-4", "Archive last month's notes", "Studio refresh", "Low", (today + timedelta(days=5)).isoformat(), "Done", ("admin",), ""),
    )


def _load_tasks() -> tuple[Task, ...]:
    try:
        payload = json.loads(_data_file().read_text(encoding="utf-8"))
        stored_tasks = payload.get("tasks")
        if not isinstance(stored_tasks, list):
            raise ValueError("Task data must contain a tasks list")
        tasks = []
        for item in stored_tasks:
            tasks.append(Task(
                id=str(item["id"]),
                title=str(item["title"]),
                project=str(item.get("project", "Inbox")),
                priority=item.get("priority", "Normal") if item.get("priority") in PRIORITIES else "Normal",
                due=date.fromisoformat(item["due"]).isoformat(),
                status=item.get("status", "Open") if item.get("status") in STATUSES else "Open",
                tags=tuple(str(tag) for tag in item.get("tags", ())),
                notes=str(item.get("notes", "")),
            ))
        return tuple(tasks)
    except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError):
        return _starter_tasks()


def _save_tasks(tasks: tuple[Task, ...]) -> str | None:
    path = _data_file()
    temporary = path.with_suffix(".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"version": 1, "tasks": [asdict(task) for task in tasks]}
        temporary.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        temporary.replace(path)
        return None
    except OSError as exc:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        return f"Could not save tasks: {exc}"


class YuktaraFlow(Composable):
    """A local-first personal workspace for planning tasks and projects."""

    def __init__(self) -> None:
        super().__init__(key="yuktara-flow")
        self._initial_tasks = _load_tasks()

    def render(self):
        tasks = self.state(self._initial_tasks, key="tasks")
        view = self.state("Today", key="view")
        query = self.state("", key="query")
        status_filter = self.state("All tasks", key="status-filter")
        project_filter = self.state("All projects", key="project-filter")
        show_completed = self.state(True, key="show-completed")
        selected_id = self.state(None, key="selected-task")
        title_draft = self.state("", key="title-draft")
        project_draft = self.state("Inbox", key="project-draft")
        priority_draft = self.state("Normal", key="priority-draft")
        due_draft = self.state(None, key="due-draft")
        tags_draft = self.state("", key="tags-draft")
        notes_draft = self.state("", key="notes-draft")
        notice = self.state("", key="notice")
        accent = self.state(0xFF4169E1, key="accent")
        compact = self.state(False, key="compact")
        workday_start = self.state((9, 0), key="workday-start")
        workspace_type = self.state("Personal", key="workspace-type")

        projects = tuple(sorted({task.project for task in tasks.value} | {"Inbox"}))

        def persist(next_tasks: tuple[Task, ...]) -> None:
            tasks.value = next_tasks
            failure = _save_tasks(next_tasks)
            notice.value = failure or "Changes saved on this device."

        def patch_task(task_id: str, **changes) -> None:
            persist(tuple(
                Task(**{**asdict(task), **changes}) if task.id == task_id else task
                for task in tasks.value
            ))

        def add_task(_text: str | None = None) -> None:
            title = title_draft.value.strip()
            if not title:
                notice.value = "Add a task title first."
                return
            due = due_draft.value or date.today().isoformat()
            new_task = Task(
                id=uuid4().hex,
                title=title,
                project=project_draft.value.strip() or "Inbox",
                priority=priority_draft.value,
                due=due,
                tags=tuple(tag.strip() for tag in tags_draft.value.split(",") if tag.strip()),
                notes=notes_draft.value.strip(),
            )
            persist((new_task, *tasks.value))
            selected_id.value = new_task.id
            title_draft.value = ""
            tags_draft.value = ""
            notes_draft.value = ""
            notice.value = "Task added."

        def remove_task(task_id: str) -> None:
            persist(tuple(task for task in tasks.value if task.id != task_id))
            if selected_id.value == task_id:
                selected_id.value = None

        def toggle_task(task: Task) -> None:
            next_status = "Done" if task.status != "Done" else "Open"
            patch_task(task.id, status=next_status)

        today = date.today()
        open_tasks = [task for task in tasks.value if task.status != "Done"]
        due_today = [task for task in open_tasks if task.due <= today.isoformat()]
        completed_count = sum(task.status == "Done" for task in tasks.value)
        completion = round(100 * completed_count / max(1, len(tasks.value)))
        overdue_count = sum(task.due < today.isoformat() for task in open_tasks)
        selected_task = next((task for task in tasks.value if task.id == selected_id.value), None)

        navigation = NavigationDrawer(
            (
                NavigationItem("Today", icon="house"),
                NavigationItem("Tasks", icon="check"),
                NavigationItem("Projects", icon="folder"),
                NavigationItem("Settings", icon="settings"),
            ),
            selected=view.value,
            on_select=lambda item: setattr(view, "value", item.label),
            header=column(
                Text("Yuktara Flow", role="title"),
                Text("Personal workspace", role="caption"),
                spacing=4,
            ),
            footer=column(
                Text("Saved on this device", role="caption"),
                Text("Your workspace stays private.", role="caption"),
                spacing=4,
            ),
            width=224,
        ).build()
        navigation.height = "100%"
        navigation.children[-1].weight = 1.0
        navigation.children[-1].main_align = MainAxisAlignment.END
        header = AppBar(
            title="Yuktara Flow",
            subtitle="A calmer way to move work forward",
            size="regular",
            variant="flat",
        ).build()

        if notice.value:
            feedback = Alert(
                notice.value,
                variant="danger" if notice.value.startswith("Could not") else "success",
            ).build()
        else:
            feedback = None

        if view.value == "Today":
            dashboard = self._dashboard(
                tasks.value, open_tasks, due_today, completion, overdue_count,
                accent.value, selected_id, lambda task_id: setattr(selected_id, "value", task_id),
            )
            body = column(
                Text(f"Good {self._greeting()},", role="headline"),
                Text("Here is the work that needs your attention.", role="body"),
                *([feedback] if feedback else []),
                dashboard,
                spacing=16,
                padding=20,
                width="100%",
            )
        elif view.value == "Tasks":
            body = self._tasks_page(
                tasks.value, projects, query, status_filter, project_filter,
                show_completed, selected_task, selected_id,
                title_draft, project_draft, priority_draft, due_draft,
                tags_draft, notes_draft, accent, compact,
                add_task, patch_task, remove_task, toggle_task,
                lambda message: setattr(notice, "value", message),
                feedback,
            )
        elif view.value == "Projects":
            body = self._projects_page(tasks.value, projects, accent.value, feedback)
        else:
            body = self._settings_page(
                accent, compact, workday_start, tasks.value,
                show_completed, workspace_type,
                lambda message: setattr(notice, "value", message), feedback,
            )

        viewport = ScrollView(body, height="100%").build()
        viewport.height = None
        viewport.weight = 1.0
        viewport.flex_basis = 0
        content = column(header, viewport, width="100%", height="100%", spacing=0)
        content.weight = 1.0
        content.flex_basis = 0
        return row(
            navigation,
            content,
            width="100%",
            height="100%",
            padding=16,
            spacing=16,
            background=LocalTheme.current.background,
        )

    @staticmethod
    def _greeting() -> str:
        hour = datetime.now().hour
        return "morning" if hour < 12 else "afternoon" if hour < 18 else "evening"

    def _dashboard(self, tasks, open_tasks, due_today, completion, overdue_count,
                   accent, selected_id, select_task):
        by_priority = [
            (priority, sum(t.priority == priority and t.status != "Done" for t in tasks))
            for priority in PRIORITIES
        ]
        by_project = [
            (project, sum(t.project == project and t.status != "Done" for t in tasks))
            for project in sorted({t.project for t in tasks})
        ]
        table_rows = tuple(
            (task.title, task.project, task.priority, task.due, task.status)
            for task in sorted(open_tasks, key=lambda item: item.due)[:8]
        )
        table = DataTable(
            ("Task", "Project", "Priority", "Due", "Status"),
            table_rows or (("Nothing due. Add a task to get started.", "", "", "", ""),),
            on_row_select=lambda index: select_task(
                sorted(open_tasks, key=lambda item: item.due)[index].id
            ) if index < len(open_tasks) else None,
        ).build()
        metric_cards = [
            Card((MetricCard("Open tasks", len(open_tasks), "Across all projects", "check").build(),), variant="filled").build(),
            Card((MetricCard("Due today", len(due_today), "Including overdue items", "calendar-days").build(),), variant="filled").build(),
            Card((MetricCard("Overdue", overdue_count, "Needs a date update", "activity").build(),), variant="filled").build(),
            Card((MetricCard("Completed", f"{completion}%", f"{sum(t.status == 'Done' for t in tasks)} tasks finished", "circle-check").build(),), variant="filled").build(),
        ]
        for card in metric_cards:
            card.weight = 1.0
            card.flex_basis = 0
        metrics = row(*metric_cards, spacing=12, wrap=True)
        max_open = max(1, len(open_tasks))
        priority_summary = Card(
            (
                Text("Open work by priority", role="title"),
                *(
                    column(
                        row(Text(priority, role="body"), Badge(str(count), variant="neutral").build(), spacing=8),
                        ProgressBar(count, maximum=max_open, label=f"{priority} priority tasks").build(),
                        spacing=4,
                    )
                    for priority, count in by_priority
                ),
            ),
            variant="outlined",
            padding=16,
            spacing=10,
        ).build()
        project_summary = Card(
            (
                Text("Workload by project", role="title"),
                *(
                    column(
                        row(Text(project, role="body"), Badge(str(count), variant="neutral").build(), spacing=8),
                        ProgressBar(count, maximum=max_open, label=f"{project} open tasks").build(),
                        spacing=4,
                    )
                    for project, count in by_project
                ),
            ),
            variant="outlined",
            padding=16,
            spacing=10,
        ).build()
        chart_cards = [priority_summary, project_summary]
        for card in chart_cards:
            card.weight = 1.0
            card.flex_basis = 0
        charts = row(*chart_cards, spacing=12, wrap=True)
        upcoming = Card(
            (Text("Next up", role="title"), table),
            variant="outlined",
            padding=16,
        )
        return column(metrics, charts, upcoming, spacing=14, width="100%")

    def _tasks_page(
        self, tasks, projects, query, status_filter, project_filter, show_completed,
        selected_task, selected_id, title_draft, project_draft, priority_draft,
        due_draft, tags_draft, notes_draft, accent, compact, add_task, patch_task,
        remove_task, toggle_task, set_notice, feedback,
    ):
        filtered = [task for task in tasks
                    if (show_completed.value or task.status != "Done")
                    and (status_filter.value == "All tasks" or task.status == status_filter.value)
                    and (project_filter.value == "All projects" or task.project == project_filter.value)
                    and query.value.casefold() in " ".join((task.title, task.project, *task.tags)).casefold()]

        task_cards = []
        for task in sorted(filtered, key=lambda item: (item.status == "Done", item.due)):
            priority_variant = {"Urgent": "danger", "High": "warning", "Normal": "primary", "Low": "neutral"}[task.priority]
            task_cards.append(Card((
                row(
                    Checkbox("Complete task", checked=task.status == "Done", on_change=lambda checked, item=task: toggle_task(item)).build(),
                    column(
                        Text(task.title, role="title"),
                        Text(f"{task.project}  ·  Due {task.due}", role="caption"),
                        row(*(Badge(tag, variant="neutral").build() for tag in task.tags[:4]), spacing=4, wrap=True),
                        spacing=5,
                    ),
                    Badge(task.priority, variant=priority_variant).build(),
                    Button("Open", variant="outline", size="small", icon="file-text", on_click=lambda _e=None, ident=task.id: setattr(selected_id, "value", ident)).build(),
                    Button("Delete", variant="text", size="small", on_click=lambda _e=None, ident=task.id: remove_task(ident)).build(),
                    spacing=12,
                    cross_align=Alignment.CENTER,
                ),
            ), variant="filled" if selected_task and task.id == selected_task.id else "outlined", padding=12 if compact.value else 16, spacing=8))

        list_panel = column(
            row(
                SearchBar(query.value, placeholder="Search tasks or tags", width=350, on_change=lambda value: setattr(query, "value", value)).build(),
                Dropdown(("All tasks", *STATUSES), value=status_filter.value, width=170, on_change=lambda value: setattr(status_filter, "value", value)).build(),
                Dropdown(("All projects", *projects), value=project_filter.value, width=190, on_change=lambda value: setattr(project_filter, "value", value)).build(),
                Checkbox("Show completed", checked=show_completed.value, on_change=lambda value: setattr(show_completed, "value", value)).build(),
                spacing=8,
                wrap=True,
            ),
            ScrollView(
                column(*(task_cards or [Alert("No tasks match these filters. Add a task or clear a filter.").build()]), spacing=8),
                height=400,
            ).build(),
            spacing=12,
            width="100%",
        )

        detail = self._task_detail(selected_task, patch_task, set_notice)
        task_workspace = column(list_panel, detail, spacing=12)

        form = Card((
            Text("Add a task", role="title"),
            row(
                TextField(title_draft.value, placeholder="What needs to get done?", width=300, on_change=lambda value: setattr(title_draft, "value", value), on_submit=add_task).build(),
                TextField(project_draft.value, placeholder="Project", width=200, on_change=lambda value: setattr(project_draft, "value", value)).build(),
                Dropdown(PRIORITIES, value=priority_draft.value, width=150, on_change=lambda value: setattr(priority_draft, "value", value)).build(),
                DatePicker(value=due_draft.value, placeholder="Due date", on_change=lambda value: setattr(due_draft, "value", value.isoformat()), width=220).build(),
                Button("Add task", variant="primary", icon="plus", on_click=add_task).build(),
                spacing=8,
                wrap=True,
            ),
            TextField(tags_draft.value, placeholder="Tags (comma-separated)", width=300, on_change=lambda value: setattr(tags_draft, "value", value)).build(),
            TextArea(notes_draft.value, placeholder="Optional notes", width=600, height=80, on_change=lambda value: setattr(notes_draft, "value", value)).build(),
        ), variant="outlined", padding=16)
        return column(
            Text("Tasks", role="headline"),
            Text("Search, filter, edit, and complete your work. Changes save automatically.", role="body"),
            *([feedback] if feedback else []),
            task_workspace,
            form,
            width="100%",
            padding=20,
            spacing=12,
        )

    def _task_detail(self, task, patch_task, set_notice):
        if task is None:
            return Card((
                Text("Task details", role="title"),
                Text("Choose a task to review its notes and update its status.", role="body"),
                Text("Use the search field to find work by title, project, or tag.", role="body"),
            ), variant="filled", padding=18)
        return Card((
            Text("Task details", role="title"),
            Text(task.title, role="headline"),
            row(Badge(task.status, variant="success" if task.status == "Done" else "primary").build(), Badge(task.priority, variant="warning" if task.priority == "High" else "neutral").build(), spacing=8),
            Text(f"Project: {task.project}   ·   Due: {task.due}", role="body"),
            Text("Notes", role="label"),
            TextArea(task.notes, placeholder="Add task notes", width=340, height=180, on_change=lambda value: patch_task(task.id, notes=value)).build(),
            Button("Mark complete" if task.status != "Done" else "Reopen task", variant="primary", on_click=lambda _e=None: patch_task(task.id, status="Done" if task.status != "Done" else "Open")).build(),
        ), variant="outlined", padding=18)

    def _projects_page(self, tasks, projects, accent, feedback):
        project_nodes = []
        for project in projects:
            members = [task for task in tasks if task.project == project]
            done = sum(task.status == "Done" for task in members)
            progress = round(100 * done / max(1, len(members)))
            project_nodes.append(Card((
                row(Icon("folder", label=f"{project} project").build(), Text(project, role="title"), Badge(f"{len(members)} tasks", variant="primary").build(), spacing=8),
                Text(f"{done} complete  ·  {len(members) - done} remaining", role="caption"),
                ProgressBar(progress, label=f"{project} completion").build(),
            ), variant="outlined", padding=18, spacing=8))
        table = DataTable(
            ("Project", "Tasks", "Complete", "Open"),
            tuple((project,
                   sum(task.project == project for task in tasks),
                   sum(task.project == project and task.status == "Done" for task in tasks),
                   sum(task.project == project and task.status != "Done" for task in tasks))
                  for project in projects),
        ).build()
        project_summary = column(
            *project_nodes,
            Card((Text("Project summary", role="title"), table), variant="filled", padding=16),
            spacing=12,
        )
        return column(
            Text("Projects", role="headline"),
            Text("Progress is calculated from the tasks assigned to each project.", role="body"),
            *([feedback] if feedback else []),
            row(*(MetricCard("Projects", len(projects), "Including Inbox", "folder").build(),
                  MetricCard("Tasks", len(tasks), "All statuses", "check").build()), spacing=12),
            project_summary,
            width="100%",
            padding=20,
            spacing=12,
        )

    def _settings_page(self, accent, compact, workday_start, tasks, show_completed,
                       workspace_type, set_notice, feedback):
        return column(
            Text("Preferences", role="headline"),
            Text("Tune the planner's accent, task density, and your usual start time.", role="body"),
            *([feedback] if feedback else []),
            Card((
                Text("Accent color", role="label"),
                row(
                    Button("Blue", variant="primary", on_click=lambda _e=None: setattr(accent, "value", 0xFF4169E1)).build(),
                    Button("Green", variant="outline", on_click=lambda _e=None: setattr(accent, "value", 0xFF19A974)).build(),
                    Button("Amber", variant="outline", on_click=lambda _e=None: setattr(accent, "value", 0xFFE08A22)).build(),
                    spacing=8,
                    wrap=True,
                ),
                Switch("Compact task cards", checked=compact.value, on_change=lambda value: setattr(compact, "value", value)).build(),
                Text("Usual workday start", role="label"),
                Dropdown(
                    ("08:00", "09:00", "10:00", "11:00"),
                    value=f"{workday_start.value[0]:02d}:{workday_start.value[1]:02d}",
                    on_change=lambda value: setattr(
                        workday_start, "value", tuple(map(int, value.split(":")))
                    ),
                ).build(),
                Text("Workspace type", role="label"),
                RadioGroup(("Personal", "Studio", "Team"), value=workspace_type.value,
                           on_change=lambda value: setattr(workspace_type, "value", value)).build(),
                Checkbox("Show completed tasks by default", checked=show_completed.value, on_change=lambda value: setattr(show_completed, "value", value)).build(),
                Text("Local data", role="title"),
                Text(f"{len(tasks)} tasks are stored in {_data_file()}", role="caption"),
                Button("Save preferences", variant="primary", on_click=lambda _e=None: set_notice("Preferences are saved for this session.")).build(),
            ), variant="outlined", padding=20, spacing=14),
            width="100%",
            padding=20,
            spacing=12,
        )


def main() -> None:
    run_app(YuktaraFlow().build, title="Yuktara Flow", theme_mode="system")


if __name__ == "__main__":
    main()
