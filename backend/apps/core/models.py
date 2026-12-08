"""Invitaciones a la demo: ligas de un solo uso por cliente que caducan solas."""

from __future__ import annotations

import hashlib
import secrets
from datetime import timedelta

from django.db import models
from django.utils import timezone


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class DemoInvite(models.Model):
    """Solo se guarda el hash del token: la liga completa se muestra una vez, al crearla."""

    nombre = models.CharField(max_length=80)
    token_hash = models.CharField(max_length=64, unique=True, editable=False)
    creada = models.DateTimeField(auto_now_add=True)
    expira = models.DateTimeField()
    revocada = models.BooleanField(default=False)
    usos = models.PositiveIntegerField(default=0)
    ultimo_acceso = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-creada"]
        verbose_name = "invitación a la demo"
        verbose_name_plural = "invitaciones a la demo"

    def __str__(self) -> str:
        return f"{self.nombre} (hasta {timezone.localtime(self.expira):%Y-%m-%d %H:%M})"

    @classmethod
    def create(cls, nombre: str, duracion: timedelta) -> tuple[DemoInvite, str]:
        token = secrets.token_urlsafe(24)
        invite = cls.objects.create(nombre=nombre[:80], token_hash=hash_token(token), expira=timezone.now() + duracion)
        return invite, token

    @classmethod
    def find_valid(cls, token: str) -> DemoInvite | None:
        return cls.objects.filter(token_hash=hash_token(token), revocada=False, expira__gt=timezone.now()).first()

    @property
    def vigente(self) -> bool:
        return not self.revocada and self.expira > timezone.now()
