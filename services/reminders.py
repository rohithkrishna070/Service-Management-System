from datetime import date, timedelta
from db import get_db


def compute_stamping_status(due_date, current_status=None):
    """Return dynamic stamping status string based on due_date."""
    if current_status in ('Completed', 'Postponed'):
        return current_status
    if due_date is None:
        return 'Upcoming'

    today = date.today()
    current_month = today.month
    current_year = today.year
    if current_month == 12:
        next_month, next_month_year = 1, current_year + 1
    else:
        next_month, next_month_year = current_month + 1, current_year

    if due_date < today:
        return "Overdue"
    if due_date.month == current_month and due_date.year == current_year:
        return "Due This Month"
    if due_date.month == next_month and due_date.year == next_month_year:
        return "Due Next Month"
    return "Upcoming"


def send_due_stamping_reminders(days_ahead=30):
    """
    Automatically create in-app notifications for customers whose stamping
    is overdue or due within `days_ahead` days and hasn't been reminded yet.
    Returns the number of notifications created.
    """
    db = get_db()
    cursor = db.cursor(dictionary=True)

    cutoff = date.today() + timedelta(days=days_ahead)
    sent_count = 0

    cursor.execute(
        """
        SELECT cs.stamp_id, cs.customer_id, cs.next_due_date, c.name
        FROM customer_stamping cs
        JOIN customers c ON c.id = cs.customer_id
        WHERE cs.status NOT IN ('Completed', 'Postponed')
          AND cs.reminder_sent = 0
          AND cs.next_due_date <= %s
        """,
        (cutoff,),
    )
    due_rows = cursor.fetchall()

    for row in due_rows:
        is_overdue = row['next_due_date'] < date.today()
        title = "Overdue Stamping Alert" if is_overdue else "Upcoming Stamping Reminder"
        msg = (
            f"Hello {row['name']}, your weighing machine annual stamping "
            f"{'was due on' if is_overdue else 'is due on'} {row['next_due_date']}. "
            "Please contact us to schedule your stamping."
        )
        cursor.execute(
            "INSERT INTO notifications (customer_id, title, message) VALUES (%s, %s, %s)",
            (row['customer_id'], title, msg),
        )
        cursor.execute(
            "UPDATE customer_stamping SET reminder_sent = 1 WHERE stamp_id = %s",
            (row['stamp_id'],),
        )
        sent_count += 1

    if sent_count:
        db.commit()
    cursor.close()
    return sent_count
