from collections.abc import Callable
from typing import Literal

from openai.types.responses import FunctionToolParam
from pydantic import BaseModel, ValidationError

Priority = Literal["low", "medium", "high"]


class Task(BaseModel):
    id: int
    title: str
    priority: Priority
    done: bool


class AddTaskArgs(BaseModel):
    title: str
    priority: Priority


class CompleteTaskArgs(BaseModel):
    task_id: int


class ListTasksArgs(BaseModel):
    only_open: bool


class TaskStore:
    def __init__(self) -> None:
        self.tasks: list[Task] = []
        self._next_id: int = 1

    def add(self, title: str, priority: Priority) -> Task:
        task = Task(id=self._next_id, title=title, priority=priority, done=False)
        self._next_id += 1
        self.tasks.append(task)
        return task

    def find(self, task_id: int) -> Task | None:
        return next((task for task in self.tasks if task.id == task_id), None)

    def list_tasks(self, only_open: bool) -> list[Task]:
        return [t for t in self.tasks if not (only_open and t.done)]


def handle_add(store: TaskStore, arguments: str) -> str:
    add_task = AddTaskArgs.model_validate_json(arguments)
    task = store.add(add_task.title, add_task.priority)
    return f"Added task {task.id}: {task.title} ({task.priority})"


def handle_complete(store: TaskStore, arguments: str) -> str:
    complete_task = CompleteTaskArgs.model_validate_json(arguments)
    task = store.find(complete_task.task_id)
    if task is None:
        return f"Error: no task with id {complete_task.task_id}"
    if not task.done:
        task.done = True
        return f"Completed task {task.id}: {task.title}"
    return f"Task {task.id} was already done"


def handle_list(store: TaskStore, arguments: str) -> str:
    list_task = ListTasksArgs.model_validate_json(arguments)
    tasks = store.list_tasks(list_task.only_open)
    if not tasks:
        return "No tasks."
    lines: list[str] = []
    for task in tasks:
        lines.append(f"{task.id}. [{' ' if not task.done else 'x'}] {task.title} ({task.priority})")
    return "\n".join(lines)


HANDLERS: dict[str, Callable[[TaskStore, str], str]] = {
    "add_task": handle_add,
    "complete_task": handle_complete,
    "list_tasks": handle_list
}


def run_tool(store: TaskStore, name: str, arguments: str) -> str:
    if name not in HANDLERS:
        return f"Error: unknown tool {name}"
    try:
        return HANDLERS[name](store, arguments)
    except ValidationError:
        return f"Error: invalid arguments for {name}"


def make_tool(name: str, description: str, args_model: type[BaseModel]) -> FunctionToolParam:
    parameters: dict[str, object] = args_model.model_json_schema()
    parameters["additionalProperties"] = False  # strict mode needs this, model_json_schema() doesn't add it
    return {
        "type": "function",
        "name": name,
        "description": description,
        "parameters": parameters,
        "strict": True,
    }


TOOLS: list[FunctionToolParam] = [
    make_tool("add_task", "Add a new task to the user's todo list.", AddTaskArgs),
    make_tool("complete_task", "Mark a task as done, by its id.", CompleteTaskArgs),
    make_tool("list_tasks", "Show the user's tasks. only_open=true hides finished tasks.", ListTasksArgs)
]


if __name__ == "__main__":
    s = TaskStore()
    calls = [
        ("list_tasks", '{"only_open": false}'),
        ("add_task", '{"title": "Buy milk", "priority": "high"}'),
        ("add_task", '{"title": "Call mom", "priority": "low"}'),
        ("complete_task", '{"task_id": 2}'),
        ("complete_task", '{"task_id": 2}'),
        ("complete_task", '{"task_id": 7}'),
        ("list_tasks", '{"only_open": false}'),
        ("list_tasks", '{"only_open": true}'),
        ("add_task", '{"title": "X", "priority": "urgent"}'),
        ("delete_task", "{}"),
    ]
    for name, arguments in calls:
        print(str(run_tool(s, name, arguments)))
    print(len(s.tasks))
    print([t["name"] for t in TOOLS])
