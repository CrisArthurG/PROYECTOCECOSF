from django.shortcuts import render, redirect 
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth import update_session_auth_hash
from django.contrib import messages
from django.core.mail import send_mail
from django.contrib.auth.models import User
from django.urls import reverse
from django.http import HttpResponse
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from django_apscheduler.jobstores import DjangoJobStore
from django.conf import settings
from django.core.management import call_command
from datetime import date
import random 
import string
import pytz
from datetime import datetime
from .models import Examen
from .forms import PacienteRegistroForm
from .forms import PerfilForm
from .models import Usuario, Paciente, HoraDisponible , Cita
from .forms import TomaHoraForm, PerfilForm, VerificationForm
from .models import Usuario  
from django.http import JsonResponse
from django.core.exceptions import ObjectDoesNotExist
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import HoraDisponible, Medico
from .forms import AgregarHoraForm
from .models import Medico, HoraDisponible
from django.shortcuts import render, get_object_or_404, redirect


def home(request): 
    return render(request, 'templatesApps/home.html')

def QuienesSomos(request): 
    return render(request, 'templatesApps/quienes_somos.html')

def nuestros_medicos(request): 
    return render(request, 'templatesApps/nuestros_medicos.html')



def IniciarSesion(request):
    if request.user.is_authenticated: 
        return redirect('home')
    
    if request.method == 'POST':
        rut = request.POST['rut']
        password = request.POST['password']
        usuario = authenticate(request, RUT=rut, password=password)
        if usuario is not None:
            login(request, usuario)
            return redirect('home')
        else:
            messages.error(request, "RUT o contraseña incorrectos.")
            return redirect('iniciar_sesion')
    return render(request, 'templatesApps/iniciar_sesion.html')

def CerrarSesion(request):
    logout(request)
    return redirect('home')



def verificacion(request):
    if request.method == 'POST':
        # Limpiar mensajes
        storage = messages.get_messages(request)
        storage.used = True

        # Verificar si es el botón de reenvío del código
        if 'resend_code' in request.POST:
            email = request.session.get('pending_registration', {}).get('email')
            if email:
                code = registration_manager.generate_verification_code()
                registration_manager.store_verification_code(email, code)
                send_mail(
                    'Verificación de cuenta - Cecosf Atacama',
                    f'Tu código de verificación es: {code}',
                    'noreply@cecosf.cl',
                    [email],
                    fail_silently=False,
                )
                messages.info(request, "Se ha enviado un nuevo código de verificación a tu correo.")
                request.session['show_verification_message'] = False
                return redirect('verificacion')

        # Lógica para verificar el código
        verification_code = request.POST.get('verification_code')
        email = request.session.get('pending_registration', {}).get('email')

        if registration_manager.verify_code(email, verification_code):
            # Procesar el registro pendiente
            form_data = request.session.get('pending_registration')
            if form_data:
                form = PacienteRegistroForm(form_data)
                if form.is_valid():
                    usuario = form.save()
                    usuario.is_active = True
                    usuario.save()
                    if 'pending_registration' in request.session:
                        del request.session['pending_registration']
                    messages.success(request, "¡Registro completado exitosamente!")
                    return redirect(f"{reverse('iniciar_sesion')}?registro_exitoso=true")  # Redirigir con parámetro
        else:
            messages.error(request, "Código de verificación incorrecto.")
    
    show_verification_message = request.session.get('show_verification_message', True)
    request.session['show_verification_message'] = True

    return render(request, 'templatesApps/verificacion.html', {
        'email': request.session.get('pending_registration', {}).get('email'),
        'show_verification_message': show_verification_message
    })



class RegistrationManager:
    def __init__(self):
        self.verification_codes = {}

    def generate_verification_code(self):
        return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

    def store_verification_code(self, email, code):
        self.verification_codes[email] = code

    def verify_code(self, email, code):
        stored_code = self.verification_codes.get(email)
        if stored_code and stored_code == code:
            del self.verification_codes[email]
            return True
        return False

registration_manager = RegistrationManager()

def Registro(request):
    if request.method == 'POST':
        form = PacienteRegistroForm(request.POST)
        verification_code = request.POST.get('verification_code')
        
        if verification_code:
            email = form.data.get('email')
            if registration_manager.verify_code(email, verification_code):
                if form.is_valid():
                    usuario = form.save()
                    messages.success(request, "¡Registro completado exitosamente!")
                    return redirect('iniciar_sesion')
                else:
                    messages.error(request, "Por favor, corrija los errores en el formulario.")
                    return redirect('registro')
            else:
                messages.error(request, "Código de verificación incorrecto.")
                return redirect('verificacion')
        
        elif form.is_valid():
            # Generar y enviar código de verificación
            email = form.cleaned_data['email']
            code = registration_manager.generate_verification_code()
            registration_manager.store_verification_code(email, code)
            
            # Enviar email
            send_mail(
                'Verificación de cuenta - Cecosf Atacama',
                f'Tu código de verificación es: {code}',
                'noreply@cecosf.cl',
                [email],
                fail_silently=False,
            )
            
            # Guardar form en sesión y mostrar página de verificación
            request.session['pending_registration'] = {
                'RUT': form.cleaned_data['RUT'],
                'nombre_completo': form.cleaned_data['nombre_completo'],
                'fecha_nacimiento': form.cleaned_data['fecha_nacimiento'].isoformat(),
                'email': email,
                'password': form.cleaned_data['password'],  # Guardar contraseña
                'confirm_password': form.cleaned_data['confirm_password']  # Guardar confirmación de contraseña
            }
            messages.info(request, "Por favor, introduce el código de verificación enviado a tu correo.")
            return redirect('verificacion')  # Redirigir a la página de verificación
    else:
        form = PacienteRegistroForm()
    
    return render(request, 'templatesApps/registro.html', {'form': form})


@login_required
def perfil(request):
    usuario = Usuario.objects.get(RUT=request.user.RUT)
    # Inicializar variables relacionadas con el paciente
    paciente = None
    tiene_hijo_menor_tres = False
    es_adulto_mayor = False

    if usuario.rol == 'PACIENTE':
        paciente = Paciente.objects.get(usuario=usuario)
        tiene_hijo_menor_tres = paciente.tiene_hijo_menor_tres()
        es_adulto_mayor = paciente.es_adulto_mayor()

    if request.method == 'POST':
        email_original = usuario.email
        form = PerfilForm(request.POST, instance=usuario)

        if form.is_valid():
            # Manejo del cambio de correo electrónico
            new_email = form.cleaned_data.get('email')
            if new_email and new_email != email_original:
                # Guardar datos en la sesión para la verificación
                request.session['original_email'] = email_original
                request.session['new_email'] = new_email
                request.session['pending_changes'] = {'email': new_email}

                # Restablecer el email original hasta completar la verificación
                usuario.email = email_original
                usuario.generate_verification_code()
                send_mail(
                    'Código de verificación',
                    f'Tu código de verificación es {usuario.verification_code}',
                    'noreply@tuapp.com',
                    [new_email],
                    fail_silently=False,
                )

                messages.info(request, "Se ha enviado un código de verificación al nuevo correo.")
                return render(request, 'templatesApps/perfil.html', {
                    'form': PerfilForm(instance=usuario),
                    'verification_form': VerificationForm(),
                    'show_modal': True,
                    'paciente': paciente,
                    'tiene_hijo_menor_tres': tiene_hijo_menor_tres,
                    'es_adulto_mayor': es_adulto_mayor
                })

            # Manejo del cambio de contraseña
            password_actual = form.cleaned_data.get('password_actual')
            new_password = form.cleaned_data.get('password_new')
            if password_actual and new_password:
                if usuario.check_password(password_actual):
                    usuario.set_password(new_password)
                    update_session_auth_hash(request, usuario)
                else:
                    messages.error(request, "La contraseña actual es incorrecta.")
                    return redirect('perfil')

            # Guardar cambios en el perfil
            form.save()
            messages.success(request, "Perfil actualizado con éxito.")
            return redirect('perfil')

    else:
        form = PerfilForm(instance=usuario)

    return render(request, 'templatesApps/perfil.html', {
        'form': form,
        'verification_form': VerificationForm(),
        'show_modal': 'new_email' in request.session,  # Mostrar el modal si hay un email pendiente
        'paciente': paciente,
        'tiene_hijo_menor_tres': tiene_hijo_menor_tres,
        'es_adulto_mayor': es_adulto_mayor
    })


@login_required
@require_POST
def cancel_verification(request):
    usuario = Usuario.objects.get(RUT=request.user.RUT)
    
    # Restaurar el email original si existe
    if 'original_email' in request.session:
        usuario.email = request.session['original_email']
        usuario.save()
        del request.session['original_email']
    
    # Limpiar cualquier dato relacionado con la verificación pendiente
    request.session.pop('new_email', None)
    request.session.pop('pending_changes', None)
    request.session.modified = True

    # Devuelve una respuesta HTTP exitosa
    return HttpResponse(status=200)


def ContrasenaOlvidada(request):
    if request.method == 'POST':
        correo_electronico = request.POST['correo_electronico']
        try:
            usuario = Usuario.objects.get(email=correo_electronico)  
            nueva_contraseña = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
            usuario.set_password(nueva_contraseña)
            usuario.save()
            send_mail(
                'Recuperación de Contraseña',
                f'Su nueva contraseña es: {nueva_contraseña}',
                'no-reply@cecosfatacama.cl',
                [correo_electronico],
                fail_silently=False,
            )
            return redirect('iniciar_sesion')
        except Usuario.DoesNotExist:  
            pass
    return render(request, 'templatesApps/olvidada.html')


def lista_examenes(request):
    rut = request.GET.get('rut', '')  # Obtener el RUT desde la búsqueda
    examenes = Examen.objects.filter(rut=rut) if rut else Examen.objects.all()
    return render(request, 'templatesApps/examenes.html', {'examenes': examenes})



@login_required
def verify_email(request):
    if request.method == 'POST':
        usuario = Usuario.objects.get(RUT=request.user.RUT)
        form = VerificationForm(request.POST)
        
        if form.is_valid():
            code = form.cleaned_data.get('code')
            
            if usuario.verification_code == code and usuario.is_code_valid():
                pending_changes = request.session.get('pending_changes', {})
                new_email = pending_changes.get('email')
                
                if new_email:
                    # Actualizar el email
                    usuario.email = new_email
                    usuario.verification_code = ''
                    usuario.save()
                    
                    # Limpiar datos de sesión
                    if 'original_email' in request.session:
                        del request.session['original_email']
                    if 'new_email' in request.session:
                        del request.session['new_email']
                    if 'pending_changes' in request.session:
                        del request.session['pending_changes']
                    request.session.modified = True
                    
                    messages.success(request, "Correo actualizado con éxito.")
                else:
                    messages.error(request, "No hay cambios pendientes de verificación.")
            else:
                messages.error(request, "El código de verificación es incorrecto o ha expirado.")
        
    return redirect('perfil')

@login_required
def resend_code(request):
    usuario = Usuario.objects.get(RUT=request.user.RUT)
    usuario.generate_verification_code()
    send_mail(
        'Nuevo código de verificación',
        f'Tu nuevo código es {usuario.verification_code}',
        'noreply@tuapp.com',
        [request.session.get('new_email')],
        fail_silently=False,
    )
    messages.info(request, "Se ha enviado un nuevo código de verificación.")
    return redirect('perfil')



@login_required
@require_POST
@csrf_exempt
def toggle_reminder(request, tipo):
    if request.method == 'POST' and request.user.is_authenticated:
        estado = request.POST.get('estado') == 'true'
        paciente = Paciente.objects.get(usuario=request.user)
        email_mensaje = ""
        link_cancelar = request.build_absolute_uri(reverse('cancel_reminder', args=[tipo]))

        if tipo == 'leche':
            if not paciente.tiene_hijo_menor_tres():
                return JsonResponse({'error': 'No puedes activar este recordatorio. Debes tener un hijo menor de 3 años.'})
            paciente.recordatorio_leche = estado
            email_mensaje = f"El recordatorio de leche ha sido {'activado' if estado else 'desactivado'}. Recibirás un recordatorio cada 14 días a este mismo correo. Si no deseas recibir más recordatorios, puedes cancelar el recordatorio mediante este enlace: {link_cancelar}"
        elif tipo == 'comida':
            if not paciente.es_adulto_mayor():
                return JsonResponse({'error': 'No puedes activar este recordatorio. Debes ser mayor de 70 años.'})
            paciente.recordatorio_comida = estado
            email_mensaje = f"El recordatorio de comida ha sido {'activado' if estado else 'desactivado'}. Recibirás un recordatorio cada 14 días a este mismo correo. Si no deseas recibir más recordatorios, puedes cancelar el recordatorio mediante este enlace: {link_cancelar}"
        else:
            return JsonResponse({'error': 'Tipo de recordatorio no válido.'})

        paciente.save()

        if estado:
            send_mail(
                'Recordatorio activado',
                email_mensaje,
                'noreply@tuapp.com',
                [paciente.usuario.email],
                fail_silently=False,
            )

        return JsonResponse({'success': True})
    return JsonResponse({'error': 'Solicitud no válida.'})

@login_required
def cancel_reminder(request, tipo):
    paciente = request.user.paciente  

    if tipo == 'leche':
        paciente.recordatorio_leche = False
    elif tipo == 'comida':
        paciente.recordatorio_comida = False
    else:
        return JsonResponse({'error': 'Tipo de recordatorio no válido.'})

    paciente.save()

    messages.info(request, f"El recordatorio de {tipo} ha sido cancelado.")
    return redirect('perfil')


def enviar_recordatorios():
    """
    Función para ser ejecutada por un cronjob cada 14 días a las 6:00 AM hora de Chile
    """
    chile_tz = pytz.timezone('America/Santiago')
    hora_actual = datetime.now(chile_tz)
    
    # Recordatorios de leche
    pacientes_leche = Paciente.objects.filter(
        recordatorio_leche=True
    ).select_related('usuario')
    
    for paciente in pacientes_leche:
        if paciente.tiene_hijo_menor_tres():
            cancelar_link = reverse('cancel_reminder', args=['leche'])
            send_mail(
                'Recordatorio de recogida de leche',
                'Recuerde que debe ir a buscar su leche en la siguiente dirección: '
                'Segunda Avenida 1462, 8920260 San Miguel, Región Metropolitana'
                '\n\nSi no deseas recibir más recordatorios, puedes cancelar el recordatorio mediante este enlace: ' + cancelar_link,
                'noreply@cecosf.cl',
                [paciente.usuario.email],
                fail_silently=False,
            )
    
    # Recordatorios de comida
    pacientes_comida = Paciente.objects.filter(
        recordatorio_comida=True
    ).select_related('usuario')
    
    for paciente in pacientes_comida:
        if paciente.es_adulto_mayor():
            cancelar_link = reverse('cancel_reminder', args=['comida'])
            send_mail(
                'Recordatorio de recogida de comida',
                'Recuerde que debe ir a buscar su comida en la siguiente dirección: '
                'Segunda Avenida 1462, 8920260 San Miguel, Región Metropolitana'
                '\n\nSi no deseas recibir más recordatorios, puedes cancelar el recordatorio mediante este enlace: ' + cancelar_link,
                'noreply@tuapp.com',
                [paciente.usuario.email],
                fail_silently=False,
            )


#####################################################################################


@login_required
def tomar_hora(request):
    if request.method == 'POST':
        form = TomaHoraForm(request.POST)
        if form.is_valid():
            try:
                # Obtener al paciente asociado al usuario logueado
                paciente = Paciente.objects.get(usuario=request.user)
            except ObjectDoesNotExist:
                messages.error(request, "No se encuentra un paciente asociado a tu cuenta.")
                return redirect('home')

            # Obtener la hora seleccionada desde el formulario
            hora_disponible = form.cleaned_data['hora']

            # Verificar si la hora seleccionada está disponible
            if not hora_disponible.disponible:
                messages.error(request, "La hora seleccionada ya no está disponible.")
                return redirect('tomar_hora')

            # Verificar si ya existe una cita para esa hora
            if Cita.objects.filter(hora_disponible=hora_disponible).exists():
                messages.error(request, "Ya existe una cita agendada para esta hora.")
                return redirect('tomar_hora')

            # Crear la cita
            cita = Cita.objects.create(
                paciente=paciente,
                medico=form.cleaned_data['medico'],
                fecha=hora_disponible.fecha,
                hora=hora_disponible.hora,
                hora_disponible=hora_disponible  # Relación con la hora disponible
            )
            
            # Marcar la hora como no disponible
            hora_disponible.disponible = False
            hora_disponible.save()

            # Mensaje de éxito
            messages.success(request, f"Cita agendada exitosamente para el {hora_disponible.fecha} a las {hora_disponible.hora}.")
           
    else:
        form = TomaHoraForm()

    return render(request, 'templatesApps/tomar_hora.html', {'form': form})

def obtener_horas_disponibles(request):
    medico_id = request.GET.get('medico_id')
    horas = HoraDisponible.objects.filter(medico_id=medico_id, disponible=True).values('id', 'fecha', 'hora')
    return JsonResponse({'horas': list(horas)})

def start():
    scheduler = BackgroundScheduler(timezone=settings.TIME_ZONE)
    scheduler.add_jobstore(DjangoJobStore(), "default")
    
    # Programa el envío de recordatorios cada 14 días a las 6:00 AM hora de Chile
    scheduler.add_job(
        'CMApps.views.enviar_recordatorios',  # Ruta a tu función
        trigger=CronTrigger(
            hour=6,
            minute=0,
            day='*/14',
            timezone=pytz.timezone('America/Santiago')
        ),
        id='enviar_recordatorios',
        max_instances=1,
        replace_existing=True,
    )
    
    scheduler.start()

@login_required
def ver_horas_medico(request):
    # Suponemos que el médico está logueado
    medico = Medico.objects.get(usuario=request.user)
    
    # Obtener todas las horas disponibles del médico
    horas_disponibles = HoraDisponible.objects.filter(medico=medico)
    
    # Obtener las citas agendadas
    citas_agendadas = Cita.objects.filter(medico=medico)

    # Crear un conjunto de horas ocupadas para un acceso rápido
    horas_ocupadas = set(citas_agendadas.values_list('hora_disponible', flat=True))
    
    return render(request, 'templatesApps/horas_disponibles.html', {
        'horas_disponibles': horas_disponibles,
        'horas_ocupadas': horas_ocupadas,
    })

@login_required
def eliminar_hora(request, hora_id):
    if request.method == 'POST' and request.user.rol == 'MEDICO':
        hora = get_object_or_404(HoraDisponible, id=hora_id, medico__usuario=request.user)
        hora.delete()
        return redirect('horas_disponibles')
    return JsonResponse({'success': False}, status=403)

@login_required
def agregar_hora_disponible(request):
    if request.user.rol != 'MEDICO':
        messages.error(request, "No tienes permiso para acceder a esta página.")
        return redirect('inicio')  # Redirige a una página de inicio o de error

    medico = Medico.objects.get(usuario=request.user)
    
    if request.method == 'POST':
        form = AgregarHoraForm(request.POST)
        if form.is_valid():
            hora_disponible = form.save(commit=False)
            hora_disponible.medico = medico
            hora_disponible.disponible = True  # La hora empieza como disponible
            hora_disponible.save()
            messages.success(request, "Hora disponible agregada con éxito.")
            return redirect('agregar_hora')  # Recargar la página
    else:
        form = AgregarHoraForm()

    horas_disponibles = HoraDisponible.objects.filter(medico=medico, disponible=True)
    return render(request, 'templatesApps/agregar_hora.html', {'form': form, 'horas_disponibles': horas_disponibles})


