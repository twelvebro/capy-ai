"""APScheduler-based cycle manager for PHANTOM."""

from __future__ import annotations

from typing import Callable, Coroutine

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from src.utils.config import load_schedule_config
from src.utils.logger import get_logger

log = get_logger("orchestrator.scheduler")


class PhantomScheduler:
    """Manage all scheduled agent cycles."""

    def __init__(self, schedule_config: dict | None = None):
        self._scheduler = AsyncIOScheduler(
            job_defaults={"coalesce": True, "max_instances": 1},
        )
        self._config = schedule_config or load_schedule_config()
        self._paused = False

    def register_health_cycle(self, func: Callable[..., Coroutine]) -> None:
        """Health check every 30 minutes."""
        minutes = self._config.get("cycles", {}).get("health", {}).get("interval_minutes", 30)
        self._scheduler.add_job(
            func, IntervalTrigger(minutes=minutes),
            id="health_check", name="Health Check",
            replace_existing=True,
        )
        log.info("Registered health check every %dm", minutes)

    def register_pve_cycle(self, func: Callable[..., Coroutine]) -> None:
        """PvE grind every 4 hours."""
        hours = self._config.get("cycles", {}).get("pve", {}).get("interval_hours", 4)
        self._scheduler.add_job(
            func, IntervalTrigger(hours=hours),
            id="pve_cycle", name="PvE Grind",
            replace_existing=True,
        )
        log.info("Registered PvE cycle every %dh", hours)

    def register_quest_cycle(self, func: Callable[..., Coroutine]) -> None:
        """Quest sweep every 6 hours."""
        hours = self._config.get("cycles", {}).get("quest", {}).get("interval_hours", 6)
        self._scheduler.add_job(
            func, IntervalTrigger(hours=hours),
            id="quest_cycle", name="Quest Sweep",
            replace_existing=True,
        )
        log.info("Registered quest cycle every %dh", hours)

    def register_pvp_cycle(self, func: Callable[..., Coroutine]) -> None:
        """PvP at configured UTC times."""
        times = self._config.get("cycles", {}).get("pvp", {}).get("times_utc", ["08:00", "20:00"])
        for i, t in enumerate(times):
            h, m = t.split(":")
            self._scheduler.add_job(
                func, CronTrigger(hour=int(h), minute=int(m)),
                id=f"pvp_{i}", name=f"PvP Window {t}",
                replace_existing=True,
            )
        log.info("Registered PvP at %s UTC", times)

    def register_daily_report(self, func: Callable[..., Coroutine]) -> None:
        """Daily report at midnight UTC (or operator-configured cron)."""
        cron = self._config.get("cycles", {}).get("report", {}).get("daily_digest", "0 0 * * *")
        parts = cron.split()
        if len(parts) != 5:
            log.warning("Invalid daily_digest cron %r — falling back to '0 0 * * *'", cron)
            parts = ["0", "0", "*", "*", "*"]
            cron = " ".join(parts)
        self._scheduler.add_job(
            func, CronTrigger(
                minute=parts[0], hour=parts[1], day=parts[2],
                month=parts[3], day_of_week=parts[4],
            ),
            id="daily_report", name="Daily Report",
            replace_existing=True,
        )
        log.info("Registered daily report: %s", cron)

    def register_audit_cycle(self, func: Callable[..., Coroutine]) -> None:
        """Self-audit cycle (default: weekly Monday 00:30 UTC)."""
        audit_cfg = self._config.get("cycles", {}).get("audit", {})
        cron = audit_cfg.get("cron", "30 0 * * 1")
        parts = cron.split()
        if len(parts) != 5:
            log.warning("Invalid audit cron %r — falling back to '30 0 * * 1'", cron)
            parts = ["30", "0", "*", "*", "1"]
            cron = " ".join(parts)
        self._scheduler.add_job(
            func, CronTrigger(
                minute=parts[0], hour=parts[1], day=parts[2],
                month=parts[3], day_of_week=parts[4],
            ),
            id="audit_cycle", name="Self-Audit",
            replace_existing=True,
        )
        log.info("Registered audit cycle: %s", cron)

    def register_social_cycle(self, func: Callable[..., Coroutine]) -> None:
        """Social quests every 8 hours."""
        hours = self._config.get("cycles", {}).get("social", {}).get("interval_hours", 8)
        self._scheduler.add_job(
            func, IntervalTrigger(hours=hours),
            id="social_cycle", name="Social Quests",
            replace_existing=True,
        )
        log.info("Registered social cycle every %sh", hours)

    def start(self) -> None:
        if not self._scheduler.running:
            self._scheduler.start()
            log.info("Scheduler started with %d jobs", len(self._scheduler.get_jobs()))

    def pause(self) -> None:
        self._scheduler.pause()
        self._paused = True
        log.info("Scheduler paused")

    def resume(self) -> None:
        self._scheduler.resume()
        self._paused = False
        log.info("Scheduler resumed")

    def shutdown(self) -> None:
        if self._scheduler.running:
            self._scheduler.shutdown(wait=False)
            log.info("Scheduler shutdown")

    def get_jobs_summary(self) -> list[dict[str, str]]:
        results = []
        for job in self._scheduler.get_jobs():
            next_run = "paused"
            try:
                if job.next_run_time:
                    next_run = str(job.next_run_time)
            except AttributeError:
                pass
            results.append({"id": job.id, "name": job.name, "next_run": next_run})
        return results

    @property
    def is_paused(self) -> bool:
        return self._paused
