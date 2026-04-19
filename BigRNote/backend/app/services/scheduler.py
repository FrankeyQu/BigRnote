"""
定时任务调度器
管理所有后台任务：数据采集、模型更新、报告生成等
"""
from __future__ import annotations

import asyncio
import logging
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from threading import Thread

try:
    import croniter
except ImportError:  # pragma: no cover - fallback for lightweight dev environments
    croniter = None

logger = logging.getLogger("bigrnote.scheduler")


class _SimpleCron:
    """Small cron fallback that supports fixed minute/hour/day values and '*'."""

    def __init__(self, schedule: str, base_time: datetime):
        parts = schedule.split()
        if len(parts) != 5:
            raise ValueError(f"Unsupported cron expression: {schedule}")
        self.minute, self.hour, self.day, self.month, self.weekday = parts
        self.base_time = base_time.replace(second=0, microsecond=0)

    def get_next(self, _type):
        candidate = self.base_time + timedelta(minutes=1)
        for _ in range(60 * 24 * 370):
            if self._matches(candidate):
                return candidate
            candidate += timedelta(minutes=1)
        raise ValueError("Unable to find next run time")

    def _matches(self, dt: datetime) -> bool:
        checks = [
            self._matches_part(self.minute, dt.minute),
            self._matches_part(self.hour, dt.hour),
            self._matches_part(self.day, dt.day),
            self._matches_part(self.month, dt.month),
            self._matches_part(self.weekday, (dt.weekday() + 1) % 7),
        ]
        return all(checks)

    @staticmethod
    def _matches_part(expr: str, value: int) -> bool:
        if expr == "*":
            return True
        if expr.startswith("*/"):
            step = int(expr[2:])
            return value % step == 0
        return any(
            value == int(part)
            for part in expr.split(",")
            if part.isdigit()
        )


class TaskStatus(Enum):
    """任务状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskType(Enum):
    """任务类型"""
    DATA_COLLECTION = "data_collection"
    MODEL_UPDATE = "model_update"
    REPORT_GENERATION = "report_generation"
    TREND_UPDATE = "trend_update"
    CACHE_CLEANUP = "cache_cleanup"
    CUSTOM = "custom"


@dataclass
class ScheduledTask:
    """定时任务定义"""
    name: str
    task_type: TaskType
    func: Callable
    schedule: str
    args: tuple = ()
    kwargs: dict = field(default_factory=dict)
    enabled: bool = True
    timeout: int = 3600
    retry_count: int = 3
    retry_delay: int = 60


@dataclass
class TaskExecution:
    """任务执行记录"""
    task_name: str
    task_type: TaskType
    status: TaskStatus
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_seconds: float = 0.0
    result: Optional[Any] = None
    error: Optional[str] = None
    retry_count: int = 0


@dataclass
class SchedulerStats:
    """调度器统计"""
    total_runs: int = 0
    successful_runs: int = 0
    failed_runs: int = 0
    last_run: Optional[datetime] = None
    next_run: Optional[datetime] = None
    uptime_seconds: float = 0.0


class TaskScheduler:
    """
    定时任务调度器

    功能：
    1. 支持 cron 表达式调度
    2. 支持固定间隔调度
    3. 任务执行状态跟踪
    4. 失败自动重试
    5. 并发控制
    """

    def __init__(self, max_concurrent: int = 5):
        self.max_concurrent = max_concurrent
        self.tasks: Dict[str, ScheduledTask] = {}
        self.next_run_times: Dict[str, datetime] = {}
        self.executions: List[TaskExecution] = []
        self.running_tasks: Dict[str, asyncio.Task] = {}
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self._running = False
        self._scheduler_task: Optional[asyncio.Task] = None
        self._start_time = datetime.now()
        self._stats = SchedulerStats()

    def register_task(self, task: ScheduledTask):
        """注册任务"""
        self.tasks[task.name] = task
        next_run = self._get_next_run(task.schedule)
        if next_run:
            self.next_run_times[task.name] = next_run
        logger.info(f"任务已注册: {task.name} ({task.schedule})")

    def unregister_task(self, name: str):
        """取消注册任务"""
        if name in self.tasks:
            del self.tasks[name]
            self.next_run_times.pop(name, None)
            logger.info(f"任务已取消注册: {name}")

    def get_task(self, name: str) -> Optional[ScheduledTask]:
        """获取任务"""
        return self.tasks.get(name)

    def list_tasks(self) -> List[Dict]:
        """列出所有任务"""
        result = []
        for name, task in self.tasks.items():
            next_run = self.next_run_times.get(name) or self._get_next_run(task.schedule)
            result.append({
                "name": name,
                "type": task.task_type.value,
                "schedule": task.schedule,
                "enabled": task.enabled,
                "next_run": next_run.isoformat() if next_run else None
            })
        return result

    def _get_next_run(
        self,
        schedule: str,
        base_time: Optional[datetime] = None
    ) -> Optional[datetime]:
        """计算下次执行时间"""
        try:
            cron_base = base_time or datetime.now()
            cron = (
                croniter.croniter(schedule, cron_base)
                if croniter is not None
                else _SimpleCron(schedule, cron_base)
            )
            return cron.get_next(datetime)
        except Exception as e:
            logger.error(f"解析cron表达式失败: {schedule} - {e}")
            return None

    async def start(self):
        """启动调度器"""
        if self._running:
            logger.warning("调度器已在运行中")
            return

        self._running = True
        self._start_time = datetime.now()
        logger.info("任务调度器启动")

        self._scheduler_task = asyncio.create_task(self._run_scheduler())

    async def stop(self):
        """停止调度器"""
        self._running = False

        for name, task in list(self.running_tasks.items()):
            task.cancel()
            logger.info(f"任务已取消: {name}")

        if self._scheduler_task:
            self._scheduler_task.cancel()

        self._stats.uptime_seconds = (datetime.now() - self._start_time).total_seconds()
        logger.info(f"任务调度器已停止，运行时间: {self._stats.uptime_seconds:.0f}秒")

    async def _run_scheduler(self):
        """调度器主循环"""
        while self._running:
            try:
                now = datetime.now()

                for name, task in self.tasks.items():
                    if not task.enabled:
                        continue

                    if name in self.running_tasks:
                        continue

                    next_run = self.next_run_times.get(name)
                    if next_run is None:
                        next_run = self._get_next_run(task.schedule, now)
                        if next_run:
                            self.next_run_times[name] = next_run

                    if next_run and now >= next_run:
                        self.next_run_times[name] = self._get_next_run(task.schedule, next_run)
                        asyncio.create_task(self._execute_task(task))

                await asyncio.sleep(30)

            except Exception as e:
                logger.error(f"调度器异常: {e}")
                await asyncio.sleep(60)

    async def _execute_task(self, task: ScheduledTask):
        """执行任务"""
        async with self.semaphore:
            execution = TaskExecution(
                task_name=task.name,
                task_type=task.task_type,
                status=TaskStatus.RUNNING,
                started_at=datetime.now()
            )

            self.running_tasks[task.name] = asyncio.current_task()
            self._stats.total_runs += 1
            self._stats.last_run = datetime.now()

            logger.info(f"开始执行任务: {task.name}")

            for retry in range(task.retry_count + 1):
                try:
                    if asyncio.iscoroutinefunction(task.func):
                        result = await asyncio.wait_for(
                            task.func(*task.args, **task.kwargs),
                            timeout=task.timeout
                        )
                    else:
                        result = await asyncio.get_event_loop().run_in_executor(
                            None,
                            lambda: task.func(*task.args, **task.kwargs)
                        )

                    execution.status = TaskStatus.COMPLETED
                    execution.completed_at = datetime.now()
                    execution.duration_seconds = (
                        execution.completed_at - execution.started_at
                    ).total_seconds()
                    execution.result = result
                    self._stats.successful_runs += 1

                    logger.info(
                        f"任务完成: {task.name}, "
                        f"耗时: {execution.duration_seconds:.2f}秒"
                    )
                    break

                except asyncio.TimeoutError:
                    execution.error = f"任务超时 ({task.timeout}秒)"
                    logger.warning(f"任务超时: {task.name}")

                except Exception as e:
                    execution.error = str(e)
                    logger.error(f"任务执行失败: {task.name} - {e}")

                    if retry < task.retry_count:
                        execution.retry_count = retry + 1
                        logger.info(f"等待 {task.retry_delay} 秒后重试...")
                        await asyncio.sleep(task.retry_delay)
                    else:
                        execution.status = TaskStatus.FAILED
                        self._stats.failed_runs += 1

            self.executions.append(execution)
            self.executions = self.executions[-100:]

            if task.name in self.running_tasks:
                del self.running_tasks[task.name]

    async def run_task_now(self, name: str) -> bool:
        """立即执行任务"""
        task = self.tasks.get(name)
        if not task:
            logger.error(f"任务不存在: {name}")
            return False

        if name in self.running_tasks:
            logger.warning(f"任务已在运行中: {name}")
            return False

        await self._execute_task(task)
        return True

    def get_executions(self, limit: int = 50) -> List[Dict]:
        """获取执行记录"""
        result = []
        for exec in self.executions[-limit:]:
            result.append({
                "task_name": exec.task_name,
                "task_type": exec.task_type.value,
                "status": exec.status.value,
                "started_at": exec.started_at.isoformat() if exec.started_at else None,
                "completed_at": exec.completed_at.isoformat() if exec.completed_at else None,
                "duration_seconds": exec.duration_seconds,
                "error": exec.error,
                "retry_count": exec.retry_count
            })
        return result

    def get_stats(self) -> Dict:
        """获取调度器统计"""
        return {
            "running": self._running,
            "total_tasks": len(self.tasks),
            "enabled_tasks": sum(1 for t in self.tasks.values() if t.enabled),
            "running_tasks": len(self.running_tasks),
            "total_runs": self._stats.total_runs,
            "successful_runs": self._stats.successful_runs,
            "failed_runs": self._stats.failed_runs,
            "success_rate": (
                self._stats.successful_runs / max(1, self._stats.total_runs) * 100
            ),
            "last_run": self._stats.last_run.isoformat() if self._stats.last_run else None,
            "uptime_seconds": self._stats.uptime_seconds or (
                datetime.now() - self._start_time
            ).total_seconds()
        }


class BackgroundTaskService:
    """
    后台任务服务

    提供常用的后台任务定义
    """

    def __init__(
        self,
        scheduler: TaskScheduler,
        collector: Any,
        learner: Any,
        cache_manager: Optional[Any] = None
    ):
        self.scheduler = scheduler
        self.collector = collector
        self.learner = learner
        self.cache_manager = cache_manager

        self._register_default_tasks()

    def _register_default_tasks(self):
        """注册默认任务"""

        self.scheduler.register_task(ScheduledTask(
            name="data_collection",
            task_type=TaskType.DATA_COLLECTION,
            func=self._collect_data,
            schedule="0 */6 * * *",
            timeout=1800,
            retry_count=2
        ))

        self.scheduler.register_task(ScheduledTask(
            name="model_update",
            task_type=TaskType.MODEL_UPDATE,
            func=self._update_model,
            schedule="0 */6 * * *",
            timeout=3600,
            retry_count=1
        ))

        self.scheduler.register_task(ScheduledTask(
            name="trend_update",
            task_type=TaskType.TREND_UPDATE,
            func=self._update_trends,
            schedule="0 */1 * * *",
            timeout=600,
            retry_count=2
        ))

        self.scheduler.register_task(ScheduledTask(
            name="cache_cleanup",
            task_type=TaskType.CACHE_CLEANUP,
            func=self._cleanup_cache,
            schedule="0 3 * * *",
            timeout=300,
            retry_count=1
        ))

    async def _collect_data(self):
        """数据采集任务"""
        logger.info("执行数据采集任务...")

        categories = ["food", "fashion", "tech", "travel", "beauty"]
        for category in categories:
            try:
                notes = await self.collector.collect_notes(
                    category=category,
                    limit=500
                )
                logger.info(f"{category}: 采集 {len(notes)} 条数据")
            except Exception as e:
                logger.error(f"采集 {category} 失败: {e}")

        return {"status": "completed", "categories": len(categories)}

    async def _update_model(self):
        """模型更新任务"""
        logger.info("执行模型更新任务...")

        if self.learner:
            should_retrain, reason = self.learner.should_full_retrain()

            if should_retrain:
                logger.info(f"触发全量重训练: {reason}")
                training_data = await self._collect_data_for_update()
                if len(training_data) > 0:
                    return self.learner.full_retrain(training_data)
                return {"status": "skipped", "reason": "no_training_data"}
            else:
                logger.info("执行增量更新")
                new_data = await self._collect_data_for_update()
                if len(new_data) > 0:
                    return self.learner.incremental_train(new_data)

        return {"status": "skipped", "reason": "learner_not_initialized"}

    async def _collect_data_for_update(self):
        """采集用于模型更新的数据"""
        try:
            data = await self.collector.collect_notes(
                category="all",
                limit=500
            )

            import pandas as pd
            records = []
            for note in data:
                records.append({
                    "title": note.title,
                    "content": note.content,
                    "category": note.category,
                    "published_at": note.published_at,
                    "likes_count": note.likes_count,
                    "collects_count": note.collects_count,
                    "comments_count": note.comments_count,
                    "shares_count": note.shares_count
                })

            return pd.DataFrame(records)
        except Exception as e:
            logger.error(f"采集更新数据失败: {e}")
            return pd.DataFrame()

    async def _update_trends(self):
        """趋势更新任务"""
        logger.info("执行趋势更新任务...")

        try:
            trends = await self.collector.collect_trending()
            logger.info(f"获取 {len(trends)} 个热门话题")
            return {"status": "completed", "trends": len(trends)}
        except Exception as e:
            logger.error(f"趋势更新失败: {e}")
            return {"status": "failed", "error": str(e)}

    async def _cleanup_cache(self):
        """缓存清理任务"""
        logger.info("执行缓存清理任务...")

        if self.cache_manager:
            try:
                cleaned = await self.cache_manager.cleanup()
                logger.info(f"清理了 {cleaned} 条缓存")
                return {"status": "completed", "cleaned": cleaned}
            except Exception as e:
                logger.error(f"缓存清理失败: {e}")
                return {"status": "failed", "error": str(e)}

        return {"status": "skipped", "reason": "cache_manager_not_initialized"}


_global_scheduler: Optional[TaskScheduler] = None


def get_scheduler() -> TaskScheduler:
    global _global_scheduler
    if _global_scheduler is None:
        _global_scheduler = TaskScheduler()
    return _global_scheduler
