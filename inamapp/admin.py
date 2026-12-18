import csv
from datetime import datetime, timedelta
from django.contrib import admin, messages
from django.contrib.auth.models import Group, User
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.db.models import Count
from django.http import HttpResponse
from django.utils import timezone
from django.utils.html import format_html
from .models import Timetable, Appointment
from .forms import TimetableForm


admin.site.site_header = "Inam Schedule Control Center"
admin.site.site_title = "Inam Schedule Admin"
admin.site.index_title = "Executive Dashboard & Operations"

# Remove Groups from Admin
admin.site.unregister(Group)

# Customize Users in Admin
admin.site.unregister(User)


def export_queryset_to_csv(filename_prefix, headers, rows):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{filename_prefix}.csv"'
    writer = csv.writer(response)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(row)
    return response


@admin.register(User)
class CustomUserAdmin(BaseUserAdmin):
    list_display = (
        'username',
        'email',
        'full_name',
        'appointment_count',
        'staff_badge',
        'active_badge',
        'date_joined',
    )
    list_filter = ('is_staff', 'is_superuser', 'is_active', 'date_joined')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    ordering = ('-date_joined',)
    list_per_page = 25
    actions = ['activate_users', 'deactivate_users']

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_appt_count=Count('appointment'))

    def full_name(self, obj):
        name = f"{obj.first_name} {obj.last_name}".strip()
        return name or "—"
    full_name.short_description = 'Full Name'

    def appointment_count(self, obj):
        return format_html(
            '<span class="admin-badge admin-badge-blue">{} bookings</span>',
            obj._appt_count,
        )
    appointment_count.short_description = 'Appointments'
    appointment_count.admin_order_field = '_appt_count'

    def staff_badge(self, obj):
        if obj.is_staff:
            return format_html('<span class="admin-badge {}">{}</span>', 'admin-badge-paid', 'Staff')
        return format_html('<span class="admin-badge {}">{}</span>', 'admin-badge-neutral', 'Client')
    staff_badge.short_description = 'Role'

    def active_badge(self, obj):
        if obj.is_active:
            return format_html('<span class="admin-badge {}">{}</span>', 'admin-badge-free', 'Active')
        return format_html('<span class="admin-badge {}">{}</span>', 'admin-badge-rejected', 'Inactive')
    active_badge.short_description = 'Account'

    @admin.action(description="Activate selected users")
    def activate_users(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f"{updated} user(s) activated.", messages.SUCCESS)

    @admin.action(description="Deactivate selected users")
    def deactivate_users(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f"{updated} user(s) deactivated.", messages.WARNING)


class TimetableDateFilter(admin.SimpleListFilter):
    title = 'Schedule Window'
    parameter_name = 'window'

    def lookups(self, request, model_admin):
        return (
            ('today', 'Today'),
            ('tomorrow', 'Tomorrow'),
            ('upcoming', 'Upcoming'),
            ('past', 'Past'),
        )

    def queryset(self, request, queryset):
        today = timezone.localdate()
        tomorrow = today + timedelta(days=1)
        if self.value() == 'today':
            return queryset.filter(date=today)
        if self.value() == 'tomorrow':
            return queryset.filter(date=tomorrow)
        if self.value() == 'upcoming':
            return queryset.filter(date__gte=today)
        if self.value() == 'past':
            return queryset.filter(date__lt=today)
        return queryset


@admin.register(Timetable)
class TimetableAdmin(admin.ModelAdmin):
    form = TimetableForm

    list_display = (
        'activity',
        'date',
        'time_window',
        'duration_display',
        'status_badge',
    )
    list_filter = (TimetableDateFilter, 'status', 'date')
    search_fields = ('activity', 'description')
    date_hierarchy = 'date'
    ordering = ('-date', 'start_time')
    list_per_page = 25
    actions = ['mark_as_free', 'mark_as_busy', 'duplicate_for_tomorrow', 'export_timetable_csv']

    fieldsets = (
        ('Schedule Details', {
            'fields': ('activity', 'date', 'start_time', 'end_time', 'status')
        }),
        ('Additional Notes', {
            'fields': ('description',),
            'classes': ('collapse',),
        }),
    )

    def time_window(self, obj):
        return f"{obj.start_time.strftime('%I:%M %p')} – {obj.end_time.strftime('%I:%M %p')}"
    time_window.short_description = 'Time Slot'
    time_window.admin_order_field = 'start_time'

    def duration_display(self, obj):
        start_dt = datetime.combine(obj.date, obj.start_time)
        end_dt = datetime.combine(obj.date, obj.end_time)
        mins = int((end_dt - start_dt).total_seconds() // 60)
        if mins <= 0:
            return "—"
        hours, rem = divmod(mins, 60)
        if hours and rem:
            return f"{hours}h {rem}m"
        if hours:
            return f"{hours}h"
        return f"{rem}m"
    duration_display.short_description = 'Duration'

    def status_badge(self, obj):
        if obj.status == 'Free':
            return format_html('<span class="admin-badge {}">{}</span>', 'admin-badge-free', 'Free')
        return format_html('<span class="admin-badge {}">{}</span>', 'admin-badge-busy', 'Busy')
    status_badge.short_description = 'Status'

    @admin.action(description="Mark selected slots as Free")
    def mark_as_free(self, request, queryset):
        updated = queryset.update(status='Free')
        self.message_user(request, f"{updated} slot(s) marked as Free.", messages.SUCCESS)

    @admin.action(description="Mark selected slots as Busy")
    def mark_as_busy(self, request, queryset):
        updated = queryset.update(status='Busy')
        self.message_user(request, f"{updated} slot(s) marked as Busy.", messages.INFO)

    @admin.action(description="Duplicate selected slots for tomorrow")
    def duplicate_for_tomorrow(self, request, queryset):
        created = 0
        for slot in queryset:
            Timetable.objects.create(
                activity=slot.activity,
                date=slot.date + timedelta(days=1),
                start_time=slot.start_time,
                end_time=slot.end_time,
                status=slot.status,
                description=slot.description,
            )
            created += 1
        self.message_user(request, f"Duplicated {created} slot(s) for the next day.", messages.SUCCESS)

    @admin.action(description="Export selected slots to CSV")
    def export_timetable_csv(self, request, queryset):
        rows = [
            [s.activity, s.date, s.start_time, s.end_time, s.status, s.description]
            for s in queryset
        ]
        return export_queryset_to_csv(
            'timetable_export',
            ['Activity', 'Date', 'Start Time', 'End Time', 'Status', 'Description'],
            rows,
        )


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = (
        'user_display',
        'date',
        'time_window',
        'type_badge',
        'fee_display',
        'payment_badge',
        'status_badge',
        'created_at',
    )
    list_filter = ('status', 'is_paid', 'payment_status', 'date')
    search_fields = ('user__username', 'user__email', 'reason')
    date_hierarchy = 'date'
    ordering = ('-date', 'start_time')
    list_per_page = 25
    readonly_fields = ('created_at',)
    actions = [
        'approve_appointments',
        'reject_appointments',
        'mark_as_pending',
        'mark_as_paid',
        'export_appointments_csv',
    ]

    fieldsets = (
        ('Appointment Info', {
            'fields': ('user', 'date', 'start_time', 'end_time', 'reason', 'status')
        }),
        ('Payment & Priority', {
            'fields': ('is_paid', 'fee_amount', 'payment_status', 'created_at')
        }),
    )

    def user_display(self, obj):
        email = obj.user.email or 'No email'
        return format_html(
            '<strong>{}</strong><br><small style="color:#64748b;">{}</small>',
            obj.user.username,
            email,
        )
    user_display.short_description = 'Client'
    user_display.admin_order_field = 'user__username'

    def time_window(self, obj):
        return f"{obj.start_time.strftime('%I:%M %p')} – {obj.end_time.strftime('%I:%M %p')}"
    time_window.short_description = 'Time'
    time_window.admin_order_field = 'start_time'

    def type_badge(self, obj):
        if obj.is_paid:
            return format_html('<span class="admin-badge {}">{}</span>', 'admin-badge-paid', 'Paid Priority')
        return format_html('<span class="admin-badge {}">{}</span>', 'admin-badge-free', 'Free')
    type_badge.short_description = 'Type'

    def fee_display(self, obj):
        if obj.fee_amount and obj.fee_amount > 0:
            return format_html('<strong>Rs. {}</strong>', f"{obj.fee_amount:,.0f}")
        return format_html('<span style="color:#94a3b8;">{}</span>', 'Rs. 0')
    fee_display.short_description = 'Fee'
    fee_display.admin_order_field = 'fee_amount'

    def payment_badge(self, obj):
        colors = {
            'Paid': 'admin-badge-free',
            'Pending Payment': 'admin-badge-pending',
            'Not Required': 'admin-badge-neutral',
        }
        cls = colors.get(obj.payment_status, 'admin-badge-neutral')
        return format_html('<span class="admin-badge {}">{}</span>', cls, obj.payment_status)
    payment_badge.short_description = 'Payment'

    def status_badge(self, obj):
        colors = {
            'Approved': 'admin-badge-free',
            'Rejected': 'admin-badge-rejected',
            'Pending': 'admin-badge-pending',
        }
        cls = colors.get(obj.status, 'admin-badge-pending')
        return format_html('<span class="admin-badge {}">{}</span>', cls, obj.status)
    status_badge.short_description = 'Status'

    @admin.action(description="Approve selected appointments")
    def approve_appointments(self, request, queryset):
        updated = queryset.update(status='Approved')
        self.message_user(request, f"{updated} appointment(s) approved.", messages.SUCCESS)

    @admin.action(description="Reject selected appointments")
    def reject_appointments(self, request, queryset):
        updated = queryset.update(status='Rejected')
        self.message_user(request, f"{updated} appointment(s) rejected.", messages.WARNING)

    @admin.action(description="Reset selected to Pending")
    def mark_as_pending(self, request, queryset):
        updated = queryset.update(status='Pending')
        self.message_user(request, f"{updated} appointment(s) set to Pending.", messages.INFO)

    @admin.action(description="Mark selected as Paid")
    def mark_as_paid(self, request, queryset):
        updated = queryset.update(is_paid=True, payment_status='Paid')
        self.message_user(request, f"{updated} appointment(s) marked as Paid.", messages.SUCCESS)

    @admin.action(description="Export selected appointments to CSV")
    def export_appointments_csv(self, request, queryset):
        rows = [
            [
                a.user.username,
                a.user.email,
                a.date,
                a.start_time,
                a.end_time,
                'Paid' if a.is_paid else 'Free',
                a.fee_amount,
                a.payment_status,
                a.status,
                a.reason,
            ]
            for a in queryset.select_related('user')
        ]
        return export_queryset_to_csv(
            'appointments_export',
            ['Username', 'Email', 'Date', 'Start', 'End', 'Type', 'Fee', 'Payment Status', 'Status', 'Reason'],
            rows,
        )
