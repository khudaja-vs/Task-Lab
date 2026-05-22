#!/usr/bin/env python3
"""
TaskLabs - Persistent Task Manager with Smart Priorities
CRUD + Auto-sorting by urgency score
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional

DATA_FILE = Path(__file__).parent / "tasks.json"


class Task:
    def __init__(self, task_id: int, title: str, priority: int = 2, 
                 completed: bool = False, created_at: str = None):
        self.id = task_id
        self.title = title
        self.priority = priority  # 1=High, 2=Medium, 3=Low
        self.completed = completed
        self.created_at = created_at or datetime.now().isoformat()
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "title": self.title,
            "priority": self.priority,
            "completed": self.completed,
            "created_at": self.created_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Task':
        return cls(
            data["id"],
            data["title"],
            data.get("priority", 2),
            data.get("completed", False),
            data.get("created_at")
        )
    
    def urgency_score(self) -> int:
        """Higher score = more urgent. Priority matters most, then oldest first."""
        priority_weight = {1: 100, 2: 50, 3: 0}
        base_score = priority_weight[self.priority]
        
        # Age in days (older = slightly higher urgency among same priority)
        try:
            created = datetime.fromisoformat(self.created_at)
            age_days = (datetime.now() - created).days
        except:
            age_days = 0
        
        return base_score + min(age_days, 30)  # Cap age influence at 30 days


class TaskManager:
    def __init__(self):
        self.tasks: List[Task] = []
        self.next_id = 1
        self.load_tasks()
    
    def load_tasks(self):
        """Load tasks from JSON file with edge case handling"""
        # Edge case 1: Handle corrupted/malformed JSON gracefully
        if not DATA_FILE.exists():
            return
        
        try:
            with open(DATA_FILE, 'r') as f:
                # Edge case 2: Handle empty file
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
            print("⚠️  Warning: tasks.json was corrupted. Starting fresh.")
            # Backup corrupted file
            backup_name = f"tasks.json.corrupted_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            Path(DATA_FILE).rename(backup_name)
            print(f"   Corrupted file backed up as {backup_name}")
        except Exception as e:
            print(f"⚠️  Unexpected error loading tasks: {e}")
    
    def save_tasks(self):
        """Save tasks to JSON file"""
        try:
            # Atomic write: write to temp file then rename
            temp_file = DATA_FILE.with_suffix('.tmp')
            with open(temp_file, 'w') as f:
                json.dump([t.to_dict() for t in self.tasks], f, indent=2)
            temp_file.replace(DATA_FILE)
        except Exception as e:
            print(f"❌ Failed to save tasks: {e}")
    
    def create_task(self, title: str, priority: int = 2) -> Task:
        """Create a new task"""
        if not title or not title.strip():
            raise ValueError("Task title cannot be empty")  # Edge case 3
        
        task = Task(self.next_id, title.strip(), priority)
        self.tasks.append(task)
        self.next_id += 1
        self.save_tasks()
        return task
    
    def get_all_tasks(self, include_completed: bool = True) -> List[Task]:
        """Get tasks sorted by urgency score (most urgent first)"""
        tasks = self.tasks if include_completed else [t for t in self.tasks if not t.completed]
        # Sort by urgency score descending, then by ID for consistency
        return sorted(tasks, key=lambda t: (-t.urgency_score(), t.id))
    
    def update_task(self, task_id: int, title: str = None, priority: int = None, 
                    completed: bool = None) -> bool:
        """Update an existing task"""
        task = self.get_task(task_id)
        if not task:
            return False
        
        if title is not None:
            if not title.strip():
                raise ValueError("Task title cannot be empty")
            task.title = title.strip()
        if priority is not None:
            if priority not in [1, 2, 3]:
                raise ValueError("Priority must be 1 (High), 2 (Medium), or 3 (Low)")
            task.priority = priority
        if completed is not None:
            task.completed = completed
        
        self.save_tasks()
        return True
    
    def delete_task(self, task_id: int) -> bool:
        """Delete a task"""
        task = self.get_task(task_id)
        if task:
            self.tasks.remove(task)
            self.save_tasks()
            return True
        return False
    
    def get_task(self, task_id: int) -> Optional[Task]:
        """Find task by ID"""
        for task in self.tasks:
            if task.id == task_id:
                return task
        return None


def print_header():
    """Print app header"""
    print("\n" + "=" * 60)
    print("  📋 TASKLABS - Smart Task Manager with Urgency Scoring")
    print("=" * 60)


def print_tasks(tasks: List[Task], show_completed: bool = True):
    """Display tasks in a formatted table"""
    if not tasks:
        print("  ✨ No tasks yet! Create one with 'add'")
        return
    
    # Filter if needed
    if not show_completed:
        tasks = [t for t in tasks if not t.completed]
    
    if not tasks:
        print("  🎉 All tasks completed! Great job!")
        return
    
    # Priority icons
    priority_icons = {1: "🔴 HIGH", 2: "🟡 MED", 3: "🟢 LOW"}
    
    print("\n  ID | Status | Priority | Task")
    print("  " + "-" * 55)
    
    for task in tasks:
        status = "✅" if task.completed else "⬜"
        priority_text = priority_icons[task.priority]
        # Truncate long titles
        title_display = task.title[:45] + "..." if len(task.title) > 48 else task.title
        print(f"  {task.id:3} | {status} | {priority_text:8} | {title_display}")
    
    # Show urgency explanation
    urgent_count = sum(1 for t in tasks if not t.completed and t.priority == 1)
    if urgent_count > 0:
        print(f"\n  ⚡ {urgent_count} high-priority task(s) need attention!")
    
    print()


def print_help():
    """Display available commands"""
    print("\n  📖 COMMANDS:")
    print("    add <title> [p=1|2|3]  - Add new task (p=priority: 1=High,2=Medium,3=Low)")
    print("    list [all|active]       - Show tasks (default: all, active hides completed)")
    print("    done <id>               - Mark task as completed")
    print("    undo <id>               - Mark task as not completed")
    print("    update <id> <title>     - Update task title")
    print("    priority <id> <1|2|3>   - Change task priority")
    print("    delete <id>             - Permanently delete task")
    print("    search <text>           - Search tasks by title")
    print("    stats                   - Show task statistics")
    print("    help                    - Show this help")
    print("    quit/exit               - Save and exit")
    print()


def print_stats(manager: TaskManager):
    """Display statistics about tasks"""
    tasks = manager.get_all_tasks()
    total = len(tasks)
    completed = sum(1 for t in tasks if t.completed)
    active = total - completed
    
    # Priority breakdown
    high = sum(1 for t in tasks if not t.completed and t.priority == 1)
    medium = sum(1 for t in tasks if not t.completed and t.priority == 2)
    low = sum(1 for t in tasks if not t.completed and t.priority == 3)
    
    print("\n  📊 STATISTICS:")
    print(f"    Total tasks:  {total}")
    print(f"    ✅ Completed: {completed}")
    print(f"    ⬜ Active:    {active}")
    print(f"\n    Active by priority:")
    print(f"      🔴 High:   {high}")
    print(f"      🟡 Medium: {medium}")
    print(f"      🟢 Low:    {low}")
    
    # Efficiency tip
    if high > 0:
        print(f"\n  💡 Tip: Focus on your {high} high-priority task(s) first!")


def search_tasks(manager: TaskManager, query: str):
    """Search tasks by title"""
    if not query:
        print("  ❌ Please provide search text")
        return
    
    results = [t for t in manager.get_all_tasks() if query.lower() in t.title.lower()]
    
    if results:
        print(f"\n  🔍 Found {len(results)} task(s) matching '{query}':")
        print_tasks(results, show_completed=True)
    else:
        print(f"  ❌ No tasks found matching '{query}'")


def main():
    """Main CLI loop"""
    manager = TaskManager()
    
    print_header()
    print("  Type 'help' for commands\n")
    
    # Show existing tasks
    tasks = manager.get_all_tasks()
    if tasks:
        print("  📌 Your current tasks (sorted by urgency):")
        print_tasks(tasks)
    else:
        print("  📌 No tasks yet. Try: add Buy groceries p=2\n")
    
    while True:
        try:
            user_input = input("tasklabs> ").strip()
            if not user_input:
                continue
            
            parts = user_input.split()
            command = parts[0].lower()
            
            # Exit commands
            if command in ['quit', 'exit']:
                print("\n  💾 Tasks saved. Goodbye!\n")
                break
            
            # Help
            elif command == 'help':
                print_help()
            
            # Add task: add Buy milk p=1
            elif command == 'add':
                if len(parts) < 2:
                    print("  ❌ Usage: add <title> [p=1|2|3]")
                    continue
                
                # Parse priority if provided
                priority = 2  # default medium
                title_parts = []
                for part in parts[1:]:
                    if part.startswith('p='):
                        try:
                            priority = int(part[2:])
                            if priority not in [1, 2, 3]:
                                raise ValueError
                        except:
                            print("  ❌ Priority must be 1, 2, or 3")
                            priority = None
                    else:
                        title_parts.append(part)
                
                if priority is None:
                    continue
                
                title = ' '.join(title_parts)
                try:
                    task = manager.create_task(title, priority)
                    print(f"  ✅ Added task #{task.id}: \"{task.title}\" (Priority: {task.priority})")
                except ValueError as e:
                    print(f"  ❌ {e}")
            
            # List tasks
            elif command == 'list':
                show_all = True
                if len(parts) > 1 and parts[1].lower() == 'active':
                    show_all = False
                tasks = manager.get_all_tasks()
                if show_all:
                    print_tasks(tasks)
                else:
                    active_tasks = [t for t in tasks if not t.completed]
                    print_tasks(active_tasks, show_completed=False)
            
            # Mark done
            elif command == 'done':
                if len(parts) != 2:
                    print("  ❌ Usage: done <id>")
                    continue
                try:
                    task_id = int(parts[1])
                    if manager.update_task(task_id, completed=True):
                        task = manager.get_task(task_id)
                        print(f"  ✅ Task #{task_id} marked as completed!")
                    else:
                        print(f"  ❌ Task #{task_id} not found")
                except ValueError:
                    print("  ❌ Invalid ID. Please enter a number")
            
            # Undo (mark not completed)
            elif command == 'undo':
                if len(parts) != 2:
                    print("  ❌ Usage: undo <id>")
                    continue
                try:
                    task_id = int(parts[1])
                    if manager.update_task(task_id, completed=False):
                        print(f"  🔄 Task #{task_id} marked as active again")
                    else:
                        print(f"  ❌ Task #{task_id} not found")
                except ValueError:
                    print("  ❌ Invalid ID. Please enter a number")
            
            # Update title
            elif command == 'update':
                if len(parts) < 3:
                    print("  ❌ Usage: update <id> <new title>")
                    continue
                try:
                    task_id = int(parts[1])
                    new_title = ' '.join(parts[2:])
                    if manager.update_task(task_id, title=new_title):
                        print(f"  ✏️ Task #{task_id} updated to: \"{new_title}\"")
                    else:
                        print(f"  ❌ Task #{task_id} not found")
                except ValueError:
                    print("  ❌ Invalid ID")
                except ValueError as e:
                    print(f"  ❌ {e}")
            
            # Change priority
            elif command == 'priority':
                if len(parts) != 3:
                    print("  ❌ Usage: priority <id> <1|2|3>")
                    continue
                try:
                    task_id = int(parts[1])
                    priority = int(parts[2])
                    if manager.update_task(task_id, priority=priority):
                        priority_names = {1: "High 🔴", 2: "Medium 🟡", 3: "Low 🟢"}
                        print(f"  🎯 Task #{task_id} priority set to {priority_names[priority]}")
                    else:
                        print(f"  ❌ Task #{task_id} not found")
                except ValueError:
                    print("  ❌ Invalid ID or priority (use 1, 2, or 3)")
                except ValueError as e:
                    print(f"  ❌ {e}")
            
            # Delete task
            elif command == 'delete':
                if len(parts) != 2:
                    print("  ❌ Usage: delete <id>")
                    continue
                try:
                    task_id = int(parts[1])
                    task = manager.get_task(task_id)
                    if task:
                        confirm = input(f"  ⚠️ Delete task #{task_id} \"{task.title}\"? (y/n): ").lower()
                        if confirm == 'y':
                            if manager.delete_task(task_id):
                                print(f"  🗑️ Task #{task_id} deleted")
                    else:
                        print(f"  ❌ Task #{task_id} not found")
                except ValueError:
                    print("  ❌ Invalid ID")
            
            # Search
            elif command == 'search':
                if len(parts) < 2:
                    print("  ❌ Usage: search <text>")
                    continue
                query = ' '.join(parts[1:])
                search_tasks(manager, query)
            
            # Statistics
            elif command == 'stats':
                print_stats(manager)
            
            else:
                print(f"  ❌ Unknown command: {command}. Type 'help'")
        
        except KeyboardInterrupt:
            print("\n\n  💾 Saving tasks...")
            manager.save_tasks()
            print("  Goodbye!\n")
            break
        except Exception as e:
            print(f"  ❌ Unexpected error: {e}")


if __name__ == "__main__":
    main()