from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Usuario, Medico, Paciente, AsistenteMedico, Cita, Examen, HoraDisponible

class UsuarioAdmin(UserAdmin):
    fieldsets = (
        (None, {'fields': ('RUT', 'password')}),
        ('Personal info', {'fields': ('nombre_completo', 'email', 'fecha_nacimiento', 'rol')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('RUT', 'password1', 'password2', 'nombre_completo', 'email', 'fecha_nacimiento', 'rol'),
        }),
    )
    list_display = ('RUT', 'email', 'nombre_completo', 'rol', 'is_staff')
    search_fields = ('RUT', 'email', 'nombre_completo')
    ordering = ('RUT',)

admin.site.register(Usuario, UsuarioAdmin)
admin.site.register(Medico)
admin.site.register(Paciente)
admin.site.register(AsistenteMedico)
admin.site.register(Cita)
admin.site.register(Examen)
admin.site.register(HoraDisponible)
