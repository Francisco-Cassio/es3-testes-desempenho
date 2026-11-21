import os
import sys
from datetime import time
from pathlib import Path

_LOCAL_BACKEND = Path(__file__).resolve().parent / "backend"
DJANGO_DIR = _LOCAL_BACKEND if _LOCAL_BACKEND.exists() else (Path(__file__).resolve().parents[2] / "Teste-Tecnico_Backend-Django")
sys.path.insert(0, str(DJANGO_DIR))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "setup.settings")

import django
from django.conf import settings

if os.getenv("USE_SQLITE", "1") == "1":
    settings.DATABASES["default"].update({
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": str(DJANGO_DIR / "db_teste_local.sqlite3"),
        "OPTIONS": {"timeout": 30},
    })
    settings.PASSWORD_HASHERS = [
        "django.contrib.auth.hashers.MD5PasswordHasher",
        "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    ]

django.setup()

from django.core.management import call_command
from agendamentos.models import Agenda, Consulta, Especialidade, HorarioGerado
from agendamentos.services import criar_agenda
from usuarios.models import Especialista, Paciente, TipoUsuario, Usuario


def popular_dados():
    call_command("migrate", verbosity=0)

    for model in (Consulta, HorarioGerado, Agenda, Especialista, Paciente, Especialidade):
        model.all_objects.all()._raw_delete(model.all_objects.db)
    Usuario.objects.all().delete()

    Usuario.objects.create_superuser(
        username="admin_avaliador",
        email="admin@clinica.local",
        password="avaliador123",
        first_name="Admin",
        last_name="Avaliador",
        tipo_usuario=TipoUsuario.INTERNO,
        cpf="11122233344",
        telefone="11999990000",
    )

    nomes_esp = ["Cardiologia", "Dermatologia", "Ortopedia"]
    especialidades = [
        Especialidade.objects.create(nome_especialidade=nome) for nome in nomes_esp
    ]

    medicos = [
        ("dra.ana", "Ana", "Silva", "52998224725", "CRM-SP 123456", especialidades[0]),
        ("dr.carlos", "Carlos", "Mendes", "12345678909", "CRM-SP 654321", especialidades[1]),
        ("dra.beatriz", "Beatriz", "Costa", "98765432100", "CRM-SP 112233", especialidades[2]),
    ]
    for username, fname, lname, cpf, crm, esp in medicos:
        u = Usuario.objects.create_user(
            username=username,
            email=f"{username}@clinica.local",
            password="SenhaForte123!",
            first_name=fname,
            last_name=lname,
            tipo_usuario=TipoUsuario.ESPECIALISTA,
            cpf=cpf,
            telefone="11988887777",
        )
        perfil_esp = Especialista.objects.create(usuario=u, especialidade=esp, crm=crm)
        for dia in (0, 2, 4):
            criar_agenda(
                especialista=perfil_esp,
                dias_semana=dia,
                hora_inicio_expediente=time(8, 0),
                hora_fim_expediente=time(12, 0),
                quantidade_vagas_dia=6,
            )

    for i in range(1, 31):
        u_pac = Usuario.objects.create_user(
            username=f"paciente{i:02d}",
            email=f"paciente{i:02d}@clinica.local",
            password="SenhaForte123!",
            first_name=f"Paciente {i:02d}",
            last_name="Teste",
            tipo_usuario=TipoUsuario.PACIENTE,
            cpf=f"{10000000000 + i:011d}",
            telefone="11977776666",
        )
        Paciente.objects.create(usuario=u_pac)

    print(
        f"Seed concluído: {Especialidade.objects.count()} especialidades, "
        f"{Especialista.objects.count()} especialistas, "
        f"{HorarioGerado.objects.count()} horários gerados, "
        f"{Paciente.objects.count()} pacientes."
    )


if __name__ == "__main__":
    popular_dados()
