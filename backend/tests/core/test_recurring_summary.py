from datetime import date
from decimal import Decimal as Dec

import pytest

from finanzas_core import Entry, Frequency, Schedule, month_summary, occurrences


class TestOcurrencias:
    def test_quincenal_colegiatura_2_y_16(self):
        s = Schedule(Frequency.SEMIMONTHLY, dia=2, dia2=16, desde=date(2026, 11, 1))
        assert occurrences(s, date(2026, 12, 31)) == [
            date(2026, 11, 2),
            date(2026, 11, 16),
            date(2026, 12, 2),
            date(2026, 12, 16),
        ]

    def test_mensual_dia_31_se_ajusta_a_meses_cortos(self):
        s = Schedule(Frequency.MONTHLY, dia=31, desde=date(2027, 1, 1))
        assert occurrences(s, date(2027, 3, 31)) == [date(2027, 1, 31), date(2027, 2, 28), date(2027, 3, 31)]

    def test_numero_de_pagos_limita(self):
        s = Schedule(Frequency.MONTHLY, dia=10, desde=date(2026, 10, 1), num_pagos=2)
        assert occurrences(s, date(2027, 6, 30)) == [date(2026, 10, 10), date(2026, 11, 10)]

    def test_catorcenal(self):
        s = Schedule(Frequency.BIWEEKLY, desde=date(2026, 12, 4))
        assert occurrences(s, date(2027, 1, 1)) == [date(2026, 12, 4), date(2026, 12, 18), date(2027, 1, 1)]

    def test_pago_unico_futuro(self):
        s = Schedule(Frequency.ONCE, fecha_unica=date(2026, 12, 15))
        assert occurrences(s, date(2026, 12, 14)) == []
        assert occurrences(s, date(2026, 12, 31)) == [date(2026, 12, 15)]


class TestResumen:
    def test_gasto_con_credito_no_sale_del_disponible(self):
        r = month_summary(
            [
                Entry("ingreso", Dec("13000")),
                Entry("gasto", Dec("2000"), "Súper"),
                Entry("gasto", Dec("1500"), "Comida", con_credito=True),
                Entry("pago", Dec("2715.05")),
                Entry("ahorro", Dec("1000")),
            ]
        )
        assert r.gastos == Dec("3500.00")
        assert r.gastos_credito == Dec("1500.00")
        assert r.disponible == Dec("7284.95")
        assert list(r.por_categoria) == ["Súper", "Comida"]

    def test_tipo_desconocido_falla(self):
        with pytest.raises(ValueError):
            month_summary([Entry("regalo", Dec("1"))])
