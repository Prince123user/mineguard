"""Load the starting parameter catalogue on a new installation.

Every limit and medium-risk cutoff here is a PLACEHOLDER marked unverified.
An administrator must check each against DENR DAO 2016-08 and the AMP ECC on
the Regulatory Thresholds page before the system is relied on. No stations
are created: an administrator adds AMP's real monitoring stations in the app.
"""
from django.db import migrations

Medium = type("Medium", (), {"WATER": "water", "AIR": "air", "NOISE": "noise", "WEATHER": "weather", "OPERATIONAL": "operational"})
VERIFY = "Placeholder — verify against DAO 2016-08 and the AMP ECC."

PARAMETERS = [
    # key, name, unit, aliases, medium, lower, warn_lower, warn_upper, upper, basis, averaging, valid_min, valid_max, decimals
    ("ph", "pH", "pH units", "ph,ph unit,su,-", Medium.WATER, 6.5, 6.8, 8.7, 9.0,
     "DAO 2016-08 WQG, Class C (to verify)", "Grab sample", 0, 14, 2),
    ("tss", "Total suspended solids", "mg/L", "mg/l,ppm", Medium.WATER, None, None, 64, 80,
     "DAO 2016-08 WQG, Class C (to verify)", "Grab sample", 0, 20000, 1),
    ("turbidity", "Turbidity", "NTU", "ntu", Medium.WATER, None, None, 40, 50,
     "ECC condition (placeholder — confirm)", "Grab sample", 0, 10000, 1),
    ("cr6", "Hexavalent chromium", "mg/L", "mg/l,ppm", Medium.WATER, None, None, 0.008, 0.01,
     "DAO 2016-08 WQG, Class C (to verify)", "Grab sample", 0, 10, 4),
    ("pm10", "PM10", "µg/Nm³", "ug/nm3,ug/m3,µg/m³,µg/m3,ug/ncm", Medium.AIR, None, None, 120, 150,
     "NAAQGV, DAO 2000-81 / ECC (to verify)", "24-hour", 0, 3000, 1),
    ("tsp", "Total suspended particulates", "µg/Nm³", "ug/nm3,ug/m3,µg/m³,µg/m3,ug/ncm", Medium.AIR, None, None, 184, 230,
     "NAAQGV, DAO 2000-81 / ECC (to verify)", "24-hour", 0, 5000, 1),
    ("noise", "Noise level", "dB(A)", "dba,db", Medium.NOISE, None, None, 70, 75,
     "NPCC noise standard / ECC (to verify)", "Daytime Leq", 20, 140, 1),
    ("rainfall", "Rainfall", "mm", "mm/day", Medium.WEATHER, None, None, None, None,
     "Model input only (no limit)", "Daily total", 0, 1000, 1),
    ("ore_hauled", "Ore hauled", "WMT", "t,tonnes,tons,mt", Medium.OPERATIONAL, None, None, None, None,
     "Model input only (no limit)", "Daily total", 0, 200000, 0),
]  # fmt: skip


def load(apps, schema_editor):
    Parameter = apps.get_model("monitoring", "Parameter")
    for i, row in enumerate(PARAMETERS):
        key, name, unit, aliases, medium, lo, wl, wu, hi, basis, avg, vmin, vmax, dec = row
        Parameter.objects.get_or_create(
            key=key,
            defaults=dict(
                name=name, unit=unit, unit_aliases=aliases, medium=medium, lower_limit=lo, warn_lower=wl,
                warn_upper=wu, upper_limit=hi, limit_basis=basis, averaging=avg, valid_min=vmin,
                valid_max=vmax, decimals=dec, sort_order=i, verified=False,
                notes=VERIFY if (lo is not None or hi is not None) else "",
            ),
        )  # fmt: skip


class Migration(migrations.Migration):
    dependencies = [("monitoring", "0001_initial")]
    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
