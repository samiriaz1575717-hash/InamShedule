from django.contrib import admin
from django.contrib.auth.models import Group, User
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html
from .models import Timetable, Appointment
from .forms import TimetableForm


admin.site.site_header = "Inam Schedule Admin"
admin.site.site_title = "Inam Admin"
admin.site.index_title = "Daily Timetable & Appointment Management"

# Remove Groups from Admin
admin.site.unregister(Group)

# Customize Users in Admin
admin.site.unregister(User)


@admin.register(User)
class CustomUserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff', 'date_joined')
    list_filter = ('is_staff', 'is_active')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    ordering = ('-date_joined',)


@admin.register(Timetable)
class TimetableAdmin(admin.ModelAdmin):
    form = TimetableForm

    list_display = (
        'activity',
        'date',
        'start_time',
        'end_time',
        'status_badge',
    )

    list_filter = ('date', 'status')
    search_fields = ('activity', 'description')
    ordering = ('-date', 'start_time')
    actions = ['mark_as_free', 'mark_as_busy']

    fieldsets = (
        ('Schedule Details', {
            'fields': ('activity', 'date', 'start_time', 'end_time', 'status')
        }),
        ('Additional Notes', {
            'fields': ('description',),
            'classes': ('collapse',),
        }),
    )

    def status_badge(self, obj):
        if obj.status == 'Free':
            return format_html('<span class="admin-badge {}">{}</span>', 'admin-badge-free', 'Free')
        return format_html('<span class="admin-badge {}">{}</span>', 'admin-badge-busy', 'Busy')
    status_badge.short_description = 'Status'

    @admin.action(description="Mark selected slots as Free")
    def mark_as_free(self, request, queryset):
        queryset.update(status='Free')

    @admin.action(description="Mark selected slots as Busy")
    def mark_as_busy(self, request, queryset):
        queryset.update(status='Busy')

    class Media:
        css = {
            'all': ('admin/css/custom_admin.css',)
        }


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'date',
        'start_time',
        'end_time',
        'type_badge',
        'fee_amount',
        'payment_status',
        'status_badge',
    )

    list_filter = ('date', 'status', 'is_paid', 'payment_status')
    search_fields = ('user__username', 'reason')
    ordering = ('-date', 'start_time')
    readonly_fields = ('created_at',)
    actions = ['approve_appointments', 'reject_appointments', 'mark_as_paid']

    fieldsets = (
        ('Appointment Info', {
            'fields': ('user', 'date', 'start_time', 'end_time', 'reason', 'status')
        }),
        ('Payment & Priority', {
            'fields': ('is_paid', 'fee_amount', 'payment_status', 'created_at')
        }),
    )

    def type_badge(self, obj):
        if obj.is_paid:
            return format_html('<span class="admin-badge {}">{}</span>', 'admin-badge-paid', 'Paid Priority')
        return format_html('<span class="admin-badge {}">{}</span>', 'admin-badge-free', 'Free')
    type_badge.short_description = 'Type'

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
        queryset.update(status='Approved')

    @admin.action(description="Reject selected appointments")
    def reject_appointments(self, request, queryset):
        queryset.update(status='Rejected')

    @admin.action(description="Mark selected as Paid")
    def mark_as_paid(self, request, queryset):
        queryset.update(is_paid=True, payment_status='Paid')

    class Media:
        css = {
            'all': ('admin/css/custom_admin.css',)
        }
