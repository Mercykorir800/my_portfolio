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

NAIL_IMAGES = {
    "Basic Manicure": "https://images.unsplash.com/photo-1604654894610-df63bc536371?auto=format&fit=crop&w=800&q=85",
    "Basic Pedicure": "https://images.unsplash.com/photo-1607518932271-17c190f8987c?auto=format&fit=crop&w=800&q=85",
    "Gel Manicure": "https://images.unsplash.com/photo-1584443179234-1e45369476cf?auto=format&fit=crop&w=800&q=85",
    "Gel Pedicure": "https://images.unsplash.com/photo-1591215367757-25294871258d?auto=format&fit=crop&w=800&q=85",
    "Acrylic Nails": "https://images.unsplash.com/photo-1606974089196-2211a8e83a3f?auto=format&fit=crop&w=800&q=85",
    "Nail Extensions": "https://images.unsplash.com/photo-1617146357771-b257c9a8e71b?auto=format&fit=crop&w=800&q=85",
    "Nail Art": "https://images.unsplash.com/photo-1606974089196-2211a8e83a3f?auto=format&fit=crop&w=800&q=85",
    "Nail Removal": "https://images.unsplash.com/photo-1604654894610-df63bc536371?auto=format&fit=crop&w=800&q=85",
}


def update_hair_and_nail_photos(apps, schema_editor):
    database = schema_editor.connection.alias
    Service = apps.get_model("portfolio", "Service")
    ServiceImage = apps.get_model("portfolio", "ServiceImage")

    hair_services = Service.objects.using(database).filter(
        category__name="Hairdressing & Hair Care",
    )
    for service in hair_services:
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

    nail_services = Service.objects.using(database).filter(
        category__name="Nail Care",
    )
    for service in nail_services:
        image_url = NAIL_IMAGES.get(service.name)
        if not image_url:
            continue
        image = ServiceImage.objects.using(database).filter(
            service_id=service.pk,
            sort_order=0,
        ).first()
        if image:
            image.image_url = image_url
            image.image = ""
            image.alt_text = f"{service.name} — nail inspiration"
            image.is_inspiration = True
            image.save(
                using=database,
                update_fields=["image_url", "image", "alt_text", "is_inspiration"],
            )
        else:
            ServiceImage.objects.using(database).create(
                service_id=service.pk,
                image_url=image_url,
                alt_text=f"{service.name} — nail inspiration",
                is_inspiration=True,
                sort_order=0,
            )


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0012_restore_service_catalogue"),
    ]

    operations = [
        migrations.RunPython(
            update_hair_and_nail_photos,
            migrations.RunPython.noop,
        ),
    ]
