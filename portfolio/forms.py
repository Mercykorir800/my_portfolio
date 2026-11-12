from django import forms
from django.utils import timezone

from .models import Appointment


class AppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = [
            'full_name',
            'phone_number',
            'hairstyle',
            'appointment_date',
            'appointment_time',
            'message',
        ]
        widgets = {
            'full_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Your full name',
                'autocomplete': 'name',
            }),
            'phone_number': forms.TelInput(attrs={
                'class': 'form-control',
                'placeholder': 'Your phone number',
                'autocomplete': 'tel',
            }),
            'hairstyle': forms.Select(attrs={'class': 'form-select'}),
            'appointment_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
            }),
            'appointment_time': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time',
            }),
            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Anything you would like me to know?',
                'rows': 4,
            }),
        }

    def clean_appointment_date(self):
        appointment_date = self.cleaned_data['appointment_date']
        if appointment_date < timezone.localdate():
            raise forms.ValidationError('Please choose today or a future date.')
        return appointment_date
