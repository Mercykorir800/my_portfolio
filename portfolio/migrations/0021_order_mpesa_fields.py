from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0020_update_service_video_paths"),
    ]

    operations = [
        migrations.AddField(
            model_name="order",
            name="mpesa_checkout_request_id",
            field=models.CharField(blank=True, max_length=64),
        ),
        migrations.AddField(
            model_name="order",
            name="mpesa_merchant_request_id",
            field=models.CharField(blank=True, max_length=64),
        ),
        migrations.AddField(
            model_name="order",
            name="mpesa_receipt",
            field=models.CharField(blank=True, max_length=32),
        ),
        migrations.AddField(
            model_name="order",
            name="mpesa_result_desc",
            field=models.CharField(blank=True, max_length=255),
        ),
    ]
