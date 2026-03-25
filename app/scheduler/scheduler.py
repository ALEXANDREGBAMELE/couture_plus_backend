from apscheduler.schedulers.background import BackgroundScheduler
from app.scheduler.jobs import reminder_before_delivery, reminder_not_collected

scheduler = BackgroundScheduler()

def start_scheduler():

    scheduler.add_job(
        reminder_before_delivery,
        "interval",
        hours=12
    )

    scheduler.add_job(
        reminder_not_collected,
        "interval",
        hours=24
    )

    scheduler.start()