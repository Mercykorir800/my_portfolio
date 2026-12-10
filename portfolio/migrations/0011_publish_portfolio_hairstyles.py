from django.db import migrations
from django.utils.text import slugify


PORTFOLIO_SERVICES = [
    {
        "name": "Selfie Curls",
        "description": "Full, defined curls finished for a soft, voluminous look.",
        "images": [
            ("/static/images/work/selfie-curls.jpg", "Selfie curls"),
        ],
    },
    {
        "name": "Sister Locs",
        "description": "Small sister locs, carefully sectioned and installed.",
        "images": [
            ("/static/images/work/sister-locs.jpg", "Sister locs installation"),
        ],
    },
    {
        "name": "Bonjour Curls",
        "description": "Long, loose curls with a full, defined finish.",
        "images": [
            ("/static/images/work/bonjour-curls.jpg", "Bonjour curls"),
        ],
    },
    {
        "name": "Kids Hair",
        "description": "Braids and curly styles for children, including colourful ends.",
        "images": [
            ("/static/images/work/kids-hair.jpg", "Kids braids with pink curly ends"),
        ],
    },
    {
        "name": "Knotless Braids",
        "description": "Lightweight knotless braids, including long styles with blonde ends.",
        "images": [
            ("/static/images/work/knotless-braids.jpg", "Long knotless braids with blonde ends"),
            ("/static/images/work/knotless-braids-parting.jpg", "Knotless braid parting"),
        ],
    },
    {
        "name": "Havana Plus",
        "description": "A fuller Havana twist style.",
        "images": [],
    },
    {
        "name": "Dreadlocks",
        "description": "Loc work, from starter locs through a finished loc style.",
        "images": [
            ("/static/images/work/dreadlocks.jpg", "Starter dreadlocks"),
        ],
    },
]


def publish_portfolio_hairstyles(apps, schema_editor):
    database = schema_editor.connection.alias
    Business = apps.get_model("portfolio", "BusinessProfile")
    Category = apps.get_model("portfolio", "ServiceCategory")
    Service = apps.get_model("portfolio", "Service")
    ServiceImage = apps.get_model("portfolio", "ServiceImage")

    mercy = Business.objects.using(database).filter(slug="mercy-jelimo").first()
    hair = Category.objects.using(database).filter(name="Hairdressing & Hair Care").first()
    if not mercy or not hair:
        return

    names = [item["name"] for item in PORTFOLIO_SERVICES]
    Service.objects.using(database).exclude(name__in=names).update(is_available=False)

    for item in PORTFOLIO_SERVICES:
        service, _ = Service.objects.using(database).get_or_create(
            business=mercy,
            name=item["name"],
            defaults={
                "category": hair,
                "slug": slugify(item["name"]),
                "description": item["description"],
                "price": 0,
                "price_min": 0,
                "pricing_type": "fixed",
                "duration_minutes": 120,
                "is_price_configured": False,
                "is_duration_configured": False,
                "is_available": True,
            },
        )
        service.category = hair
        service.slug = slugify(item["name"])
        service.description = item["description"]
        service.is_available = True
        service.save(using=database)

        ServiceImage.objects.using(database).filter(service=service).delete()
        for index, (image_url, alt_text) in enumerate(item["images"]):
            ServiceImage.objects.using(database).create(
                service=service,
                image_url=image_url,
                alt_text=alt_text,
                is_inspiration=False,
                sort_order=index,
            )


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0010_seed_kenyan_marketplace_data"),
    ]

    operations = [
        migrations.RunPython(publish_portfolio_hairstyles, migrations.RunPython.noop),
    ]
