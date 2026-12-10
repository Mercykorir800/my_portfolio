from django.db import migrations


SERVICES = [
    ("Knotless Braids", "Lightweight, seamless braids designed to protect your natural hair."),
    ("Miracle Knots", "A neat, versatile style with a beautiful finish and lasting hold."),
    ("Goddess Braids", "Soft, flowing details bring a little extra magic to every braid."),
    ("Coco Twists", "Defined, protective twists with an effortlessly polished look."),
    ("Cute Curls", "Bouncy curls shaped to suit your own unique style."),
    ("Sasha Locs", "A beautiful loc-inspired style, created with care."),
    ("Dreadlocks Retouch", "Refresh and maintain your locs with a thoughtful retouch."),
    ("Twist Retouch", "A fresh retouch to bring definition back to your twists."),
    ("Natural Hair Care", "A gentle care session focused on your natural hair."),
    ("Hair Treatment", "A nourishing treatment tailored to your hair-care needs."),
    ("Wig Installation", "A considered wig installation with a polished finish."),
    ("Hair Styling", "A finished look styled for your occasion or everyday."),
]

IMAGES = [
    "https://images.unsplash.com/photo-1595476108010-b4d1f102b1b1?auto=format&fit=crop&w=800&q=85",
    "https://images.unsplash.com/photo-1524504388940-b1c1722653e1?auto=format&fit=crop&w=800&q=85",
    "https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=800&q=85",
    "https://images.unsplash.com/photo-1529139574466-a303027c1d8b?auto=format&fit=crop&w=800&q=85",
    "https://images.unsplash.com/photo-1508214751196-bcfd4ca60f91?auto=format&fit=crop&w=800&q=85",
    "https://images.unsplash.com/photo-1517841905240-472988babdf9?auto=format&fit=crop&w=800&q=85",
]


def seed_catalogue(apps, schema_editor):
    Service = apps.get_model("portfolio", "Service")
    ServiceImage = apps.get_model("portfolio", "ServiceImage")
    BookingMutex = apps.get_model("portfolio", "BookingMutex")
    for index, (name, description) in enumerate(SERVICES):
        service, _ = Service.objects.using(schema_editor.connection.alias).get_or_create(
            name=name,
            defaults={
                "description": description,
                "price": 0,
                "duration_minutes": 120,
                "is_price_configured": False,
                "is_duration_configured": False,
                "is_available": True,
            },
        )
        ServiceImage.objects.using(schema_editor.connection.alias).get_or_create(
            service=service,
            sort_order=0,
            defaults={
                "image_url": IMAGES[index % len(IMAGES)],
                "alt_text": f"{name} hairstyle inspiration",
                "is_inspiration": True,
            },
        )
    BookingMutex.objects.using(schema_editor.connection.alias).get_or_create(
        name="appointment-booking"
    )


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_catalogue, migrations.RunPython.noop),
    ]
