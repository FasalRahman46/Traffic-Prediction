from django.contrib.auth.hashers import make_password
from django.db import migrations, models

def disable_legacy_passwords(apps, schema_editor):
    # Existing plaintext credentials must be treated as compromised.
    for name in ("regmodel", "adminreg"):
        model = apps.get_model("trafficapp", name)
        for account in model.objects.using(schema_editor.connection.alias).iterator():
            account.password = make_password(None)
            account.save(update_fields=["password"], using=schema_editor.connection.alias)

class Migration(migrations.Migration):
    dependencies = [("trafficapp", "0005_alter_feedback_user")]
    operations = [
        migrations.AlterField(model_name="regmodel", name="password", field=models.CharField(max_length=128)),
        migrations.AlterField(model_name="adminreg", name="password", field=models.CharField(max_length=128)),
        migrations.RunPython(disable_legacy_passwords),
    ]
