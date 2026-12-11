from django.db import migrations


def update_service_video_paths(apps, schema_editor):
    database = schema_editor.connection.alias
    ServiceImage = apps.get_model("portfolio", "ServiceImage")

    updates = {
        "Miracle Knots": "/static/videos/miracle-knots.mp4",
        "Havana Plus": "/static/videos/havana-curls.mp4",
    }
    for service_name, video_url in updates.items():
        ServiceImage.objects.using(database).filter(
            service__name=service_name,
        ).update(video_url=video_url)


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0019_add_service_videos"),
    ]

    operations = [
        migrations.RunPython(
            update_service_video_paths,
            migrations.RunPython.noop,
        ),
    ]
