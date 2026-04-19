import sys
import unittest
from datetime import datetime
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.services.scheduler import ScheduledTask, TaskScheduler, TaskType


class SchedulerTests(unittest.TestCase):
    def test_register_task_tracks_next_run(self):
        scheduler = TaskScheduler()
        task = ScheduledTask(
            name="demo",
            task_type=TaskType.CUSTOM,
            func=lambda: None,
            schedule="0 * * * *",
        )

        scheduler.register_task(task)

        self.assertIn("demo", scheduler.next_run_times)
        self.assertIsInstance(scheduler.next_run_times["demo"], datetime)

    def test_unregister_task_clears_next_run(self):
        scheduler = TaskScheduler()
        task = ScheduledTask(
            name="demo",
            task_type=TaskType.CUSTOM,
            func=lambda: None,
            schedule="0 * * * *",
        )

        scheduler.register_task(task)
        scheduler.unregister_task("demo")

        self.assertNotIn("demo", scheduler.next_run_times)


if __name__ == "__main__":
    unittest.main()
