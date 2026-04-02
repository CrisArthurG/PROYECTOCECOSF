from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
import uuid
from datetime import date
from django.contrib.auth.models import AbstractUser, BaseUserManager



class UsuarioManager(BaseUserManager):
    def create_user(self, RUT, email, fecha_nacimiento, nombre_completo, rol, password=None):
        if not RUT:
            raise ValueError('El usuario debe tener un RUT')
        if not email:
            raise ValueError('El usuario debe tener un correo electrónico')
        
        usuario = self.model(
            RUT=RUT,
            email=self.normalize_email(email),
            fecha_nacimiento=fecha_nacimiento,
            nombre_completo=nombre_completo,
            rol=rol,
        )
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario

    def create_superuser(self, RUT, email, fecha_nacimiento, nombre_completo, rol, password=None):
        usuario = self.create_user(
            RUT,
            email=email,
            fecha_nacimiento=fecha_nacimiento,
            nombre_completo=nombre_completo,
            rol=rol,
            password=password,
        )
        usuario.is_admin = True
        usuario.is_staff = True
        usuario.is_superuser = True
        usuario.save(using=self._db)
        return usuario

class Usuario(AbstractUser):
    RUT = models.CharField(max_length=12, unique=True, primary_key=True)
    email = models.EmailField(unique=True)
    fecha_nacimiento = models.DateField()
    nombre_completo = models.CharField(max_length=100)
    verification_code = models.CharField(max_length=6, blank=True, null=True)
    code_sent_at = models.DateTimeField(null=True, blank=True)
    
    ROLES = (
        ('PACIENTE', 'Paciente'),
        ('MEDICO', 'Médico'),
        ('ASISTENTE', 'Asistente'),
    )
    rol = models.CharField(max_length=10, choices=ROLES)

    def generate_verification_code(self):
        """Generar y guardar un nuevo código de verificación"""
        self.verification_code = str(uuid.uuid4())[:6]  # Código de 6 caracteres
        self.code_sent_at = timezone.now()
        self.save()
    
    def is_code_valid(self):
        """Verificar si el código no ha expirado (válido por 10 minutos)"""
        if self.code_sent_at:
            return (timezone.now() - self.code_sent_at).total_seconds() < 600  # 10 minutos
        return False

    # Deshabilitamos el username por defecto ya que usaremos RUT
    username = None
    USERNAME_FIELD = 'RUT'
    REQUIRED_FIELDS = ['email', 'nombre_completo', 'fecha_nacimiento', 'rol']

    objects = UsuarioManager()

class Medico(models.Model):
    id_medico = models.AutoField(primary_key=True)
    usuario = models.OneToOneField(
        Usuario,
        on_delete=models.CASCADE,
        limit_choices_to={'rol': 'MEDICO'}
    )
    especializacion = models.CharField(max_length=100)
    horas_laborales = models.IntegerField()
    
    def __str__(self):
        return f"Dr. {self.usuario.nombre_completo}"



class Paciente(models.Model):
    id_paciente = models.AutoField(primary_key=True)
    usuario = models.OneToOneField(
        Usuario,
        on_delete=models.CASCADE,
        limit_choices_to={'rol': 'PACIENTE'}
    )
    recordatorio_leche = models.BooleanField(default=False)
    recordatorio_comida = models.BooleanField(default=False)
    tiene_hijo_menor = models.BooleanField(default=False)
    fecha_nacimiento_hijo = models.DateField(null=True, blank=True)

    def __str__(self):
        return self.usuario.nombre_completo

    def tiene_hijo_menor_tres(self):
        if not self.tiene_hijo_menor:
            return False
        if self.fecha_nacimiento_hijo:
            edad = (date.today() - self.fecha_nacimiento_hijo).days / 365.25
            return edad < 3
        return self.tiene_hijo_menor


    def es_adulto_mayor(self):
        try:
            fecha_nacimiento = self.usuario.fecha_nacimiento
            edad = (date.today() - fecha_nacimiento).days / 365.25
            return edad >= 70
        except Exception as e:
            return False

    def clean(self):
        """
        Validaciones adicionales del modelo
        """
        from django.core.exceptions import ValidationError
        
        if self.tiene_hijo_menor and not self.fecha_nacimiento_hijo:
            raise ValidationError({
                'fecha_nacimiento_hijo': 'Debe ingresar la fecha de nacimiento del hijo si marca que tiene un hijo menor'
            })
            
        if self.fecha_nacimiento_hijo and self.fecha_nacimiento_hijo > date.today():
            raise ValidationError({
                'fecha_nacimiento_hijo': 'La fecha de nacimiento del hijo no puede ser futura'
            })

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)
    
class AsistenteMedico(models.Model): 
	id_asistente = models.AutoField(primary_key=True) 
	usuario = models.OneToOneField( 
		Usuario, 
		on_delete=models.CASCADE, 
		limit_choices_to={'rol': 'ASISTENTE'} 
	) 
	def __str__(self): 
		return f"Asistente {self.usuario.nombre_completo}"




class Examen(models.Model):
    rut = models.CharField(max_length=12, primary_key=True)  # Usar como clave primaria
    nombre_examen = models.CharField(max_length=100)
    fecha = models.DateField()
    archivo = models.FileField(upload_to='examenes/')

    def __str__(self):
        return f"{self.nombre_examen} - {self.rut}"





class HoraDisponible(models.Model):
    id = models.AutoField(primary_key=True)
    medico = models.ForeignKey(Medico, on_delete=models.CASCADE)
    fecha = models.DateField()
    hora = models.TimeField()
    disponible = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.fecha} {self.hora} - {'Disponible' if self.disponible else 'Ocupado'}"

class Cita(models.Model):
    id_cita = models.AutoField(primary_key=True)
    paciente = models.ForeignKey(Paciente, on_delete=models.CASCADE)
    medico = models.ForeignKey(Medico, on_delete=models.CASCADE)
    fecha = models.DateField()
    hora = models.TimeField()
    motivo = models.TextField()
    hora_disponible = models.ForeignKey(HoraDisponible, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('hora_disponible', 'paciente')

    def __str__(self):
        return f"Cita {self.id_cita} - {self.paciente.usuario.nombre_completo} con {self.medico.usuario.nombre_completo}"
