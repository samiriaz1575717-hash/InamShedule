from django import forms
from datetime import time
from .models import Timetable


TIME_CHOICES = [
    (
        f'{hour:02d}:{minute:02d}',
        time(hour, minute).strftime('%I:%M %p')
    )
    for hour in range(24)
    for minute in (0, 30)
]


class TimetableForm(forms.ModelForm):

    start_time = forms.TimeField(
        widget=forms.Select(choices=TIME_CHOICES)
    )

    end_time = forms.TimeField(
        widget=forms.Select(choices=TIME_CHOICES)
    )

    class Meta:
        model = Timetable
        fields = '__all__'
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            if self.instance.start_time:
                self.initial['start_time'] = self.instance.start_time.strftime('%H:%M')
            if self.instance.end_time:
                self.initial['end_time'] = self.instance.end_time.strftime('%H:%M')

    def clean(self):
        cleaned_data = super().clean()

        start = cleaned_data.get('start_time')
        end = cleaned_data.get('end_time')

        if start and end and start >= end:
            raise forms.ValidationError(
                "End time must be later than start time."
            )

        return cleaned_data