from django.db import migrations
from django.utils.text import slugify


CATEGORY_DATA = [
    ("Hairdressing & Hair Care", "A full menu for every texture, style and hair-care routine.", "bi-magic", "photo-1595476108010-b4d1f102b1b1"),
    ("Nail Care", "Manicures, pedicures, nail art and treatments.", "bi-stars", "photo-1604654894610-df63bc536371"),
    ("Skincare & Facials", "Facials, skin treatments, waxing and lash services.", "bi-droplet", "photo-1570172619644-dfd03ed5d881"),
    ("Makeup & Beauty", "Makeup artists and beauty professionals for every occasion.", "bi-brush", "photo-1487412720507-e7ab37603c6f"),
    ("Massage & Wellness", "Restorative massage, spa treatments and wellness experiences.", "bi-flower1", "photo-1540555700478-4be289fbecef"),
    ("Barbering & Grooming", "Barbers, grooming and hair services for everyone.", "bi-scissors", "photo-1503951914875-452162b0f3f1"),
    ("Fashion & Styling", "Discover designers, alterations, personal styling and fashion.", "bi-person-standing-dress", "photo-1483985988355-763728e1935b"),
    ("Bridal & Special Events", "Hair, beauty and styling for weddings and special occasions.", "bi-heart", "photo-1519741497674-611481863552"),
    ("Lifestyle & Fitness", "Training, yoga, coaching and lifestyle experiences.", "bi-activity", "photo-1518611012118-696072aa579a"),
    ("Beauty Products & Accessories", "Shop products, tools, wigs and fashion accessories from sellers.", "bi-bag-heart", "photo-1608571423902-eed4a5ad8108"),
]

SERVICES = {
    "Hairdressing & Hair Care": [
        "Box Braids", "Sisterlocks", "Dreadlocks Installation", "Loc Retouch", "Wig Styling",
        "Hair Washing", "Haircuts", "Hair Coloring", "Blow Drying",
    ],
    "Nail Care": [
        "Manicure", "Pedicure", "Gel Nails", "Acrylic Nails", "French Tips", "Nail Art",
        "Nail Extensions", "Nail Refills", "Nail Removal", "Nail Treatment",
    ],
    "Skincare & Facials": [
        "Facial Treatments", "Deep Cleansing Facial", "Hydrating Facial", "Acne Treatment",
        "Skin Rejuvenation", "Exfoliation", "Body Scrubs", "Body Polishing", "Waxing",
        "Threading", "Eyebrow Shaping", "Eyelash Extensions", "Lash Lifting",
    ],
    "Makeup & Beauty": [
        "Bridal Makeup", "Professional Makeup", "Birthday Makeup", "Photoshoot Makeup",
        "Everyday Makeup", "Eyebrow Styling", "Eyelash Application", "Beauty Consultations",
    ],
    "Massage & Wellness": [
        "Full Body Massage", "Swedish Massage", "Deep Tissue Massage", "Aromatherapy Massage",
        "Relaxation Massage", "Foot Massage", "Back Massage", "Body Treatments", "Spa Packages",
    ],
    "Barbering & Grooming": [
        "Beard Trimming", "Beard Styling", "Hairline Touch-ups", "Shaving",
        "Children's Haircuts", "Barber Hair Treatments",
    ],
    "Fashion & Styling": [
        "Fashion Design", "Custom Clothing", "Clothing Alterations", "Personal Styling",
        "Outfit Consultations", "Wardrobe Styling", "Fashion Accessories", "Dressmaking",
        "Bridal Wear", "Event Styling",
    ],
    "Bridal & Special Events": [
        "Bridal Hairstyles", "Bridal Nail Services", "Wedding Styling", "Photoshoot Styling",
        "Event Makeup", "Special Occasion Packages",
    ],
    "Lifestyle & Fitness": [
        "Personal Training", "Yoga and Wellness", "Fitness Coaching",
        "Nutrition and Lifestyle Coaching", "Personal Shopping", "Lifestyle Consultations",
    ],
}


def seed_platform(apps, schema_editor):
    database = schema_editor.connection.alias
    Category = apps.get_model("portfolio", "ServiceCategory")
    Business = apps.get_model("portfolio", "BusinessProfile")
    Service = apps.get_model("portfolio", "Service")
    WorkingHours = apps.get_model("portfolio", "WorkingHours")
    BlockedPeriod = apps.get_model("portfolio", "BlockedPeriod")
    Appointment = apps.get_model("portfolio", "Appointment")

    categories = {}
    for order, (name, description, icon, image_id) in enumerate(CATEGORY_DATA):
        slug = slugify(name)
        category, _ = Category.objects.using(database).get_or_create(
            slug=slug,
            defaults={
                "name": name,
                "description": description,
                "icon": icon,
                "image_url": f"https://images.unsplash.com/{image_id}?auto=format&fit=crop&w=1000&q=85",
                "sort_order": order,
                "is_active": True,
            },
        )
        categories[name] = category

    mercy, _ = Business.objects.using(database).get_or_create(
        slug="mercy-jelimo",
        defaults={
            "name": "Mercy Jelimo — Your Stylist",
            "business_type": "independent",
            "description": "Protective styles and feel-good hair days, created with care.",
            "image_url": "/static/images/mercy-jelimo-profile.jpeg",
            "status": "approved",
            "is_featured": True,
        },
    )

    hair = categories["Hairdressing & Hair Care"]
    for service in Service.objects.using(database).filter(business__isnull=True):
        service.business = mercy
        service.category = hair
        service.slug = slugify(service.name)
        service.save(using=database, update_fields=["business", "category", "slug"])

    for category_name, names in SERVICES.items():
        category = categories[category_name]
        for name in names:
            Service.objects.using(database).get_or_create(
                business=mercy,
                name=name,
                defaults={
                    "category": category,
                    "slug": slugify(name),
                    "description": "",
                    "price": 0,
                    "duration_minutes": 120,
                    "is_price_configured": False,
                    "is_duration_configured": False,
                    "is_available": True,
                },
            )

    WorkingHours.objects.using(database).filter(business__isnull=True).update(business=mercy)
    BlockedPeriod.objects.using(database).filter(business__isnull=True).update(business=mercy)
    for appointment in Appointment.objects.using(database).filter(business__isnull=True).select_related("service"):
        appointment.business_id = appointment.service.business_id or mercy.pk
        appointment.save(using=database, update_fields=["business"])


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0003_contactinquiry_contentreport_favoriteprofessional_and_more"),
    ]

    operations = [
        migrations.RunPython(seed_platform, migrations.RunPython.noop),
    ]
