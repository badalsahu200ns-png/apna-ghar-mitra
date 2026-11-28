from app.database.session import SessionLocal
from app.models.entities import Lead, Reminder, Appointment
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

db = SessionLocal()
now = datetime.now(ZoneInfo('Asia/Kolkata'))
today_str = now.strftime('%Y-%m-%d')
tom_str = (now + timedelta(days=1)).strftime('%Y-%m-%d')

print("TODAY:", today_str)
print("TOMORROW:", tom_str)

l_tom = db.query(Lead).filter(Lead.next_follow_up_date == tom_str).all()
r_tom = db.query(Reminder).filter(Reminder.due_date == tom_str).all()
a_tom = db.query(Appointment).filter(Appointment.appointment_date == tom_str).all()

print("LEADS NEXT_FOLLOW_UP TOMORROW:", len(l_tom))
print("REMINDERS TOMORROW:", len(r_tom), [f"{r.customer_name} ({r.due_time}: {r.title})" for r in r_tom])
print("APPOINTMENTS TOMORROW:", len(a_tom), [f"{a.customer_name} ({a.start_time}: {a.appointment_type})" for a in a_tom])

l_today = db.query(Lead).filter(Lead.next_follow_up_date == today_str).all()
r_today = db.query(Reminder).filter(Reminder.due_date == today_str).all()
a_today = db.query(Appointment).filter(Appointment.appointment_date == today_str).all()

print("LEADS NEXT_FOLLOW_UP TODAY:", len(l_today))
print("REMINDERS TODAY:", len(r_today), [f"{r.customer_name} ({r.due_time}: {r.title})" for r in r_today])
print("APPOINTMENTS TODAY:", len(a_today), [f"{a.customer_name} ({a.start_time}: {a.appointment_type})" for a in a_today])
