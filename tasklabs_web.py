#!/usr/bin/env python3
"""
TaskLabs Web - Simple persistent task manager with built-in web UI.
"""

import json
from datetime import datetime
from html import escape
from pathlib import Path
from typing import List, Dict, Optional
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server

DATA_FILE = Path(__file__).parent / "tasks.json"


class Task:
    def __init__(self, task_id: int, title: str, priority: int = 2,
                 completed: bool = False, created_at: str = None):
        self.id = task_id
        self.title = title
        self.priority = priority
        self.completed = completed
        self.created_at = created_at or datetime.now().isoformat()

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "title": self.title,
            "priority": self.priority,
            "completed": self.completed,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'Task':
        return cls(
            data["id"],
            data["title"],
            data.get("priority", 2),
            data.get("completed", False),
            data.get("created_at"),
        )

    def urgency_score(self) -> int:
        priority_weight = {1: 100, 2: 50, 3: 0}
        base_score = priority_weight.get(self.priority, 50)

        try:
            created = datetime.fromisoformat(self.created_at)
            age_days = (datetime.now() - created).days
        except Exception:
            age_days = 0

        return base_score + min(max(age_days, 0), 30)


class TaskManager:
    def __init__(self):
        self.tasks: List[Task] = []
        self.next_id = 1
        self.load_tasks()

    def load_tasks(self):
        if not DATA_FILE.exists():
            return

        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if not content:
                    return
                data = json.loads(content)
                if isinstance(data, list):
                    for task_dict in data:
                        task = Task.from_dict(task_dict)
                        self.tasks.append(task)
                        if task.id >= self.next_id:
                            self.next_id = task.id + 1
        except json.JSONDecodeError:
            backup_name = f"tasks.json.corrupted_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            Path(DATA_FILE).rename(backup_name)
            self.tasks = []
        except Exception:
            self.tasks = []

    def save_tasks(self):
        temp_file = DATA_FILE.with_suffix('.tmp')
        with open(temp_file, 'w', encoding='utf-8') as f:
            json.dump([t.to_dict() for t in self.tasks], f, indent=2)
        temp_file.replace(DATA_FILE)

    def create_task(self, title: str, priority: int = 2) -> Task:
        title = title.strip()
        if not title:
            raise ValueError("Task title cannot be empty")
        if priority not in [1, 2, 3]:
            raise ValueError("Priority must be 1, 2, or 3")

        task = Task(self.next_id, title, priority)
        self.tasks.append(task)
        self.next_id += 1
        self.save_tasks()
        return task

    def get_all_tasks(self, include_completed: bool = True) -> List[Task]:
        tasks = self.tasks if include_completed else [t for t in self.tasks if not t.completed]
        return sorted(tasks, key=lambda t: (-t.urgency_score(), t.id))

    def get_task(self, task_id: int) -> Optional[Task]:
        for task in self.tasks:
            if task.id == task_id:
                return task
        return None

    def update_task(self, task_id: int, title: Optional[str] = None,
                    priority: Optional[int] = None, completed: Optional[bool] = None) -> bool:
        task = self.get_task(task_id)
        if not task:
            return False
        if title is not None:
            title = title.strip()
            if not title:
                raise ValueError("Task title cannot be empty")
            task.title = title
        if priority is not None:
            if priority not in [1, 2, 3]:
                raise ValueError("Priority must be 1, 2, or 3")
            task.priority = priority
        if completed is not None:
            task.completed = completed
        self.save_tasks()
        return True

    def delete_task(self, task_id: int) -> bool:
        task = self.get_task(task_id)
        if not task:
            return False
        self.tasks.remove(task)
        self.save_tasks()
        return True


def render_page(tasks: List[Task], message: str = "") -> bytes:
    rows = []
    priority_names = {1: "High", 2: "Medium", 3: "Low"}
    for task in tasks:
        checked = "checked" if task.completed else ""
        rows.append(f"""
            <tr>
                <td>{task.id}</td>
                <td>{'✅' if task.completed else '⬜'}</td>
                <td>{priority_names.get(task.priority, 'Medium')}</td>
                <td>{escape(task.title)}</td>
                <td>{task.urgency_score()}</td>
                <td>
                    <form method="post" action="/update" class="inline-form">
                        <input type="hidden" name="id" value="{task.id}">
                        <input type="text" name="title" value="{escape(task.title)}" required>
                        <select name="priority">
                            <option value="1"{' selected' if task.priority == 1 else ''}>High</option>
                            <option value="2"{' selected' if task.priority == 2 else ''}>Medium</option>
                            <option value="3"{' selected' if task.priority == 3 else ''}>Low</option>
                        </select>
                        <label><input type="checkbox" name="completed" {checked}> Done</label>
                        <button type="submit">Save</button>
                    </form>
                    <form method="post" action="/delete" class="inline-form">
                        <input type="hidden" name="id" value="{task.id}">
                        <button type="submit" class="delete-btn">Delete</button>
                    </form>
                </td>
            </tr>
        """)

    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>TaskLabs Web</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 2rem; background: #f7f9fc; color: #111; }}
            h1 {{ margin-bottom: 0.2rem; }}
            .message {{ margin: 1rem 0; color: #2a7f62; }}
            table {{ width: 100%; border-collapse: collapse; margin-top: 1rem; }}
            th, td {{ border: 1px solid #ccc; padding: 0.6rem; text-align: left; }}
            th {{ background: #e3e8ef; }}
            .inline-form {{ display: flex; flex-wrap: wrap; gap: 0.4rem; align-items: center; }}
            .inline-form input[type=text] {{ width: 14rem; }}
            .delete-btn {{ background: #c0392b; color: white; border: none; padding: 0.4rem 0.7rem; }}
            .submit-btn {{ background: #2980b9; color: white; border: none; padding: 0.5rem 0.8rem; }}
        </style>
    </head>
    <body>
        <h1>TaskLabs Web</h1>
        <p>Create, update, and delete tasks from your browser. Tasks persist in <code>tasks.json</code>.</p>
        {f'<div class="message">{escape(message)}</div>' if message else ''}
        <form method="post" action="/add">
            <input type="text" name="title" placeholder="New task title" required>
            <select name="priority">
                <option value="1">High</option>
                <option value="2" selected>Medium</option>
                <option value="3">Low</option>
            </select>
            <button type="submit" class="submit-btn">Add Task</button>
        </form>
        <table>
            <thead>
                <tr>
                    <th>ID</th>
                    <th>Status</th>
                    <th>Priority</th>
                    <th>Title</th>
                    <th>Urgency</th>
                    <th>Actions</th>
                </tr>
            </thead>
            <tbody>
                {''.join(rows)}
            </tbody>
        </table>
    </body>
    </html>
    """
    return html.encode('utf-8')


def parse_post_data(environ):
    try:
        size = int(environ.get('CONTENT_LENGTH', '0') or '0')
    except ValueError:
        size = 0
    body = environ['wsgi.input'].read(size).decode('utf-8')
    return {k: v[0] for k, v in parse_qs(body).items()}


def app(environ, start_response):
    manager = app.manager
    path = environ.get('PATH_INFO', '/')
    method = environ.get('REQUEST_METHOD', 'GET')
    message = ''

    if path == '/':
        start_response('200 OK', [('Content-Type', 'text/html; charset=utf-8')])
        return [render_page(manager.get_all_tasks(), message)]

    if method != 'POST':
        start_response('303 See Other', [('Location', '/')])
        return [b'']

    data = parse_post_data(environ)
    if path == '/add':
        try:
            title = data.get('title', '')
            priority = int(data.get('priority', '2'))
            manager.create_task(title, priority)
            message = 'Task added successfully.'
        except Exception as exc:
            message = str(exc)
    elif path == '/update':
        try:
            task_id = int(data.get('id', '0'))
            title = data.get('title', '')
            priority = int(data.get('priority', '2'))
            completed = data.get('completed') == 'on'
            manager.update_task(task_id, title=title, priority=priority, completed=completed)
            message = 'Task updated successfully.'
        except Exception as exc:
            message = str(exc)
    elif path == '/delete':
        try:
            task_id = int(data.get('id', '0'))
            if manager.delete_task(task_id):
                message = 'Task deleted successfully.'
            else:
                message = 'Task not found.'
        except Exception:
            message = 'Invalid task ID.'
    else:
        start_response('404 Not Found', [('Content-Type', 'text/plain; charset=utf-8')])
        return [b'Not Found']

    start_response('303 See Other', [('Location', '/')])
    return [b'']


def main():
    manager = TaskManager()
    app.manager = manager
    host = '127.0.0.1'
    port = 8000
    print(f'Running TaskLabs Web at http://{host}:{port}')
    with make_server(host, port, app) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print('\nShutting down server.')


if __name__ == '__main__':
    main()
