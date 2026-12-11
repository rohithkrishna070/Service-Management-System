from apscheduler.schedulers.background import BackgroundScheduler
from services.reminders import send_due_stamping_reminders


def start_scheduler(app):
    scheduler = BackgroundScheduler()

    def daily_reminder_job():
        with app.app_context():
            send_due_stamping_reminders(days_ahead=30)

    # Runs once every 24 hours in the background
    scheduler.add_job(daily_reminder_job, 'interval', hours=24, id='stamping_reminders', replace_existing=True)
    scheduler.start()
    return scheduler