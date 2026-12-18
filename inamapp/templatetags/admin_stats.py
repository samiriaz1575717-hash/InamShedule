from django import template
from django.db.models import Sum
from django.utils import timezone
from inamapp.models import Timetable, Appointment

register = template.Library()


@register.simple_tag
def get_admin_stats():
    today = timezone.localdate()
    today_slots = Timetable.objects.filter(date=today)
    total_appointments = Appointment.objects.count()
    pending_appointments = Appointment.objects.filter(status='Pending').count()
    paid_revenue = Appointment.objects.filter(is_paid=True).aggregate(
        total=Sum('fee_amount')
    )['total'] or 0

    return {
        'today_free': today_slots.filter(status='Free').count(),
        'today_busy': today_slots.filter(status='Busy').count(),
        'total_appointments': total_appointments,
        'pending_appointments': pending_appointments,
        'paid_revenue': paid_revenue,
    }
