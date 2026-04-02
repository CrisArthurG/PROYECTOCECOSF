from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserChangeForm
from .models import Usuario, Paciente, Medico, HoraDisponible, Cita
from .models import HoraDisponible

class AgregarHoraForm(forms.ModelForm):
    class Meta:
        model = HoraDisponible
        fields = ['fecha', 'hora']
        labels = {
            'fecha': 'Fecha de disponibilidad',
            'hora': 'Hora de disponibilidad',
        }
        widgets = {
            'fecha': forms.DateInput(attrs={'type': 'date'}),
            'hora': forms.TimeInput(attrs={'type': 'time'}),
        }

class PacienteRegistroForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput, label='Contraseña')
    confirm_password = forms.CharField(widget=forms.PasswordInput, label='Confirmar Contraseña')

    class Meta:
        model = Usuario
        fields = ['RUT', 'nombre_completo', 'fecha_nacimiento', 'email', 'password', 'confirm_password']

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password != confirm_password:
            raise forms.ValidationError("Las contraseñas no coinciden")

    def clean_RUT(self):
        rut = self.cleaned_data.get('RUT')
        if Usuario.objects.filter(RUT=rut).exists():
            raise forms.ValidationError("Este RUT ya está registrado")
        # Aquí puedes agregar validación del formato RUT
        return rut

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if Usuario.objects.filter(email=email).exists():
            raise forms.ValidationError("Este correo electrónico ya está registrado")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.rol = 'PACIENTE'
        user.set_password(self.cleaned_data["password"])  # Guardar la contraseña correctamente
        if commit:
            user.save()
            # Crear el perfil de Paciente asociado
            Paciente.objects.create(usuario=user)
        return user
    
class PerfilForm(forms.ModelForm):
    password_actual = forms.CharField(
        label="Contraseña actual",
        widget=forms.PasswordInput,
        required=False
    )
    password_new = forms.CharField(
        label="Contraseña nueva",
        widget=forms.PasswordInput,
        required=False
    )
    
    class Meta:
        model = Usuario
        fields = ['RUT', 'nombre_completo', 'email']
    
    def __init__(self, *args, **kwargs):
        super(PerfilForm, self).__init__(*args, **kwargs)
        self.fields['RUT'].widget.attrs['readonly'] = True
        self.fields['nombre_completo'].widget.attrs['readonly'] = True
        
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email != self.instance.email:
            self.requires_verification = True
        return email
        
    def clean_password_actual(self):
        if not self.cleaned_data.get('password_actual') and self.cleaned_data.get('password_new'):
            raise forms.ValidationError("La contraseña actual es obligatoria para cambiarla.")
        return self.cleaned_data.get('password_actual')

class VerificationForm(forms.Form):
    code = forms.CharField(label='Código de verificación', max_length=6)

#####################################################################################

class TomaHoraForm(forms.Form):
    medico = forms.ModelChoiceField(queryset=Medico.objects.all(), required=True)
    hora = forms.ModelChoiceField(queryset=HoraDisponible.objects.filter(disponible=True), required=True)
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if 'medico' in self.data:
            try:
                medico_id = int(self.data.get('medico'))
                self.fields['hora'].queryset = HoraDisponible.objects.filter(medico_id=medico_id, disponible=True)
            except (ValueError, TypeError):
                pass
        else:
            self.fields['hora'].queryset = HoraDisponible.objects.none()

