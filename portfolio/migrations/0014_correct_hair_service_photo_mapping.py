from django.db import migrations


HAIR_IMAGES = {
    "Knotless Braids": "/static/images/work/knotless-braids.jpg",
    "Goddess Braids": "/static/images/work/knotless-braids.jpg",
    "Box Braids": "/static/images/work/knotless-braids.jpg",
    "Miracle Knots": "/static/images/work/knotless-braids-parting.jpg",
    "Coco Twists": "/static/images/work/knotless-braids-parting.jpg",
    "Sisterlocks": "/static/images/work/sister-locs.jpg",
    "Sisterlocks Installation": "/static/images/work/sister-locs.jpg",
    "Sasha Locs": "/static/images/work/sister-locs.jpg",
    "Loc Retouch": "/static/images/work/sister-locs.jpg",
    "Dreadlocks Retouch": "/static/images/work/dreadlocks.jpg",
    "Dreadlocks Installation": "/static/images/work/dreadlocks.jpg",
    "Dreadlocks": "/static/images/work/dreadlocks.jpg",
    "Selfie Curls": "/static/images/work/selfie-curls.jpg",
    "Cute Curls": "/static/images/work/selfie-curls.jpg",
    "Natural Hair Care": "/static/images/work/selfie-curls.jpg",
    "Hair Treatment": "/static/images/work/selfie-curls.jpg",
    "Bonjour Curls": "/static/images/work/bonjour-curls.jpg",
    "Hair Styling": "/static/images/work/bonjour-curls.jpg",
    "Wig Installation": "/static/images/work/bonjour-curls.jpg",
    "Wig Styling": "/static/images/work/bonjour-curls.jpg",
    "Kids Hair": "/static/images/work/kids-hair.jpg",
    "Wash and Blow Dry": "/static/images/work/kids-hair.jpg",
    "Hair Washing": "/static/images/work/kids-hair.jpg",
    "Havana Plus": "/static/images/work/knotless-braids-parting.jpg",
    "Sister Locs": "/static/images/work/sister-locs.jpg",
    "Twist Retouch": "/static/images/work/knotless-braids-parting.jpg",
}


def correct_hair_photo_mapping(apps, schema_editor):
    database = schema_editor.connection.alias
    Service = apps.get_model("portfolio", "Service")
    ServiceImage = apps.get_model("portfolio", "ServiceImage")

    services = Service.objects.using(database).filter(
        category__name="Hairdressing & Hair Care",
    )
    for service in services:
        image_url = HAIR_IMAGES.get(service.name)
        image = ServiceImage.objects.using(database).filter(
            service_id=service.pk,
            sort_order=0,
        ).first()
        if not image_url:
            if image:
                image.delete(using=database)
            continue
        if image:
            image.image_url = image_url
            image.image = ""
            image.alt_text = f"{service.name} — African hair inspiration"
            image.is_inspiration = True
            image.save(
                using=database,
                update_fields=["image_url", "image", "alt_text", "is_inspiration"],
            )
        else:
            ServiceImage.objects.using(database).create(
                service_id=service.pk,
                image_url=image_url,
                alt_text=f"{service.name} — African hair inspiration",
                is_inspiration=True,
                sort_order=0,
            )


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0013_use_african_hair_and_nail_photos"),
    ]

    operations = [
        migrations.RunPython(
            correct_hair_photo_mapping,
            migrations.RunPython.noop,
        ),
    ]
