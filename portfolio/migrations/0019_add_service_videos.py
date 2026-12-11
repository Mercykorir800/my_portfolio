from django.db import migrations, models


def add_service_videos(apps, schema_editor):
    database = schema_editor.connection.alias
    Service = apps.get_model("portfolio", "Service")
    ServiceImage = apps.get_model("portfolio", "ServiceImage")

    videos = {
        "Miracle Knots": "/static/videos/miracle-knots.mp4",
        "Havana Plus": "/static/videos/havana-curls.mp4",
    }
    for service_name, video_url in videos.items():
        service = Service.objects.using(database).filter(name=service_name).first()
        if not service:
            continue
        image = ServiceImage.objects.using(database).filter(
            service_id=service.pk,
            sort_order=0,
        ).first()
        if image:
            image.video_url = video_url
            image.save(using=database, update_fields=["video_url"])
        else:
            ServiceImage.objects.using(database).create(
                service_id=service.pk,
                video_url=video_url,
                alt_text=service_name,
                is_inspiration=False,
                sort_order=0,
            )


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0018_add_bonjour_curls_photo"),
    ]

    operations = [
        migrations.AddField(
            model_name="serviceimage",
            name="video_url",
            field=models.URLField(blank=True),
        ),
        migrations.RunPython(
            add_service_videos,
            migrations.RunPython.noop,
        ),
    ]
