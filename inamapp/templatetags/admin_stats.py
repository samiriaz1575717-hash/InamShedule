import json
from datetime import timedelta
from django import template
from django.contrib.auth.models import User
from django.db.models import Sum
from django.utils import timezone
from inamapp.models import Timetable, Appointment

register = template.Library()


@register.simple_tag
def get_admin_stats():
    today = timezone.localdate()
    today_slots = Timetable.objects.filter(date=today).order_by('start_time')
    upcoming_slots = Timetable.objects.filter(date__gte=today).order_by('date', 'start_time')[:10]

    total_appointments = Appointment.objects.count()
    pending_appointments = Appointment.objects.filter(status='Pending').count()
    approved_appointments = Appointment.objects.filter(status='Approved').count()
    rejected_appointments = Appointment.objects.filter(status='Rejected').count()

    paid_revenue = Appointment.objects.filter(is_paid=True).aggregate(
        total=Sum('fee_amount')
    )['total'] or 0

    total_users = User.objects.count()
    recent_appointments = (
        Appointment.objects.select_related('user')
        .order_by('-created_at', '-date', '-start_time')[:6]
    )

    # 7-day trend for Chart.js
    trend_labels = []
    trend_appointments = []
    trend_revenue = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        day_appts = Appointment.objects.filter(date=day)
        day_rev = day_appts.filter(is_paid=True).aggregate(total=Sum('fee_amount'))['total'] or 0
        trend_labels.append(day.strftime('%b %d'))
        trend_appointments.append(day_appts.count())
        trend_revenue.append(float(day_rev))

    return {
        'today': today,
        'today_free': today_slots.filter(status='Free').count(),
        'today_busy': today_slots.filter(status='Busy').count(),
        'today_slots': today_slots[:8],
        'upcoming_slots': upcoming_slots,
        'total_appointments': total_appointments,
        'pending_appointments': pending_appointments,
        'approved_appointments': approved_appointments,
        'rejected_appointments': rejected_appointments,
        'paid_revenue': paid_revenue,
        'total_users': total_users,
        'recent_appointments': recent_appointments,
        'trend_labels_json': json.dumps(trend_labels),
        'trend_appointments_json': json.dumps(trend_appointments),
        'trend_revenue_json': json.dumps(trend_revenue),
        'status_counts_json': json.dumps([
            approved_appointments,
            pending_appointments,
            rejected_appointments,
        ]),
    }
