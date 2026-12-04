from django.contrib import admin

from .models import BankSync, Card, Category, Debt, Deferral, Goal, Movement, Recurring, Statement


@admin.register(Card)
class CardAdmin(admin.ModelAdmin):
    list_display = ["nombre", "tipo", "ciclo", "limite", "tasa_anual", "activo"]
    list_filter = ["tipo", "ciclo", "activo"]


@admin.register(Statement)
class StatementAdmin(admin.ModelAdmin):
    list_display = ["tarjeta", "corte", "limite_pago", "saldo", "no_intereses", "minimo", "origen"]
    list_filter = ["tarjeta", "origen"]
    date_hierarchy = "corte"


@admin.register(Movement)
class MovementAdmin(admin.ModelAdmin):
    list_display = ["fecha", "tipo", "monto", "categoria", "medio", "destino", "nota", "programado"]
    list_filter = ["tipo", "medio", "programado"]
    search_fields = ["nota"]
    date_hierarchy = "fecha"
    list_select_related = ["categoria", "medio", "destino"]


admin.site.register([Category, BankSync, Deferral, Debt, Goal, Recurring])
admin.site.site_header = "Mis Finanzas"
