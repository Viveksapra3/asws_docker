"""
Celery Application Configuration
Production-grade distributed task queue for handling background jobs
"""

from celery import Celery
import os
from kombu import Exchange, Queue

# Redis connection (will be configured via environment variables)
# Option 1: Use REDIS_URL directly (recommended for Upstash)
REDIS_URL = os.getenv('REDIS_URL', None)

# Option 2: Build from individual components (fallback)
if REDIS_URL:
    # Use the full Redis URL (supports rediss:// for SSL)
    BROKER_URL = REDIS_URL
    BACKEND_URL = REDIS_URL
else:
    # Build from individual components
    REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
    REDIS_PORT = os.getenv('REDIS_PORT', '6379')
    REDIS_DB = os.getenv('REDIS_DB', '0')
    REDIS_PASSWORD = os.getenv('REDIS_PASSWORD', None)
    REDIS_USE_SSL = os.getenv('REDIS_USE_SSL', 'false').lower() == 'true'
    
    # Build Redis URL
    protocol = 'rediss' if REDIS_USE_SSL else 'redis'
    if REDIS_PASSWORD:
        BROKER_URL = f'{protocol}://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}'
    else:
        BROKER_URL = f'{protocol}://{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}'
    
    BACKEND_URL = BROKER_URL

# Initialize Celery
celery_app = Celery(
    'profai',
    broker=BROKER_URL,
    backend=BACKEND_URL,
    include=['tasks.pdf_processing', 'tasks.quiz_generation']
)

# Celery Configuration
celery_app.conf.update(
    # Task routing
    task_routes={
        'tasks.pdf_processing.*': {'queue': 'pdf_processing'},
        'tasks.quiz_generation.*': {'queue': 'quiz_generation'},
    },
    
    # Task execution
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='Asia/Kolkata',
    enable_utc=True,
    
    # Task time limits
    task_time_limit=3600,  # 1 hour hard limit
    task_soft_time_limit=3000,  # 50 minutes soft limit
    
    # Task result backend
    result_expires=86400,  # Results expire after 24 hours
    result_backend_transport_options={
        'master_name': 'mymaster'
    },
    
    # Worker configuration
    worker_prefetch_multiplier=1,  # Fetch one task at a time (for long-running tasks)
    worker_max_tasks_per_child=50,  # Restart worker after 50 tasks (memory management)
    
    # Task acknowledgment
    task_acks_late=True,  # Acknowledge after task completion
    task_reject_on_worker_lost=True,  # Re-queue if worker dies
    
    # Task retries
    task_autoretry_for=(Exception,),
    task_retry_kwargs={'max_retries': 3},
    task_retry_backoff=True,
    task_retry_backoff_max=600,  # 10 minutes max backoff
    
    # Monitoring
    worker_send_task_events=True,
    task_send_sent_event=True,
    
    # Priority queues
    task_default_priority=5,
    task_queue_max_priority=10,
    
    # Beat schedule (for periodic tasks if needed)
    beat_schedule={},
)

# Define queues with priorities
celery_app.conf.task_queues = (
    Queue(
        'pdf_processing',
        Exchange('pdf_processing'),
        routing_key='pdf_processing',
        queue_arguments={'x-max-priority': 10}
    ),
    Queue(
        'quiz_generation',
        Exchange('quiz_generation'),
        routing_key='quiz_generation',
        queue_arguments={'x-max-priority': 10}
    ),
)

if __name__ == '__main__':
    celery_app.start()
