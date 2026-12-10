from datetime import time

from django.db import migrations
from django.utils.text import slugify

CATEGORY_IMAGES = {
    "hairdressing-hair-care": "https://images.unsplash.com/photo-1595476108010-b4d1f102b1b1?auto=format&fit=crop&w=1000&q=85",
    "nail-care": "https://images.unsplash.com/photo-1604654894610-df63bc536371?auto=format&fit=crop&w=1000&q=85",
    "skincare-facials": "https://images.unsplash.com/photo-1570172619644-dfd03ed5d881?auto=format&fit=crop&w=1000&q=85",
    "makeup-beauty": "https://images.unsplash.com/photo-1487412720507-e7ab37603c6f?auto=format&fit=crop&w=1000&q=85",
    "massage-wellness": "https://images.unsplash.com/photo-1540555700478-4be289fbecef?auto=format&fit=crop&w=1000&q=85",
    "barbering-grooming": "https://images.unsplash.com/photo-1503951914875-452162b0f3f1?auto=format&fit=crop&w=1000&q=85",
    "fashion-styling": "https://images.unsplash.com/photo-1483985988355-763728e1935b?auto=format&fit=crop&w=1000&q=85",
    "bridal-special-events": "https://images.unsplash.com/photo-1519741497674-611481863552?auto=format&fit=crop&w=1000&q=85",
    "lifestyle-fitness": "https://images.unsplash.com/photo-1518611012118-696072aa579a?auto=format&fit=crop&w=1000&q=85",
    "beauty-products-accessories": "https://images.unsplash.com/photo-1608571423902-eed4a5ad8108?auto=format&fit=crop&w=1000&q=85",
}

KENYAN_LOCATIONS = [
    ("Nairobi", "Nairobi"), ("Nairobi", "Westlands"), ("Nairobi", "Kilimani"),
    ("Nairobi", "Karen"), ("Nairobi", "Lavington"), ("Nairobi", "Kileleshwa"),
    ("Mombasa", "Mombasa"), ("Mombasa", "Nyali"), ("Mombasa", "Bamburi"),
    ("Kisumu", "Kisumu"), ("Nakuru", "Nakuru"), ("Nakuru", "Naivasha"),
    ("Eldoret", "Eldoret"), ("Kiambu", "Thika"), ("Kiambu", "Ruiru"),
    ("Uasin Gishu", "Eldoret"), ("Kakamega", "Kakamega"), ("Nyeri", "Nyeri"),
    ("Kericho", "Kericho"),
]

SERVICE_IMAGES = {
    "knotless-braids": "https://images.unsplash.com/photo-1595476108010-b4d1f102b1b1?auto=format&fit=crop&w=800&q=85",
    "goddess-braids": "https://images.unsplash.com/photo-1524504388940-b1c1722653e1?auto=format&fit=crop&w=800&q=85",
    "box-braids": "https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=800&q=85",
    "miracle-knots": "https://images.unsplash.com/photo-1529139574466-a303027c1d8b?auto=format&fit=crop&w=800&q=85",
    "coco-twists": "https://images.unsplash.com/photo-1508214751196-bcfd4ca60f91?auto=format&fit=crop&w=800&q=85",
    "sisterlocks-installation": "https://images.unsplash.com/photo-1517841905240-472988babdf9?auto=format&fit=crop&w=800&q=85",
    "loc-retouch": "https://images.unsplash.com/photo-1592086053784-4b9d09d8223c?auto=format&fit=crop&w=800&q=85",
    "wig-installation": "https://images.unsplash.com/photo-1585286727617-e221b6d275e8?auto=format&fit=crop&w=800&q=85",
    "hair-treatment": "https://images.unsplash.com/photo-1522336775766-f3a973170206?auto=format&fit=crop&w=800&q=85",
    "wash-and-blow-dry": "https://images.unsplash.com/photo-1556228578-0d85b6f8e953?auto=format&fit=crop&w=800&q=85",
    "basic-manicure": "https://images.unsplash.com/photo-1604654894610-df63bc536371?auto=format&fit=crop&w=800&q=85",
    "basic-pedicure": "https://images.unsplash.com/photo-1607518932271-17c190f8987c?auto=format&fit=crop&w=800&q=85",
    "gel-manicure": "https://images.unsplash.com/photo-1584443179234-1e45369476cf?auto=format&fit=crop&w=800&q=85",
    "gel-pedicure": "https://images.unsplash.com/photo-1591215367757-25294871258d?auto=format&fit=crop&w=800&q=85",
    "acrylic-nails": "https://images.unsplash.com/photo-1606974089196-2211a8e83a3f?auto=format&fit=crop&w=800&q=85",
    "nail-extensions": "https://images.unsplash.com/photo-1617146357771-b257c9a8e71b?auto=format&fit=crop&w=800&q=85",
    "nail-art": "https://images.unsplash.com/photo-1606974089196-2211a8e83a3f?auto=format&fit=crop&w=800&q=85",
    "nail-removal": "https://images.unsplash.com/photo-1604654894610-df63bc536371?auto=format&fit=crop&w=800&q=85",
    "basic-facial": "https://images.unsplash.com/photo-1570172619644-dfd03ed5d881?auto=format&fit=crop&w=800&q=85",
    "deep-cleansing-facial": "https://images.unsplash.com/photo-1559254567-f1a49ed989c4?auto=format&fit=crop&w=800&q=85",
    "hydrating-facial": "https://images.unsplash.com/photo-1570172619644-dfd03ed5d881?auto=format&fit=crop&w=800&q=85",
    "body-scrub": "https://images.unsplash.com/photo-1571793528659-264968e571c6?auto=format&fit=crop&w=800&q=85",
    "eyebrow-shaping": "https://images.unsplash.com/photo-1583239919223-03399571f71f?auto=format&fit=crop&w=800&q=85",
    "eyelash-extensions": "https://images.unsplash.com/photo-1596669729351-e00047c8dd63?auto=format&fit=crop&w=800&q=85",
    "waxing": "https://images.unsplash.com/photo-1604213357678-0ac9b4bb8e2f?auto=format&fit=crop&w=800&q=85",
    "simple-makeup": "https://images.unsplash.com/photo-1487412720507-e7ab37603c6f?auto=format&fit=crop&w=800&q=85",
    "soft-glam": "https://images.unsplash.com/photo-1517528685783-f0718b18c891?auto=format&fit=crop&w=800&q=85",
    "full-glam": "https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=800&q=85",
    "bridal-makeup": "https://images.unsplash.com/photo-1519741497674-611481863552?auto=format&fit=crop&w=800&q=85",
    "photoshoot-makeup": "https://images.unsplash.com/photo-1522336775766-f3a973170206?auto=format&fit=crop&w=800&q=85",
    "swedish-massage": "https://images.unsplash.com/photo-1540555700478-4be289fbecef?auto=format&fit=crop&w=800&q=85",
    "deep-tissue-massage": "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?auto=format&fit=crop&w=800&q=85",
    "aromatherapy-massage": "https://images.unsplash.com/photo-1522528300739-0e4c07dd76e7?auto=format&fit=crop&w=800&q=85",
    "foot-massage": "https://images.unsplash.com/photo-1544036739-cb47727a597f?auto=format&fit=crop&w=800&q=85",
    "back-massage": "https://images.unsplash.com/photo-1510306422219-74f182640f97?auto=format&fit=crop&w=800&q=85",
    "full-body-scrub": "https://images.unsplash.com/photo-1571793528659-264968e571c6?auto=format&fit=crop&w=800&q=85",
    "mens-haircut": "https://images.unsplash.com/photo-1503951914875-452162b0f3f1?auto=format&fit=crop&w=800&q=85",
    "beard-trimming": "https://images.unsplash.com/photo-1516979186751-55296591621d?auto=format&fit=crop&w=800&q=85",
    "haircut-and-beard-package": "https://images.unsplash.com/photo-1503951914875-452162b0f3f1?auto=format&fit=crop&w=800&q=85",
    "kids-haircut": "https://images.unsplash.com/photo-1523053788203-301729396b43?auto=format&fit=crop&w=800&q=85",
    "personal-styling": "https://images.unsplash.com/photo-1483985988355-763728e1935b?auto=format&fit=crop&w=800&q=85",
    "wardrobe-consultation": "https://images.unsplash.com/photo-1591060677241-d3b31b9f0944?auto=format&fit=crop&w=800&q=85",
    "clothing-alterations": "https://images.unsplash.com/photo-1585277721672-70022da1c44d?auto=format&fit=crop&w=800&q=85",
    "custom-fashion-design": "https://images.unsplash.com/photo-1515886657617-94430772c532?auto=format&fit=crop&w=800&q=85",
}

SERVICE_DATA = {
    "Hairdressing & Hair Care": [
        ("Knotless Braids", "Lightweight, seamless braids designed to protect your natural hair.", 3500, 3500, None, "fixed", 180),
        ("Goddess Braids", "Soft, flowing details bring a little extra magic to every braid.", 3500, 3500, None, "fixed", 240),
        ("Box Braids", "Classic protective style for natural hair textures.", 3000, 3000, None, "fixed", 240),
        ("Miracle Knots", "A neat, versatile style with a beautiful finish and lasting hold.", 3000, 3000, None, "fixed", 180),
        ("Coco Twists", "Defined, protective twists with an effortlessly polished look.", 3000, 3000, None, "fixed", 180),
        ("Sisterlocks Installation", "Micro locs installed with precision for a natural look.", 15000, 15000, None, "starting_from", 300),
        ("Loc Retouch", "Refresh and maintain your locs with a thoughtful retouch.", 2000, 2000, None, "fixed", 90),
        ("Wig Installation", "A considered wig installation with a polished finish.", 2500, 2500, None, "fixed", 90),
        ("Hair Treatment", "A nourishing treatment tailored to your hair-care needs.", 1500, 1500, None, "fixed", 60),
        ("Wash and Blow Dry", "Gentle wash and blow dry for fresh, voluminous hair.", 1500, 1500, None, "fixed", 45),
    ],
    "Nail Care": [
        ("Basic Manicure", "Classic manicure with cuticle care and polish.", 1200, 1200, None, "fixed", 45),
        ("Basic Pedicure", "Relaxing pedicure with foot soak and polish.", 1500, 1500, None, "fixed", 60),
        ("Gel Manicure", "Long-lasting gel polish manicure.", 1500, 1500, None, "fixed", 60),
        ("Gel Pedicure", "Long-lasting gel polish pedicure.", 2500, 2500, None, "fixed", 75),
        ("Acrylic Nails", "Full acrylic nail set with sculpting.", 3500, 3500, None, "fixed", 90),
        ("Nail Extensions", "Nail extensions for added length and style.", 3500, 3500, None, "fixed", 90),
        ("Nail Art", "Custom nail art design per nail.", 200, 200, None, "fixed", 15),
        ("Nail Removal", "Professional nail removal service.", 500, 500, None, "fixed", 30),
    ],
    "Skincare & Facials": [
        ("Basic Facial", "Gentle facial cleanse and moisturise.", 2500, 2500, None, "fixed", 60),
        ("Deep Cleansing Facial", "Deep pore cleanse and exfoliation treatment.", 4500, 4500, None, "fixed", 90),
        ("Hydrating Facial", "Moisture-rich facial for dry or dehydrated skin.", 3000, 3000, None, "fixed", 75),
        ("Body Scrub", "Full body exfoliation and scrub treatment.", 3000, 3000, None, "fixed", 60),
        ("Eyebrow Shaping", "Professional eyebrow shaping and tidy.", 500, 500, None, "fixed", 30),
        ("Eyelash Extensions", "Classic eyelash extensions for a natural look.", 3500, 3500, None, "fixed", 90),
        ("Waxing", "Professional waxing services from KSh 1,000.", 1000, 1000, None, "starting_from", 45),
    ],
    "Makeup & Beauty": [
        ("Simple Makeup", "Everyday natural makeup for a fresh look.", 2500, 2500, None, "fixed", 60),
        ("Soft Glam", "Soft glam makeup for events and occasions.", 3000, 3000, None, "fixed", 90),
        ("Full Glam", "Full glamour makeup for evenings and celebrations.", 4000, 4000, None, "fixed", 120),
        ("Bridal Makeup", "Complete bridal makeup with trials and touch-ups.", 8000, 8000, None, "fixed", 180),
        ("Photoshoot Makeup", "Camera-ready makeup for photoshoots.", 3500, 3500, None, "fixed", 90),
    ],
    "Massage & Wellness": [
        ("Swedish Massage", "Relaxing full body Swedish massage.", 3000, 3000, None, "fixed", 60),
        ("Deep Tissue Massage", "Therapeutic deep tissue massage for tension relief.", 4000, 4000, None, "fixed", 60),
        ("Aromatherapy Massage", "Soothing aromatherapy massage with essential oils.", 4000, 4000, None, "fixed", 60),
        ("Foot Massage", "Reflexology foot massage for relaxation.", 1500, 1500, None, "fixed", 30),
        ("Back Massage", "Targeted back and shoulder massage.", 2000, 2000, None, "fixed", 30),
        ("Full Body Scrub", "Exfoliating full body scrub treatment.", 3000, 3000, None, "fixed", 60),
    ],
    "Barbering & Grooming": [
        ("Men's Haircut", "Professional men's haircut and style.", 1000, 1000, None, "fixed", 30),
        ("Beard Trimming", "Beard trim and line-up.", 500, 500, None, "fixed", 20),
        ("Haircut and Beard Package", "Combined haircut and beard trim.", 1500, 1500, None, "fixed", 45),
        ("Kids' Haircut", "Gentle haircut for children.", 500, 500, None, "fixed", 25),
    ],
    "Fashion & Styling": [
        ("Personal Styling", "Personal styling session for your wardrobe.", 2000, 2000, None, "starting_from", 90),
        ("Wardrobe Consultation", "Wardrobe audit and styling consultation.", 2500, 2500, None, "starting_from", 90),
        ("Clothing Alterations", "Professional clothing alterations and repairs.", 500, 500, None, "starting_from", 30),
        ("Custom Fashion Design", "Custom outfit design and creation.", 3000, 3000, None, "starting_from", 180),
    ],
}


DEMO_PRODUCTS = [
    ("Argan Hair Oil", "Lightweight oil for shine and scalp care.", 850, 12, "https://images.unsplash.com/photo-1608571423902-eed4a5ad8108?auto=format&fit=crop&w=800&q=85"),
    ("Satin Bonnet", "Protective satin bonnet for braids, locs and natural hair.", 650, 20, "https://images.unsplash.com/photo-1522336572468-97b06e8ef143?auto=format&fit=crop&w=800&q=85"),
    ("Nail Care Kit", "Cuticle oil, file and buffer for at-home nail care.", 1200, 8, "https://images.unsplash.com/photo-1604654894610-df63bc536371?auto=format&fit=crop&w=800&q=85"),
    ("Shea Body Butter", "Rich shea butter for daily skin care.", 950, 15, "https://images.unsplash.com/photo-1570194065650-d99fb4b38b15?auto=format&fit=crop&w=800&q=85"),
]


def _ensure_service_image(ServiceImage, database, service, name, image_url):
    if not image_url:
        return
    ServiceImage.objects.using(database).get_or_create(
        service=service,
        sort_order=0,
        defaults={
            "image_url": image_url,
            "alt_text": f"{name} — African beauty inspiration",
            "is_inspiration": True,
        },
    )


def seed_kenyan_data(apps, schema_editor):
    database = schema_editor.connection.alias
    Category = apps.get_model("portfolio", "ServiceCategory")
    Business = apps.get_model("portfolio", "BusinessProfile")
    Service = apps.get_model("portfolio", "Service")
    ServiceImage = apps.get_model("portfolio", "ServiceImage")
    WorkingHours = apps.get_model("portfolio", "WorkingHours")
    Product = apps.get_model("portfolio", "Product")

    for category in Category.objects.using(database).all():
        image_url = CATEGORY_IMAGES.get(slugify(category.name), "")
        if image_url and category.image_url != image_url:
            category.image_url = image_url
            category.save(using=database, update_fields=["image_url"])

    mercy = Business.objects.using(database).filter(slug="mercy-jelimo").first()
    if mercy:
        location_updates = []
        if not mercy.county:
            mercy.county = "Nairobi"
            location_updates.append("county")
        if not mercy.town:
            mercy.town = "Westlands"
            location_updates.append("town")
        if location_updates:
            mercy.save(using=database, update_fields=location_updates)

    businesses = []
    for county, town in KENYAN_LOCATIONS[:5]:
        biz_slug = slugify(f"{town}-beauty-studio")
        biz, _ = Business.objects.using(database).get_or_create(
            slug=biz_slug,
            defaults={
                "name": f"{town} Beauty & Wellness",
                "business_type": "salon",
                "description": f"Professional beauty and wellness services in {town}, {county}.",
                "image_url": "https://images.unsplash.com/photo-1540555700478-4be289fbecef?auto=format&fit=crop&w=600&q=85",
                "county": county,
                "town": town,
                "status": "approved",
                "is_featured": False,
            },
        )
        businesses.append(biz)
        for weekday in range(6):
            WorkingHours.objects.using(database).get_or_create(
                business=biz,
                weekday=weekday,
                defaults={
                    "is_open": True,
                    "opens_at": time(9, 0),
                    "closes_at": time(17, 0),
                },
            )

    for category_name, services in SERVICE_DATA.items():
        category = Category.objects.using(database).filter(name=category_name).first()
        if not category or not businesses:
            continue
        for index, (name, description, price_min, _price_max, _unused, pricing_type, duration) in enumerate(services):
            slug = slugify(name)
            image_url = SERVICE_IMAGES.get(slug, "")
            owned = Service.objects.using(database).filter(name=name, business__isnull=False).first()
            if owned:
                _ensure_service_image(ServiceImage, database, owned, name, image_url)
                continue

            business = businesses[index % len(businesses)]
            price_max = price_min if pricing_type == "price_range" else None
            defaults = {
                "category": category,
                "slug": slug,
                "description": description,
                "price": price_min,
                "price_min": price_min,
                "price_max": price_max,
                "pricing_type": pricing_type,
                "duration_minutes": duration,
                "is_price_configured": True,
                "is_duration_configured": True,
                "is_available": True,
            }
            service = Service.objects.using(database).filter(name=name, business__isnull=True).first()
            if service:
                service.business = business
                for field, value in defaults.items():
                    setattr(service, field, value)
                service.save(using=database)
            else:
                service = Service.objects.using(database).create(
                    business=business,
                    name=name,
                    **defaults,
                )
            _ensure_service_image(ServiceImage, database, service, name, image_url)

    product_category = Category.objects.using(database).filter(name="Beauty Products & Accessories").first()
    seller = businesses[0] if businesses else mercy
    if product_category and seller:
        for name, description, price, stock, image_url in DEMO_PRODUCTS:
            Product.objects.using(database).get_or_create(
                business=seller,
                slug=slugify(name),
                defaults={
                    "category": product_category,
                    "name": name,
                    "description": description,
                    "price": price,
                    "stock_quantity": stock,
                    "image_url": image_url,
                    "is_active": True,
                },
            )


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0009_service_pricing_fields_business_location"),
    ]

    operations = [
        migrations.RunPython(seed_kenyan_data, migrations.RunPython.noop),
    ]