"""Crea, lista y revoca ligas de invitación a la demo.

python manage.py invitar_demo "Cliente X" --horas 24
python manage.py invitar_demo "Cliente Y" --minutos 30
python manage.py invitar_demo --listar
python manage.py invitar_demo --revocar 3
"""

from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.core.models import DemoInvite


class Command(BaseCommand):
    help = "Ligas de invitación a la demo que caducan solas."

    def add_arguments(self, parser):
        parser.add_argument("nombre", nargs="?", help="A quién se le da la liga (ej. el cliente).")
        parser.add_argument("--horas", type=int, default=0)
        parser.add_argument("--minutos", type=int, default=0)
        parser.add_argument("--listar", action="store_true")
        parser.add_argument("--revocar", type=int, metavar="ID")

    def handle(self, *args, nombre, horas, minutos, listar, revocar, **opts):
        if not settings.DEMO_MODE:
            raise CommandError("Las invitaciones solo existen en la demo (DEMO_MODE=true).")
        if listar:
            return self.listar()
        if revocar is not None:
            if not DemoInvite.objects.filter(pk=revocar).update(revocada=True):
                raise CommandError(f"No existe la invitación {revocar}.")
            self.stdout.write(
                self.style.SUCCESS(f"Invitación {revocar} revocada; su sesión se cierra en el siguiente clic.")
            )
            return None
        if not nombre:
            raise CommandError('Indica el nombre: invitar_demo "Cliente X" --horas 24')
        duracion = timedelta(hours=horas, minutes=minutos)
        if not timedelta(minutes=5) <= duracion <= timedelta(days=30):
            raise CommandError("La duración debe ir de 5 minutos a 30 días (usa --horas y/o --minutos).")
        invite, token = DemoInvite.create(nombre, duracion)
        base = (settings.CSRF_TRUSTED_ORIGINS or ["http://localhost:8080"])[0].rstrip("/")
        self.stdout.write(f"Invitación {invite.pk} para {invite.nombre}")
        self.stdout.write(f"Vence: {timezone.localtime(invite.expira):%Y-%m-%d %H:%M}")
        self.stdout.write(self.style.SUCCESS(f"{base}/invitacion/{token}"))
        return None

    def listar(self) -> None:
        invites = DemoInvite.objects.all()[:50]
        if not invites:
            self.stdout.write("No hay invitaciones.")
        for i in invites:
            estado = "revocada" if i.revocada else ("vigente" if i.vigente else "vencida")
            ultimo = f"{timezone.localtime(i.ultimo_acceso):%Y-%m-%d %H:%M}" if i.ultimo_acceso else "—"
            self.stdout.write(
                f"{i.pk:>4}  {i.nombre[:30]:<30}  {estado:<9}  vence {timezone.localtime(i.expira):%Y-%m-%d %H:%M}"
                f"  usos {i.usos}  último {ultimo}"
            )
