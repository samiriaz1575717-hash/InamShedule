from decimal import Decimal
from datetime import datetime, timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils import timezone
from .models import Timetable, Appointment

BUSY_APPOINTMENT_FEE = Decimal('1500.00')


def register(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = UserCreationForm()

    return render(request, 'register.html', {'form': form})


@login_required
def home(request):
    today = timezone.localdate()
    tomorrow = today + timedelta(days=1)
    date_str = request.GET.get('date')
    show_all = request.GET.get('all') == '1'

    selected_date = today
    if date_str:
        try:
            selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            selected_date = today

    if show_all:
        timetable = Timetable.objects.all().order_by('date', 'start_time')
    else:
        timetable = Timetable.objects.filter(date=selected_date).order_by('start_time')

    my_appointments = Appointment.objects.filter(user=request.user).order_by('-date', '-start_time')
    free_count = timetable.filter(status='Free').count()
    busy_count = timetable.filter(status='Busy').count()
    my_count = my_appointments.count()

    return render(request, 'home.html', {
        'timetable': timetable,
        'selected_date': selected_date,
        'today': today,
        'tomorrow': tomorrow,
        'show_all': show_all,
        'my_appointments': my_appointments,
        'busy_fee': BUSY_APPOINTMENT_FEE,
        'free_count': free_count,
        'busy_count': busy_count,
        'my_count': my_count,
    })


def user_logout(request):
    logout(request)
    return redirect('login')


@login_required
def book_appointment(request):
    error = None
    needs_paid_confirmation = False
    today = timezone.localdate()

    prefill = {
        'date': request.GET.get('date', today.strftime('%Y-%m-%d')),
        'start_time': request.GET.get('start', ''),
        'end_time': request.GET.get('end', ''),
        'reason': '',
        'slot_type': request.GET.get('type', 'auto'),
    }

    if request.method == 'POST':
        date_str = request.POST.get('date', '')
        start_time_str = request.POST.get('start_time', '')
        end_time_str = request.POST.get('end_time', '')
        reason = request.POST.get('reason', '').strip()
        confirm_paid = request.POST.get('confirm_paid') == 'on'

        prefill.update({
            'date': date_str,
            'start_time': start_time_str,
            'end_time': end_time_str,
            'reason': reason,
        })

        try:
            date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
            start = datetime.strptime(start_time_str, '%H:%M').time()
            end = datetime.strptime(end_time_str, '%H:%M').time()
        except ValueError:
            error = "Please enter a valid date, start time, and end time."
            return render(request, 'booking.html', {
                'error': error,
                'prefill': prefill,
                'busy_fee': BUSY_APPOINTMENT_FEE,
                'needs_paid_confirmation': needs_paid_confirmation,
            })

        if start >= end:
            error = "End time must be after start time."
        elif not reason:
            error = "Please provide a reason for your appointment."
        else:
            overlapping = Appointment.objects.filter(
                date=date_obj,
                status__in=['Pending', 'Approved'],
                start_time__lt=end,
                end_time__gt=start
            ).exists()

            if overlapping:
                error = "This time slot is already booked by another appointment."
            else:
                busy_slot = Timetable.objects.filter(
                    date=date_obj,
                    status='Busy',
                    start_time__lt=end,
                    end_time__gt=start
                ).exists()

                if not busy_slot:
                    Appointment.objects.create(
                        user=request.user,
                        date=date_obj,
                        start_time=start,
                        end_time=end,
                        reason=reason,
                        is_paid=False,
                        fee_amount=Decimal('0.00'),
                        payment_status='Not Required',
                    )
                    messages.success(request, "Free appointment booked successfully!")
                    return redirect('home')
                else:
                    if confirm_paid:
                        Appointment.objects.create(
                            user=request.user,
                            date=date_obj,
                            start_time=start,
                            end_time=end,
                            reason=reason,
                            is_paid=True,
                            fee_amount=BUSY_APPOINTMENT_FEE,
                            payment_status='Paid',
                        )
                        messages.success(
                            request,
                            f"Paid Priority Appointment booked (Rs. {BUSY_APPOINTMENT_FEE:,.0f})!"
                        )
                        return redirect('home')
                    else:
                        needs_paid_confirmation = True
                        error = (
                            f"Inam is busy during this time. Booking during a busy slot requires "
                            f"a Paid Priority Appointment (Rs. {BUSY_APPOINTMENT_FEE:,.0f}). "
                            f"Check the confirmation box below to proceed."
                        )

    return render(request, 'booking.html', {
        'error': error,
        'prefill': prefill,
        'busy_fee': BUSY_APPOINTMENT_FEE,
        'needs_paid_confirmation': needs_paid_confirmation,
    })


@login_required
@user_passes_test(lambda u: u.is_staff)
def manage_appointments(request):
    appointments = Appointment.objects.all().order_by('-date', 'start_time')
    return render(request, 'manage_appointments.html', {
        'appointments': appointments
    })


@login_required
@user_passes_test(lambda u: u.is_staff)
def update_appointment(request, appointment_id):
    if request.method == 'POST':
        appointment = get_object_or_404(Appointment, id=appointment_id)
        action = request.POST.get('action')
        if action in ['Approved', 'Rejected']:
            appointment.status = action
            appointment.save()
            messages.success(request, f"Appointment #{appointment.id} marked as {action}.")

    return redirect('manage_appointments')
