"""
Celery application configuration and tasks
"""

from celery import Celery
from celery.signals import task_prerun, task_postrun, task_failure
import logging

from battle_executor.config import settings

logger = logging.getLogger(__name__)

# Create Celery application
celery_app = Celery(
    "battle_executor",
    broker=settings.get_celery_broker_url(),
    backend=settings.get_celery_result_backend(),
    include=["battle_executor.workers.tasks"],
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=settings.celery_task_time_limit,
    task_soft_time_limit=settings.celery_task_soft_time_limit,
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=100,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    broker_connection_retry_on_startup=True,
)

# Task routing (optional - for prioritization)
celery_app.conf.task_routes = {
    "battle_executor.workers.tasks.execute_battle": {"queue": "battles"},
    "battle_executor.workers.tasks.execute_ranked_battle": {"queue": "ranked"},
    "battle_executor.workers.tasks.execute_tournament": {"queue": "tournaments"},
}


# Celery signals for monitoring
@task_prerun.connect
def task_prerun_handler(task_id: str, task: Celery.Task, **kwargs: dict) -> None:
    """Log when task starts"""
    logger.info(f"Task {task.name} [{task_id}] started")


@task_postrun.connect
def task_postrun_handler(
    task_id: str, task: Celery.Task, retval: dict, **kwargs: dict
) -> None:
    """Log when task completes"""
    logger.info(f"Task {task.name} [{task_id}] completed")


@task_failure.connect
def task_failure_handler(
    task_id: str, exception: Exception, traceback: str, **kwargs: dict
) -> None:
    """Log when task fails"""
    logger.error(f"Task [{task_id}] failed: {exception}\n{traceback}")


def run_worker() -> None:
    """Entry point for running Celery worker"""
    celery_app.worker_main(
        [
            "worker",
            "--loglevel=info",
            f"--concurrency={settings.celery_worker_concurrency}",
            "--queues=battles,ranked,tournaments",
        ]
    )


if __name__ == "__main__":
    run_worker()
