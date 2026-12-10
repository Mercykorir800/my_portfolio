from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0008_detach_non_hair_seed_services"),
    ]

    operations = [
        migrations.AddField(
            model_name="businessprofile",
            name="county",
            field=models.CharField(blank=True, help_text="Kenyan county, e.g. Nairobi, Mombasa.", max_length=100),
        ),
        migrations.AddField(
            model_name="businessprofile",
            name="town",
            field=models.CharField(blank=True, help_text="Town, suburb or estate within the county.", max_length=100),
        ),
        migrations.AddField(
            model_name="service",
            name="price_max",
            field=models.PositiveIntegerField(blank=True, help_text="Maximum price in KES (for price ranges).", null=True),
        ),
        migrations.AddField(
            model_name="service",
            name="price_min",
            field=models.PositiveIntegerField(default=0, help_text="Starting price in KES."),
        ),
        migrations.AddField(
            model_name="service",
            name="pricing_type",
            field=models.CharField(choices=[("fixed", "Fixed price"), ("starting_from", "Starting from"), ("price_range", "Price range")], default="fixed", help_text="How the price is displayed to customers.", max_length=16),
        ),
    ]