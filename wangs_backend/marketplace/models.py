import uuid
from datetime import time
from decimal import Decimal
from django.db import models
from django.utils import timezone
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator


class User(AbstractUser):
    class Role(models.TextChoices):
        CUSTOMER = 'CUSTOMER', 'Customer'
        MANUFACTURER = 'MANUFACTURER', 'Manufacturer'
        ADMIN = 'ADMIN', 'Admin'
        COURIER = 'COURIER', 'Courier'

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CUSTOMER)
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    is_phone_verified = models.BooleanField(default=False)
    can_sell = models.BooleanField(
        default=False,
        help_text="Designates whether admin has authorized this user to access 'Sell with Us' and onboard as a seller."
    )
    is_banned = models.BooleanField(
        default=False,
        help_text="Designates whether this account has been banned/suspended by platform admin for policy violations."
    )
    ban_reason = models.TextField(
        blank=True,
        default='',
        help_text="Reason or violation notes recorded by admin."
    )
    banned_at = models.DateTimeField(null=True, blank=True)

    def is_manufacturer(self):
        return self.role == self.Role.MANUFACTURER

    def is_platform_admin(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    def is_authorized_to_sell(self):
        return self.can_sell or self.role == self.Role.MANUFACTURER or self.role == self.Role.ADMIN or self.is_superuser

    def is_courier(self):
        return self.role == self.Role.COURIER

    def is_approved_courier(self):
        if self.role == self.Role.ADMIN or self.is_superuser:
            return True
        if self.role != self.Role.COURIER or getattr(self, 'is_banned', False) or not self.is_active:
            return False
        profile = getattr(self, 'courier_profile', None)
        return bool(profile and profile.status == 'APPROVED' and profile.is_active)


class CustomerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='customer_profile')
    newsletter_subscribed = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Customer: {self.user.username}"


class CourierProfile(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending Approval'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'
        SUSPENDED = 'SUSPENDED', 'Suspended'

    class VehicleType(models.TextChoices):
        BIKE = 'BIKE', 'Motorcycle / Bike'
        SCOOTER = 'SCOOTER', 'Scooter'
        VAN = 'VAN', 'Delivery Van / Car'
        TRUCK = 'TRUCK', 'Mini Truck'
        EV = 'EV', 'Electric Vehicle'
        BICYCLE = 'BICYCLE', 'Bicycle'
        FOOT = 'FOOT', 'Walking / On Foot'

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='courier_profile')
    full_name = models.CharField(max_length=150)
    phone_number = models.CharField(max_length=20, unique=True)
    email = models.EmailField(blank=True, default='')
    courier_company = models.CharField(max_length=150, blank=True, default='Wangs Express Runner')
    vehicle_type = models.CharField(max_length=30, choices=VehicleType.choices, default=VehicleType.BIKE)
    vehicle_number = models.CharField(max_length=50, blank=True, default='')
    service_area_city = models.CharField(max_length=100, default='Kohima')
    address = models.TextField(blank=True, default='')
    identity_document = models.TextField(blank=True, default='', help_text="ID card, driving license, or document photo/base64")
    profile_photo = models.TextField(blank=True, default='', help_text="Courier profile picture photo/base64")

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    is_active = models.BooleanField(default=True)
    rejection_reason = models.TextField(blank=True, default='')
    suspension_reason = models.TextField(blank=True, default='')
    admin_notes = models.TextField(blank=True, default='')

    total_deliveries_completed = models.PositiveIntegerField(default=0)
    last_delivery_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Courier: {self.full_name} ({self.phone_number}) - {self.status}"

    def is_approved(self):
        return self.status == self.Status.APPROVED and self.is_active and not getattr(self.user, 'is_banned', False)


class Address(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='addresses')
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)
    address_line1 = models.CharField(max_length=255)
    address_line2 = models.CharField(max_length=255, blank=True, default='')
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=10)
    landmark = models.CharField(max_length=150, blank=True, default='')
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.full_name} - {self.postal_code}"


class ManufacturerProfile(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending Approval'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'
        SUSPENDED = 'SUSPENDED', 'Suspended'

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='manufacturer_profile')
    business_name = models.CharField(max_length=200, unique=True)
    slug = models.SlugField(max_length=220, unique=True)
    brand_story = models.TextField(blank=True, default='')
    location_district = models.CharField(max_length=100, default='Kohima, Nagaland')
    contact_email = models.EmailField()
    notification_emails = models.JSONField(
        default=list,
        blank=True,
        help_text="Additional email accounts to receive seller order, fulfillment, and admin notifications."
    )
    contact_phone = models.CharField(max_length=20)
    business_address = models.TextField()
    postal_code = models.CharField(max_length=10)

    # Get It Today (Same-Day Fulfilment Configuration)
    same_day_enabled = models.BooleanField(default=False)
    same_day_paused = models.BooleanField(default=False)
    same_day_dispatch_town = models.CharField(max_length=100, blank=True, default='')
    same_day_dispatch_district = models.CharField(max_length=100, blank=True, default='')
    same_day_dispatch_state = models.CharField(max_length=100, blank=True, default='Nagaland')
    same_day_operating_days = models.JSONField(
        default=list,
        blank=True,
        help_text="List of operating weekday integers (0=Monday .. 6=Sunday)"
    )
    same_day_cutoff_time = models.TimeField(
        null=True,
        blank=True,
        help_text="Daily order cutoff time in IST (Asia/Kolkata)"
    )
    same_day_covered_towns = models.JSONField(
        default=list,
        blank=True,
        help_text="List of towns/districts covered for same-day delivery"
    )
    same_day_covered_pincodes = models.JSONField(
        default=list,
        blank=True,
        help_text="List of 6-digit PIN codes covered for same-day delivery"
    )
    
    # Compliance & Food Licensing
    fssai_license_number = models.CharField(max_length=50, blank=True, default='')
    gst_number = models.CharField(max_length=50, blank=True, default='')
    compliance_notes = models.TextField(blank=True, default='')

    # Banking for settlement & Cashfree Easy Split
    bank_account_holder = models.CharField(max_length=150, blank=True, default='')
    bank_account_number = models.CharField(max_length=50, blank=True, default='')
    bank_ifsc_code = models.CharField(max_length=20, blank=True, default='')
    bank_name = models.CharField(max_length=100, blank=True, default='')
    bank_passbook_image = models.TextField(
        blank=True,
        default='',
        help_text="Mandatory photo/scan of bank passbook or cancelled cheque for settlement verification"
    )
    cashfree_vendor_id = models.CharField(
        max_length=100,
        blank=True,
        default='',
        help_text="Cashfree Easy Split Vendor ID for automated direct payout settlements"
    )
    cashfree_vendor_status = models.CharField(
        max_length=50,
        blank=True,
        default='',
        help_text="Cashfree vendor status e.g. ACTIVE, PENDING"
    )

    # Admin approval & commission override
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    commission_rate_override = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(Decimal('0.00')), MaxValueValidator(Decimal('100.00'))],
        help_text="Custom commission rate (%) for this seller. If empty, uses platform default."
    )
    is_verified_producer = models.BooleanField(default=False)
    is_featured = models.BooleanField(
        default=False,
        help_text="Highlight brand in Amazon-style Brand Spotlight carousel & badges."
    )
    tagline = models.CharField(
        max_length=200,
        blank=True,
        default='',
        help_text="Short brand punchline e.g. 'Kohima’s Heritage Wood-Smoked Workshop'"
    )
    brand_badge = models.CharField(
        max_length=60,
        blank=True,
        default='Official Brand Store',
        help_text="Badge e.g. 'Featured Brand' or 'Amazon-style Brand Spotlight'"
    )
    hero_banner = models.TextField(
        blank=True,
        default='',
        help_text="Banner image URL for the brand showcase"
    )
    logo_image = models.TextField(
        blank=True,
        default='',
        help_text="Brand circular logo URL or base64"
    )
    admin_review_notes = models.TextField(blank=True, default='')
    display_priority = models.PositiveIntegerField(
        default=0,
        db_index=True,
        help_text="Admin display priority (higher numbers appear first)."
    )
    is_deleted = models.BooleanField(default=False, db_index=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    deleted_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='deleted_manufacturers'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-display_priority', '-is_featured', 'business_name']

    def __str__(self):
        return f"{self.business_name} ({self.get_status_display()})"

    def get_notification_emails(self):
        """Returns deduplicated list of seller email accounts (primary + additional notification emails)."""
        emails = []
        seen = set()
        candidates = [self.contact_email]
        if isinstance(self.notification_emails, list):
            candidates.extend(self.notification_emails)
        elif isinstance(self.notification_emails, str) and self.notification_emails.strip():
            candidates.extend([e.strip() for e in self.notification_emails.split(',')])
        if self.user_id and getattr(self.user, 'email', None):
            candidates.append(self.user.email)
        for em in candidates:
            clean = (em or '').strip().lower()
            if clean and '@' in clean and clean not in seen:
                seen.add(clean)
                emails.append(clean)
        return emails


class ComplianceDocument(models.Model):
    class DocType(models.TextChoices):
        FSSAI = 'FSSAI_LICENSE', 'FSSAI License'
        GST = 'GST_CERTIFICATE', 'GST Registration'
        ID_PROOF = 'ID_PROOF', 'Identity Proof'
        OTHER = 'OTHER', 'Other Certification'

    manufacturer = models.ForeignKey(ManufacturerProfile, on_delete=models.CASCADE, related_name='documents')
    doc_type = models.CharField(max_length=30, choices=DocType.choices, default=DocType.FSSAI)
    title = models.CharField(max_length=150)
    document_number = models.CharField(max_length=100, blank=True, default='')
    file_url = models.CharField(max_length=500, blank=True, default='')
    is_verified = models.BooleanField(default=False)
    verification_notes = models.TextField(blank=True, default='')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.manufacturer.business_name} - {self.title}"


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    description = models.TextField(blank=True, default='')
    image_url = models.CharField(max_length=500, blank=True, default='')
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['display_order', 'name']

    def __str__(self):
        return self.name


class Product(models.Model):
    class SpiceLevel(models.TextChoices):
        MILD = 'MILD', 'Mild'
        MEDIUM = 'MEDIUM', 'Medium'
        HOT = 'HOT', 'Hot'
        FIERY_KING_CHILLI = 'FIERY_KING_CHILLI', 'Fiery King Chilli (Raja Mircha)'

    class DietaryType(models.TextChoices):
        VEG = 'VEG', 'Veg'
        NON_VEG = 'NON_VEG', 'Non-Veg'

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending Admin Approval'
        APPROVED = 'APPROVED', 'Approved & Active'
        REJECTED = 'REJECTED', 'Rejected'

    manufacturer = models.ForeignKey(ManufacturerProfile, on_delete=models.CASCADE, related_name='products')
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='products')
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=240, unique=True)
    short_description = models.CharField(max_length=300)
    description = models.TextField()
    
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('1.00'), message="Selling price must be at least ₹1.00.")]
    )
    base_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Seller base earnings per unit (Base Price in equation: Base + Commission + Delivery = Customer Price)."
    )
    delivery_charge = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('50.00'),
        help_text="Built-in express courier charge so customer pays zero delivery fee."
    )
    mrp = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    weight_grams = models.PositiveIntegerField(help_text="Net weight in grams (e.g. 200, 250, 400)")
    net_quantity_options = models.JSONField(
        default=list,
        blank=True,
        help_text="Optional list of seller-defined net quantity / pack size options (e.g. [{'label': '500g', 'weight_grams': 500, 'price': '450.00'}])."
    )
    
    spice_level = models.CharField(max_length=25, choices=SpiceLevel.choices, default=SpiceLevel.HOT)
    dietary_type = models.CharField(max_length=20, choices=DietaryType.choices, default=DietaryType.NON_VEG)
    contains_non_veg_substance = models.BooleanField(
        default=False,
        help_text="For veg products: True if it contains animal fat, fish sauce, bone broth, or non-veg ingredients."
    )
    
    ingredients = models.TextField(help_text="Detailed ingredients list (e.g. Smoked Pork, King Chilli, Axone/Fermented Soybean, Bamboo Shoot, Mustard Oil, Salt)")
    allergens = models.CharField(max_length=255, blank=True, default='May contain traces of mustard or fermented soybeans (Axone)')
    storage_instructions = models.TextField(default="Store in a cool, dry place. Keep submerged in oil. Use a dry spoon only.")
    shelf_life = models.CharField(max_length=100, default="9 months from manufacturing")
    
    stock_quantity = models.PositiveIntegerField(default=10)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    is_bestseller = models.BooleanField(default=False)
    is_deal_of_the_day = models.BooleanField(default=False, help_text="Highlight as Deal of the Day (high value for quantity and price)")
    same_day_eligible = models.BooleanField(default=False, help_text="Seller opt-in for Get It Today same-day delivery")
    primary_image_url = models.TextField(blank=True, default='')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_featured', '-is_bestseller', '-created_at']

    def is_in_stock(self):
        return self.stock_quantity > 0

    def is_available_for_sale(self):
        return (
            self.is_active and
            self.status == self.Status.APPROVED and
            self.stock_quantity > 0 and
            self.manufacturer.status == ManufacturerProfile.Status.APPROVED
        )

    def save(self, *args, **kwargs):
        if self.contains_non_veg_substance:
            self.dietary_type = self.DietaryType.NON_VEG
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} ({self.weight_grams}g) - ₹{self.price}"

class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image_url = models.TextField(blank=True, default='')
    alt_text = models.CharField(max_length=200, blank=True, default='')
    is_primary = models.BooleanField(default=False)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['display_order']

    def __str__(self):
        return f"Image for {self.product.title}"


class ProductReview(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    author_name = models.CharField(max_length=120)
    location = models.CharField(max_length=120, blank=True, default='', help_text="Reviewer location (e.g. Bengaluru, Mumbai, Kohima)")
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        default=5
    )
    title = models.CharField(max_length=200, blank=True, default='')
    comment = models.TextField()
    image_url = models.TextField(blank=True, default='', help_text="Optional customer review photo URL or uploaded image data.")
    is_verified_buyer = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.author_name} - {self.rating}★ on {self.product.title}"


class EmailOTP(models.Model):
    class Purpose(models.TextChoices):
        LOGIN = 'LOGIN', 'Customer & User Login'
        REGISTER = 'REGISTER', 'User Registration'
        SELLER = 'SELLER', 'Seller Verification'

    email = models.EmailField()
    otp_code = models.CharField(max_length=6)
    purpose = models.CharField(max_length=20, choices=Purpose.choices, default=Purpose.LOGIN)
    is_used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    class Meta:
        verbose_name = 'Email OTP'
        verbose_name_plural = 'Email OTPs'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['email', 'otp_code', 'is_used']),
        ]

    def is_valid(self):
        from django.utils import timezone
        return not self.is_used and self.expires_at > timezone.now()

    def __str__(self):
        return f"OTP for {self.email} ({self.purpose})"


class CommissionSetting(models.Model):
    default_commission_rate = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal('10.00'),
        help_text="Default manufacturer commission rate (e.g. 10.00 for 10%)"
    )
    customer_platform_fee = models.DecimalField(
        max_digits=6, decimal_places=2, default=Decimal('3.00'),
        help_text="Customer platform fee in INR (e.g. ₹3.00)"
    )
    default_delivery_fee = models.DecimalField(
        max_digits=6, decimal_places=2, default=Decimal('50.00'),
        help_text="Flat delivery fee in INR (e.g. ₹50.00)"
    )
    free_delivery_threshold = models.DecimalField(
        max_digits=8, decimal_places=2, default=Decimal('999.00'),
        help_text="Cart subtotal above which delivery is free"
    )
    allow_seller_registration = models.BooleanField(
        default=False,
        help_text="When True, the 'Sell with Us' button appears in the footer. Controlled by Admin."
    )
    require_mfg_rate_approval = models.BooleanField(
        default=False,
        help_text="Require admin review and approval before manufacturer delivery rates become active."
    )
    return_period_days = models.PositiveIntegerField(
        default=7,
        help_text="Number of days after delivery confirmation before seller earnings become eligible for withdrawal."
    )
    minimum_withdrawal_amount = models.DecimalField(
        max_digits=8, decimal_places=2, default=Decimal('300.00'),
        help_text="Minimum available balance required for a seller to request a withdrawal (₹300.00)."
    )
    minimum_product_price = models.DecimalField(
        max_digits=8, decimal_places=2, default=Decimal('101.00'),
        help_text="Minimum selling price allowed for seller product listings (INR)."
    )
    eligibility_hours = models.PositiveIntegerField(
        default=48,
        help_text="Hours after verified payment capture before seller earnings become eligible for withdrawal (default 48h)."
    )
    same_day_cutoff_time = models.TimeField(
        default=time(18, 0),
        help_text="Platform-wide Get It Today (same-day delivery) daily order cutoff time in IST (default 18:00 / 6:00 PM)."
    )
    support_email = models.EmailField(
        blank=True, default='',
        help_text="Centrally configured customer support email."
    )
    support_phone = models.CharField(
        max_length=30, blank=True, default='',
        help_text="Centrally configured customer support phone."
    )
    support_hours = models.CharField(
        max_length=120, blank=True, default='Mon–Sat, 9:00 AM – 6:00 PM IST',
        help_text="Customer support operating hours."
    )
    returns_policy_text = models.TextField(
        blank=True, default='',
        help_text="Configurable Returns & Refunds policy text (uses default food-marketplace policy when blank)."
    )
    is_maintenance_mode = models.BooleanField(
        default=False,
        help_text="When True, the public storefront shows a maintenance page to visitors. Admins can bypass."
    )
    maintenance_message = models.CharField(
        max_length=300,
        blank=True,
        default="We're currently undergoing scheduled maintenance & pantry inventory updates. We'll be back shortly!"
    )
    orbital_showcase_config = models.JSONField(
        default=dict,
        blank=True,
        help_text="Configuration for the homepage orbital floating product showcase (eyebrow, headline, cta_text, cta_link, is_active, product_ids)."
    )
    effective_from = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    @classmethod
    def get_current(cls):
        current = cls.objects.filter(is_active=True).order_by('-effective_from').first()
        if not current:
            current = cls.objects.create(
                default_commission_rate=Decimal('10.00'),
                customer_platform_fee=Decimal('5.00'),
                default_delivery_fee=Decimal('50.00'),
                free_delivery_threshold=Decimal('999.00')
            )
        return current

    def __str__(self):
        return f"Commission: {self.default_commission_rate}% | Platform Fee: ₹{self.customer_platform_fee} | Delivery: ₹{self.default_delivery_fee}"


class CommissionChangeLog(models.Model):
    changed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    previous_rate = models.DecimalField(max_digits=5, decimal_places=2)
    new_rate = models.DecimalField(max_digits=5, decimal_places=2)
    previous_platform_fee = models.DecimalField(max_digits=6, decimal_places=2)
    new_platform_fee = models.DecimalField(max_digits=6, decimal_places=2)
    previous_delivery_fee = models.DecimalField(max_digits=6, decimal_places=2)
    new_delivery_fee = models.DecimalField(max_digits=6, decimal_places=2)
    reason = models.CharField(max_length=255)
    effective_from = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Commission Change: {self.previous_rate}% -> {self.new_rate}% at {self.created_at}"


class Cart(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='carts')
    session_key = models.CharField(max_length=64, blank=True, null=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def get_items_subtotal(self):
        return sum(item.product.price * item.quantity for item in self.items.all())

    def __str__(self):
        return f"Cart ({self.user.username if self.user else self.session_key})"


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('cart', 'product')

    def get_line_total(self):
        return self.product.price * self.quantity

    def __str__(self):
        return f"{self.quantity}x {self.product.title}"


class Coupon(models.Model):
    class DiscountType(models.TextChoices):
        PERCENTAGE = 'PERCENTAGE', 'Percentage Discount'
        FLAT = 'FLAT', 'Flat Amount Discount'

    code = models.CharField(max_length=30, unique=True)
    discount_type = models.CharField(max_length=15, choices=DiscountType.choices, default=DiscountType.PERCENTAGE)
    value = models.DecimalField(max_digits=6, decimal_places=2)
    min_spend = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('0.00'))
    max_discount_cap = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    valid_until = models.DateTimeField(null=True, blank=True)

    def calculate_discount(self, subtotal):
        if subtotal < self.min_spend or not self.is_active:
            return Decimal('0.00')
        if self.discount_type == self.DiscountType.PERCENTAGE:
            disc = (subtotal * self.value) / Decimal('100.00')
            if self.max_discount_cap and disc > self.max_discount_cap:
                disc = self.max_discount_cap
            return round(disc, 2)
        else:
            return min(self.value, subtotal)


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        CONFIRMED = 'CONFIRMED', 'Confirmed'
        PROCESSING = 'PROCESSING', 'Processing'
        DISPATCHED = 'DISPATCHED', 'Dispatched'
        DELIVERED = 'DELIVERED', 'Delivered'
        CANCELLED = 'CANCELLED', 'Cancelled'
        REFUNDED = 'REFUNDED', 'Refunded'

    class PaymentStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending Payment'
        PAID = 'PAID', 'Payment Received'
        FAILED = 'FAILED', 'Payment Failed'
        REFUNDED = 'REFUNDED', 'Refunded'

    order_number = models.CharField(max_length=32, unique=True, db_index=True)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='orders')
    
    # Customer contact details snapshot
    customer_name = models.CharField(max_length=150)
    customer_email = models.EmailField()
    customer_phone = models.CharField(max_length=20)
    
    # Shipping Address snapshot
    shipping_address_line1 = models.CharField(max_length=255)
    shipping_address_line2 = models.CharField(max_length=255, blank=True, default='')
    shipping_city = models.CharField(max_length=100)
    shipping_state = models.CharField(max_length=100)
    shipping_postal_code = models.CharField(max_length=10)
    
    # Financial breakdown (Snapshotted immutably)
    items_subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    customer_platform_fee = models.DecimalField(max_digits=8, decimal_places=2)
    delivery_fee = models.DecimalField(max_digits=8, decimal_places=2)
    discount_amount = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('0.00'))
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Platform accounting aggregates
    platform_commission_total = models.DecimalField(max_digits=10, decimal_places=2)
    manufacturer_payout_total = models.DecimalField(max_digits=10, decimal_places=2)
    
    coupon_code = models.CharField(max_length=30, blank=True, default='')

    # Rewards and credits redemption
    credits_redeemed = models.PositiveIntegerField(default=0, help_text="Wangs Credits redeemed at checkout")
    credit_discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), help_text="Monetary discount in ₹ from Wangs Credits")
    assigned_courier = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='assigned_deliveries')

    # Statuses
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    payment_status = models.CharField(max_length=20, choices=PaymentStatus.choices, default=PaymentStatus.PENDING)
    payment_method = models.CharField(max_length=30, default='RAZORPAY_TEST')

    dispatch_notes = models.TextField(blank=True, default='')
    courier_partner = models.CharField(max_length=100, blank=True, default='India Post Air Cargo')
    tracking_number = models.CharField(max_length=100, blank=True, default='', help_text="Airway Bill (AWB) or Tracking number")

    class SameDayFeeStatus(models.TextChoices):
        NOT_APPLICABLE = 'NOT_APPLICABLE', 'Not Applicable'
        PENDING_SELLER_QUOTE = 'PENDING_SELLER_QUOTE', 'Pending Seller Delivery Fee Confirmation'
        SELLER_QUOTED = 'SELLER_QUOTED', 'Seller Quoted Delivery Fee'
        CUSTOMER_ACCEPTED = 'CUSTOMER_ACCEPTED', 'Customer Accepted Delivery Fee'
        CUSTOMER_REJECTED = 'CUSTOMER_REJECTED', 'Customer Rejected / Cancelled'

    # Delivery Rate & Logistics Snapshot
    shipping_rate = models.ForeignKey('DeliveryRate', null=True, blank=True, on_delete=models.SET_NULL, related_name='orders')
    shipping_delivery_method = models.CharField(max_length=80, blank=True, default='Standard Delivery')
    shipping_estimated_delivery = models.CharField(max_length=150, blank=True, default='')
    shipping_package_count = models.PositiveIntegerField(default=1)
    shipping_breakdown = models.JSONField(
        default=dict,
        blank=True,
        help_text="Itemized snapshot of manufacturer fulfillment groups, weights, base rate, surcharges, rate versions"
    )
    same_day_fee_status = models.CharField(
        max_length=32,
        choices=SameDayFeeStatus.choices,
        default=SameDayFeeStatus.NOT_APPLICABLE,
        db_index=True,
    )
    same_day_fee_confirmed_at = models.DateTimeField(null=True, blank=True)
    same_day_customer_responded_at = models.DateTimeField(null=True, blank=True)
    same_day_fee_notes = models.CharField(max_length=255, blank=True, default='')
    cashfree_split_data = models.JSONField(
        default=dict,
        blank=True,
        help_text="Cashfree Easy Split vendor allocations and settlement reference"
    )
    payment_captured_at = models.DateTimeField(
        null=True, blank=True,
        help_text="Exact timestamp when online payment capture was verified."
    )
    seller_eligibility_at = models.DateTimeField(
        null=True, blank=True,
        help_text="Timestamp when seller earnings become eligible for withdrawal (default 48h after payment capture)."
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Order #{self.order_number} (₹{self.total_amount})"


class CourierDeliveryScanLog(models.Model):
    class Action(models.TextChoices):
        LOOKUP = 'LOOKUP', 'Order Lookup'
        QR_SCAN = 'QR_SCAN', 'Camera QR Scan'
        DELIVERED = 'DELIVERED', 'Confirmed Delivered'
        STATUS_CHECK = 'STATUS_CHECK', 'Status Check'

    courier = models.ForeignKey(User, on_delete=models.CASCADE, related_name='courier_scan_logs')
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='courier_scan_logs')
    action = models.CharField(max_length=30, choices=Action.choices, default=Action.LOOKUP)
    confirmation_method = models.CharField(max_length=50, default='CAMERA_QR', help_text="CAMERA_QR, MANUAL_SEARCH, DIRECT_CONFIRM")
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, default='')
    notes = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.courier.username} -> {self.order.order_number} ({self.action}) at {self.created_at}"


class OrderItem(models.Model):
    class FulfillmentStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        PACKED = 'PACKED', 'Packed'
        DISPATCHED = 'DISPATCHED', 'Dispatched'
        DELIVERED = 'DELIVERED', 'Delivered'
        CANCELLED = 'CANCELLED', 'Cancelled'

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True, related_name='order_items')
    manufacturer = models.ForeignKey(ManufacturerProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='order_items')
    
    # Snapshots to preserve integrity
    product_title = models.CharField(max_length=200)
    weight_grams = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField()
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Commission rules applied snapshot
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2)
    commission_amount = models.DecimalField(max_digits=10, decimal_places=2)
    manufacturer_payout = models.DecimalField(max_digits=10, decimal_places=2)
    
    fulfillment_status = models.CharField(max_length=20, choices=FulfillmentStatus.choices, default=FulfillmentStatus.PENDING)
    
    def __str__(self):
        return f"{self.quantity}x {self.product_title} in #{self.order.order_number}"


class PaymentTransaction(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        SUCCESS = 'SUCCESS', 'Success'
        FAILED = 'FAILED', 'Failed'
        REFUNDED = 'REFUNDED', 'Refunded'

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='payments')
    provider = models.CharField(max_length=50, default='RAZORPAY_TEST')
    payment_order_id = models.CharField(max_length=100, blank=True, default='')
    transaction_id = models.CharField(max_length=100, blank=True, default='', db_index=True)
    signature = models.CharField(max_length=255, blank=True, default='')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10, default='INR')
    idempotency_key = models.CharField(max_length=100, unique=True)
    raw_payload = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Payment {self.transaction_id} for Order #{self.order.order_number} ({self.status})"


class Refund(models.Model):
    class Status(models.TextChoices):
        REQUESTED = 'REQUESTED', 'Requested'
        APPROVED = 'APPROVED', 'Approved'
        PROCESSED = 'PROCESSED', 'Processed'
        REJECTED = 'REJECTED', 'Rejected'

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='refunds')
    order_item = models.ForeignKey(OrderItem, on_delete=models.SET_NULL, null=True, blank=True)
    payment = models.ForeignKey('Payment', on_delete=models.SET_NULL, null=True, blank=True, related_name='refunds')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    amount_paise = models.BigIntegerField(null=True, blank=True, help_text="Refund amount in integer paise")
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.REQUESTED)
    refund_transaction_id = models.CharField(max_length=100, blank=True, default='')
    provider_refund_reference = models.CharField(max_length=120, blank=True, default='', db_index=True)
    admin_notes = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Refund ₹{self.amount} on #{self.order.order_number} ({self.status})"


class ManufacturerSettlement(models.Model):
    class Status(models.TextChoices):
        UNSETTLED = 'UNSETTLED', 'Unsettled Accrual'
        READY_FOR_SETTLEMENT = 'READY_FOR_SETTLEMENT', 'Ready for Payout Batch'
        PROCESSED = 'PROCESSED', 'Settled / Paid'
        ON_HOLD = 'ON_HOLD', 'On Hold (Compliance Review)'

    settlement_reference = models.CharField(max_length=40, unique=True)
    manufacturer = models.ForeignKey(ManufacturerProfile, on_delete=models.CASCADE, related_name='settlements')
    period_start = models.DateField()
    period_end = models.DateField()
    
    total_sales = models.DecimalField(max_digits=12, decimal_places=2)
    total_commission = models.DecimalField(max_digits=12, decimal_places=2)
    net_payable = models.DecimalField(max_digits=12, decimal_places=2)
    
    status = models.CharField(max_length=25, choices=Status.choices, default=Status.UNSETTLED)
    payout_notes = models.TextField(blank=True, default="Marketplace settlement batch - awaiting provider escrow payout release.")
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Settlement {self.settlement_reference} - {self.manufacturer.business_name} (₹{self.net_payable})"


class AuditLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=100)
    target_model = models.CharField(max_length=100)
    target_id = models.CharField(max_length=100)
    details = models.JSONField(default=dict, blank=True)
    ip_address = models.CharField(max_length=50, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.created_at.strftime('%Y-%m-%d %H:%M:%S')} - {self.action} by {self.user}"


class MaintenanceSubscriber(models.Model):
    email = models.EmailField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.email


class HeroBanner(models.Model):
    title = models.CharField(max_length=200, blank=True, default="The Great Achar Season")
    subtitle = models.TextField(blank=True, default="Authentic Andhra Avakaya & Gongura small-batches straight from Guntur clay vessels.")
    badge_text = models.CharField(max_length=100, blank=True, default="FRESH BATCH LIVE")
    coupon_code = models.CharField(max_length=50, blank=True, default="ACHAR15")
    cta_text = models.CharField(max_length=100, blank=True, default="Shop Now")
    cta_link = models.CharField(max_length=255, default="/products")
    image = models.ImageField(upload_to='banners/', blank=True, null=True)
    image_url = models.TextField(blank=True, default="")
    video = models.FileField(upload_to='banners/videos/', blank=True, null=True)
    video_url = models.TextField(blank=True, default="")
    bg_color = models.CharField(max_length=50, blank=True, default="#9b4100")
    is_image_only = models.BooleanField(default=False, help_text="Display full graphic image without text or button overlays")
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['display_order', '-created_at']

    def __str__(self):
        return self.title


class StorefrontNotice(models.Model):
    text = models.CharField(max_length=300, help_text="Announcement message text")
    highlight = models.CharField(max_length=60, blank=True, default="", help_text="Short highlight badge tag (e.g. 100% Free, Express Local, Free Gift, High Demand)")
    badge_color = models.CharField(max_length=100, blank=True, default="bg-emerald-600 text-white", help_text="Badge color styling class or hex")
    link = models.CharField(max_length=255, blank=True, default="/products", help_text="Destination URL when notice is clicked")
    is_active = models.BooleanField(default=True, help_text="Whether this notice is active on the storefront")
    display_order = models.PositiveIntegerField(default=0, help_text="Sequence order in notice ribbon")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['display_order', '-created_at']

    def __str__(self):
        return f"{self.highlight}: {self.text[:40]}" if self.highlight else self.text[:40]


# -------------------------------------------------------------
# WANGS REWARDS: QR-BASED DELIVERY CONFIRMATION & LOYALTY SYSTEM
# -------------------------------------------------------------

class RewardSettings(models.Model):
    is_enabled = models.BooleanField(default=True, help_text="Master switch for the Wangs Rewards loyalty program")
    credit_value_rupees = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=Decimal('0.10'),
        help_text="Monetary value in ₹ per 1 Wangs Credit (default ₹0.10, i.e. 10 credits = ₹1.00)"
    )
    credits_per_unit = models.PositiveIntegerField(
        default=1,
        help_text="Credits awarded per delivered product unit (default 1)"
    )
    max_redemption_percentage = models.PositiveIntegerField(
        default=100,
        help_text="Maximum percentage of order total that can be discounted using credits (1-100%)"
    )
    max_credits_per_order = models.PositiveIntegerField(
        default=1000,
        help_text="Cap on credits redeemable in a single order"
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Reward Setting'
        verbose_name_plural = 'Reward Settings'

    @classmethod
    def get_settings(cls):
        setting = cls.objects.first()
        if not setting:
            setting = cls.objects.create()
        return setting

    def __str__(self):
        return f"Reward Settings (10 Credits = ₹{self.credit_value_rupees * 10}, Enabled: {self.is_enabled})"


class CustomerRewardWallet(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='reward_wallet')
    balance = models.PositiveIntegerField(default=0, help_text="Current available Wangs Credits (Integer)")
    total_earned = models.PositiveIntegerField(default=0, help_text="Lifetime Wangs Credits earned")
    total_redeemed = models.PositiveIntegerField(default=0, help_text="Lifetime Wangs Credits redeemed")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-balance']

    def __str__(self):
        return f"{self.user.username}'s Wallet ({self.balance} Credits)"


class OrderUnit(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending Dispatch'
        DISPATCHED = 'DISPATCHED', 'Dispatched'
        DELIVERED = 'DELIVERED', 'Delivered'
        CANCELLED = 'CANCELLED', 'Cancelled'
        REFUNDED = 'REFUNDED', 'Refunded'

    unit_uid = models.CharField(max_length=64, unique=True, db_index=True, help_text="Unique unit identifier (e.g. WNG-U-...)")
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='units')
    order_item = models.ForeignKey(OrderItem, on_delete=models.CASCADE, related_name='units')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True, related_name='order_units')
    customer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='purchased_units')
    unit_index = models.PositiveIntegerField(default=1, help_text="Index of this unit within the line item (e.g. 1 of 3)")
    product_title = models.CharField(max_length=255)
    weight_grams = models.PositiveIntegerField(default=250)

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    is_delivered = models.BooleanField(default=False, db_index=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    reward_awarded = models.BooleanField(default=False, db_index=True, help_text="True if 1 Wangs Credit has been awarded for this unit")
    reward_awarded_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'order_item', 'unit_index']
        unique_together = ('order_item', 'unit_index')

    def __str__(self):
        return f"Unit #{self.unit_uid} - {self.product_title} (#{self.order.order_number})"

    def get_confirmation_source_display(self):
        sources = set(self.confirmations.values_list('confirmation_source', flat=True))
        if 'CUSTOMER_QR' in sources and 'COURIER' in sources:
            return 'Both Confirmed'
        elif 'CUSTOMER_QR' in sources:
            return 'Customer QR Scan'
        elif 'COURIER' in sources:
            return 'Courier Confirmation'
        elif 'ADMIN' in sources:
            return 'Admin Confirmation'
        return 'Pending'


class ProductQRCode(models.Model):
    unit = models.OneToOneField(OrderUnit, on_delete=models.CASCADE, related_name='qr_code')
    token = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
        help_text="Cryptographically secure, unpredictable token printed on packaging"
    )
    is_claimed = models.BooleanField(default=False, db_index=True, help_text="True if claimed via customer QR scan")
    claimed_at = models.DateTimeField(null=True, blank=True)
    claimed_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='claimed_qrs')

    is_revoked = models.BooleanField(default=False)
    revoked_reason = models.CharField(max_length=255, blank=True, default='')
    revoked_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"QR {self.token} for Unit {self.unit.unit_uid}"


class DeliveryConfirmation(models.Model):
    class Source(models.TextChoices):
        CUSTOMER_QR = 'CUSTOMER_QR', 'Customer QR Scan'
        COURIER = 'COURIER', 'Courier Confirmation'
        ADMIN = 'ADMIN', 'Admin Confirmation'

    unit = models.ForeignKey(OrderUnit, on_delete=models.CASCADE, related_name='confirmations')
    confirmation_source = models.CharField(max_length=20, choices=Source.choices)
    confirmed_by_user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='delivery_confirmations')
    confirmed_by_courier_name = models.CharField(max_length=150, blank=True, default='')
    timestamp = models.DateTimeField(default=timezone.now)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, default='')
    notes = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.get_confirmation_source_display()} for Unit #{self.unit.unit_uid} at {self.timestamp}"


class RewardTransaction(models.Model):
    class Type(models.TextChoices):
        EARN = 'EARN', 'Earned via Delivery Confirmation'
        REDEEM = 'REDEEM', 'Redeemed at Checkout'
        REVERSAL = 'REVERSAL', 'Refund / Cancellation Reversal'
        ADMIN_ADJUSTMENT = 'ADMIN_ADJUSTMENT', 'Admin Manual Correction'

    wallet = models.ForeignKey(CustomerRewardWallet, on_delete=models.CASCADE, related_name='transactions')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reward_transactions')
    transaction_type = models.CharField(max_length=20, choices=Type.choices)
    credits = models.IntegerField(help_text="Positive for additions, negative for deductions")
    balance_after = models.PositiveIntegerField()
    unit = models.ForeignKey(OrderUnit, null=True, blank=True, on_delete=models.SET_NULL, related_name='reward_transactions')
    order = models.ForeignKey(Order, null=True, blank=True, on_delete=models.SET_NULL, related_name='reward_transactions')
    description = models.CharField(max_length=255)
    performed_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='authorized_reward_actions')
    audit_reason = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} {self.credits:+d} ({self.transaction_type})"


class SuspiciousScanLog(models.Model):
    token_attempted = models.CharField(max_length=100)
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='suspicious_scans')
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, default='')
    reason = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Suspicious Scan: {self.token_attempted} - {self.reason}"


# =============================================================================
# DELIVERY & SHIPPING MANAGEMENT MODELS
# =============================================================================

class CourierService(models.Model):
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=50, unique=True, help_text="e.g. SWIFTZONE, BLUEDART, INDIAPOST, BUS_SUMO")
    description = models.TextField(blank=True, default='')
    pickup_origin = models.CharField(max_length=100, default='Kohima')
    pickup_charge = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('0.00'))
    tracking_url_template = models.CharField(max_length=255, blank=True, default='')
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['display_order', 'name']

    def __str__(self):
        return f"{self.name} ({self.code})"


class DeliveryZone(models.Model):
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=60, unique=True, help_text="e.g. KOHIMA_LOCAL, DIMAPUR_CHUMOUKEDIMA, NORTH_EAST")
    description = models.TextField(blank=True, default='')
    state = models.CharField(max_length=100, default='Nagaland')
    cities = models.JSONField(
        default=list,
        blank=True,
        help_text="List of matching cities/towns in lowercase/trimmed format, e.g. ['kohima']"
    )
    postal_codes = models.JSONField(
        default=list,
        blank=True,
        help_text="List of matching PIN codes or prefixes, e.g. ['797001', '797002']"
    )
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['display_order', 'name']

    def __str__(self):
        return f"{self.name} ({self.code})"

    def matches_location(self, postal_code=None, city=None, state=None):
        """Check if destination city or postal code matches this zone."""
        postal_code = (postal_code or '').strip()
        city = (city or '').strip().lower()
        state = (state or '').strip().lower()

        if postal_code and self.postal_codes:
            for pin in self.postal_codes:
                pin_clean = str(pin).strip()
                if postal_code == pin_clean or postal_code.startswith(pin_clean):
                    return True

        if city and self.cities:
            for c in self.cities:
                if str(c).strip().lower() in city or city in str(c).strip().lower():
                    return True

        return False


class DeliveryRate(models.Model):
    class Scope(models.TextChoices):
        ADMIN_DEFAULT = 'ADMIN_DEFAULT', 'Admin Platform Default'
        ZONE_DEFAULT = 'ZONE_DEFAULT', 'Admin Zone Default'
        MANUFACTURER_ZONE = 'MANUFACTURER_ZONE', 'Manufacturer Zone/Destination Rate'
        PRODUCT_SPECIFIC = 'PRODUCT_SPECIFIC', 'Product-Specific Rate'

    class DeliveryMethod(models.TextChoices):
        STANDARD = 'STANDARD', 'Standard Delivery (1-2 business days)'
        SAME_DAY = 'SAME_DAY', 'Same-Day Delivery'
        EXPRESS = 'EXPRESS', 'Express Air Cargo'
        BUS_SUMO = 'BUS_SUMO', 'Bus / Sumo Regional Service'

    class ApprovalStatus(models.TextChoices):
        APPROVED = 'APPROVED', 'Approved & Active'
        PENDING = 'PENDING', 'Pending Admin Approval'
        REJECTED = 'REJECTED', 'Rejected'

    title = models.CharField(max_length=200, blank=True, default='')
    scope = models.CharField(max_length=30, choices=Scope.choices, default=Scope.ADMIN_DEFAULT)
    
    courier = models.ForeignKey(CourierService, on_delete=models.SET_NULL, null=True, blank=True, related_name='delivery_rates')
    zone = models.ForeignKey(DeliveryZone, on_delete=models.SET_NULL, null=True, blank=True, related_name='delivery_rates')
    manufacturer = models.ForeignKey(ManufacturerProfile, on_delete=models.CASCADE, null=True, blank=True, related_name='delivery_rates')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, null=True, blank=True, related_name='delivery_rates')
    
    delivery_method = models.CharField(max_length=30, choices=DeliveryMethod.choices, default=DeliveryMethod.STANDARD)
    is_locked = models.BooleanField(
        default=False,
        help_text="Locked by Admin. When locked, manufacturers cannot edit, override, or delete this rate."
    )
    is_active = models.BooleanField(default=True)
    approval_status = models.CharField(max_length=20, choices=ApprovalStatus.choices, default=ApprovalStatus.APPROVED)
    rejection_reason = models.TextField(blank=True, default='')

    # Pricing & Package parameters
    base_rate = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal('0.00'),
        help_text="Base charge per package"
    )
    per_package_rate = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal('0.00'),
        help_text="Per-package rate applied per fulfillment box"
    )
    max_items_per_package = models.PositiveIntegerField(
        default=4,
        help_text="Maximum units of standard pickle containers that fit safely into 1 package box"
    )
    max_weight_per_package_grams = models.PositiveIntegerField(
        default=1500,
        help_text="Maximum weight capacity per package box before requiring an additional box"
    )
    included_weight_grams = models.PositiveIntegerField(
        default=1000,
        help_text="Weight included in base charge (e.g. 1000g = first 1 kg)"
    )
    additional_weight_rate = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal('6.00'),
        help_text="Charge for each additional weight step above included weight (e.g. ₹6.00)"
    )
    additional_weight_step_grams = models.PositiveIntegerField(
        default=100,
        help_text="Step size in grams for additional weight charge (e.g. ₹6 for every 100g or part thereof)"
    )
    
    # Free Delivery & Promotions
    is_free_delivery = models.BooleanField(default=False)
    min_order_amount_for_free_delivery = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True,
        help_text="Subtotal threshold above which customer pays zero delivery"
    )

    # Cutoff times & Schedules
    same_day_cutoff_time = models.TimeField(
        null=True, blank=True,
        help_text="Order placement cutoff for same-day delivery (e.g. 12:30 PM)"
    )
    scheduled_days_of_week = models.JSONField(
        default=list,
        blank=True,
        help_text="Scheduled delivery days for single packages (e.g. ['MON', 'WED', 'FRI'])"
    )
    min_packages_for_anyday = models.PositiveIntegerField(
        default=2,
        help_text="Minimum packages required to deliver on any day instead of fixed weekly schedule"
    )
    estimated_delivery_days_min = models.PositiveIntegerField(default=1)
    estimated_delivery_days_max = models.PositiveIntegerField(default=2)
    estimated_delivery_note = models.CharField(max_length=200, blank=True, default='')

    # Versioning & Audit
    version = models.PositiveIntegerField(default=1)
    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='created_delivery_rates')
    updated_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='updated_delivery_rates')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_locked', '-created_at']

    def __str__(self):
        lock_str = " [ADMIN LOCKED]" if self.is_locked else ""
        return f"{self.title or self.get_scope_display()} - {self.get_delivery_method_display()} (₹{self.base_rate}){lock_str}"

    def calculate_weight_surcharge(self, weight_grams):
        """Calculates weight surcharge above included_weight_grams."""
        if weight_grams <= self.included_weight_grams or self.additional_weight_rate <= Decimal('0.00'):
            return Decimal('0.00')
        extra_grams = weight_grams - self.included_weight_grams
        step = max(1, self.additional_weight_step_grams)
        # Part thereof: integer ceiling division
        num_steps = (extra_grams + step - 1) // step
        return Decimal(str(num_steps)) * self.additional_weight_rate


class ShippingPromotion(models.Model):
    class PromoType(models.TextChoices):
        FREE_SHIPPING = 'FREE_SHIPPING', 'Free Shipping'
        FLAT_DISCOUNT = 'FLAT_DISCOUNT', 'Flat Shipping Discount'
        PERCENT_DISCOUNT = 'PERCENT_DISCOUNT', 'Percentage Shipping Discount'

    name = models.CharField(max_length=150)
    promo_type = models.CharField(max_length=30, choices=PromoType.choices, default=PromoType.FREE_SHIPPING)
    discount_value = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    min_spend = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    zone = models.ForeignKey(DeliveryZone, null=True, blank=True, on_delete=models.CASCADE, related_name='promotions')
    is_active = models.BooleanField(default=True)
    start_date = models.DateTimeField(null=True, blank=True)
    end_date = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Promotion: {self.name} ({self.promo_type})"


# -------------------------------------------------------------
# WANGS.IN MARKETPLACE PAYMENT INFRASTRUCTURE & SETTLEMENT MODELS
# -------------------------------------------------------------

class Payment(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        INITIATED = 'INITIATED', 'Initiated'
        AUTHORIZED = 'AUTHORIZED', 'Authorized'
        CAPTURED = 'CAPTURED', 'Captured'
        FAILED = 'FAILED', 'Failed'
        CANCELLED = 'CANCELLED', 'Cancelled'
        REFUNDED = 'REFUNDED', 'Refunded'
        PARTIALLY_REFUNDED = 'PARTIALLY_REFUNDED', 'Partially Refunded'

    # Internal payment ID e.g. "PAY-20261116-XXXXXX"
    payment_id = models.CharField(max_length=64, unique=True, db_index=True)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='payment_records')
    customer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='payments')
    payment_provider = models.CharField(max_length=50, default='PAYU', db_index=True)
    provider_payment_id = models.CharField(max_length=120, blank=True, default='', db_index=True)
    provider_order_id = models.CharField(max_length=120, blank=True, default='', db_index=True)
    amount_paise = models.BigIntegerField(help_text="Transaction amount in integer paise (e.g. ₹1000.00 = 100000 paise)")
    currency = models.CharField(max_length=10, default='INR')
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.PENDING, db_index=True)
    payment_method = models.CharField(max_length=50, blank=True, default='')
    verification_timestamp = models.DateTimeField(null=True, blank=True)
    gateway_settlement_schedule = models.CharField(max_length=60, blank=True, default='T+2 Domestic (0% displayed fee)')
    gateway_settlement_date = models.DateTimeField(null=True, blank=True)
    gateway_settlement_reference = models.CharField(max_length=120, blank=True, default='', db_index=True)
    gateway_settlement_status = models.CharField(max_length=30, blank=True, default='PENDING')
    idempotency_key = models.CharField(max_length=120, unique=True, null=True, blank=True)
    raw_response = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    @property
    def amount_in_rupees(self):
        return (Decimal(self.amount_paise) / Decimal('100.00')).quantize(Decimal('0.01'))

    def __str__(self):
        return f"Payment {self.payment_id} - Order #{self.order.order_number} ({self.status}) - ₹{self.amount_in_rupees}"


class SellerPaymentProfile(models.Model):
    class KYCStatus(models.TextChoices):
        NOT_SUBMITTED = 'NOT_SUBMITTED', 'Not Submitted'
        PENDING = 'PENDING', 'Pending Verification'
        VERIFIED = 'VERIFIED', 'Verified'
        REJECTED = 'REJECTED', 'Rejected'

    class BankVerificationStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        VERIFIED = 'VERIFIED', 'Verified'
        FAILED = 'FAILED', 'Failed'

    class OnboardingStatus(models.TextChoices):
        INCOMPLETE = 'INCOMPLETE', 'Incomplete'
        PENDING_APPROVAL = 'PENDING_APPROVAL', 'Pending Approval'
        ACTIVE = 'ACTIVE', 'Active'
        SUSPENDED = 'SUSPENDED', 'Suspended'

    seller = models.OneToOneField(ManufacturerProfile, on_delete=models.CASCADE, related_name='payment_profile')
    payment_provider = models.CharField(max_length=50, default='PAYU')
    provider_merchant_id = models.CharField(
        max_length=100,
        blank=True,
        default='',
        help_text="Child merchant / vendor ID on PayU or partner gateway for split settlement"
    )
    kyc_status = models.CharField(max_length=30, choices=KYCStatus.choices, default=KYCStatus.PENDING)
    bank_verification_status = models.CharField(
        max_length=30,
        choices=BankVerificationStatus.choices,
        default=BankVerificationStatus.PENDING
    )
    onboarding_status = models.CharField(
        max_length=30,
        choices=OnboardingStatus.choices,
        default=OnboardingStatus.INCOMPLETE
    )
    payout_eligibility = models.BooleanField(
        default=False,
        help_text="True if seller meets compliance, KYC and bank verification for payout releases"
    )
    provider_metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Provider registration response metadata, risk scores, webhook status (never sensitive bank info)"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Payment Profile: {self.seller.business_name} ({self.onboarding_status})"


class Commission(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='commissions')
    seller = models.ForeignKey(ManufacturerProfile, on_delete=models.CASCADE, related_name='commissions')
    product_subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    product_subtotal_paise = models.BigIntegerField(default=0)
    commission_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('10.00'),
        help_text="Snapshot of platform commission rate (e.g. 10.00 for 10%)"
    )
    commission_amount = models.DecimalField(max_digits=12, decimal_places=2)
    commission_amount_paise = models.BigIntegerField(default=0)
    seller_payable_amount = models.DecimalField(max_digits=12, decimal_places=2)
    seller_payable_paise = models.BigIntegerField(default=0)
    calculation_timestamp = models.DateTimeField(auto_now_add=True)
    is_b2b = models.BooleanField(default=False)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['-calculation_timestamp']

    def __str__(self):
        return f"Commission Order #{self.order.order_number} - {self.seller.business_name} (₹{self.commission_amount})"


class SellerAllocation(models.Model):
    class TransferStatus(models.TextChoices):
        NOT_ELIGIBLE = 'NOT_ELIGIBLE', 'Not Eligible'
        PENDING = 'PENDING', 'Pending Settlement'
        ON_HOLD = 'ON_HOLD', 'On Hold'
        PROCESSING = 'PROCESSING', 'Processing'
        SETTLED = 'SETTLED', 'Settled'
        FAILED = 'FAILED', 'Failed'
        REVERSED = 'REVERSED', 'Reversed'

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='seller_allocations')
    seller = models.ForeignKey(ManufacturerProfile, on_delete=models.CASCADE, related_name='allocations')
    gross_allocated_amount = models.DecimalField(max_digits=12, decimal_places=2)
    gross_allocated_paise = models.BigIntegerField(default=0)
    commission_deducted = models.DecimalField(max_digits=12, decimal_places=2)
    commission_deducted_paise = models.BigIntegerField(default=0)
    net_seller_amount = models.DecimalField(max_digits=12, decimal_places=2)
    net_seller_paise = models.BigIntegerField(default=0)
    transfer_status = models.CharField(
        max_length=30,
        choices=TransferStatus.choices,
        default=TransferStatus.PENDING,
        db_index=True
    )
    provider_transfer_reference = models.CharField(max_length=120, blank=True, default='', db_index=True)
    notes = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Allocation #{self.order.order_number} - {self.seller.business_name}: ₹{self.net_seller_amount} ({self.transfer_status})"


class Settlement(models.Model):
    class Status(models.TextChoices):
        NOT_ELIGIBLE = 'NOT_ELIGIBLE', 'Not Eligible'
        PENDING = 'PENDING', 'Pending'
        ON_HOLD = 'ON_HOLD', 'On Hold'
        PROCESSING = 'PROCESSING', 'Processing'
        SETTLED = 'SETTLED', 'Settled'
        FAILED = 'FAILED', 'Failed'
        REVERSED = 'REVERSED', 'Reversed'

    settlement_reference = models.CharField(max_length=64, unique=True, db_index=True)
    seller = models.ForeignKey(ManufacturerProfile, on_delete=models.CASCADE, related_name='provider_settlements')
    related_order = models.ForeignKey(Order, null=True, blank=True, on_delete=models.SET_NULL, related_name='order_settlements')
    settlement_amount = models.DecimalField(max_digits=12, decimal_places=2)
    settlement_amount_paise = models.BigIntegerField(default=0)
    settlement_status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True
    )
    provider_settlement_reference = models.CharField(max_length=120, blank=True, default='', db_index=True)
    settlement_date = models.DateTimeField(null=True, blank=True)
    failure_reason = models.TextField(blank=True, default='')
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Settlement {self.settlement_reference} - {self.seller.business_name}: ₹{self.settlement_amount} ({self.settlement_status})"


class WebhookEvent(models.Model):
    class ProcessingStatus(models.TextChoices):
        RECEIVED = 'RECEIVED', 'Received'
        PROCESSED = 'PROCESSED', 'Processed'
        FAILED = 'FAILED', 'Failed'
        IGNORED = 'IGNORED', 'Ignored'

    provider = models.CharField(max_length=50, default='PAYU', db_index=True)
    event_id = models.CharField(max_length=120, unique=True, db_index=True)
    event_type = models.CharField(max_length=100, db_index=True)
    related_payment = models.ForeignKey(
        Payment,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='webhook_events'
    )
    related_settlement = models.ForeignKey(
        Settlement,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='webhook_events'
    )
    payload = models.JSONField(default=dict, blank=True)
    processing_status = models.CharField(
        max_length=30,
        choices=ProcessingStatus.choices,
        default=ProcessingStatus.RECEIVED,
        db_index=True
    )
    error_message = models.TextField(blank=True, default='')
    received_timestamp = models.DateTimeField(auto_now_add=True)
    processed_timestamp = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-received_timestamp']

    def __str__(self):
        return f"WebhookEvent {self.provider} [{self.event_type}] {self.event_id} ({self.processing_status})"


# -------------------------------------------------------------
# WANGS SELLER LEDGER, BALANCES & WITHDRAWAL WORKFLOW MODELS
# -------------------------------------------------------------

class SellerBalance(models.Model):
    seller = models.OneToOneField(ManufacturerProfile, on_delete=models.CASCADE, related_name='financial_balance')
    pending_earnings = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal('0.00'),
        help_text="Delivered or paid earnings within return period / awaiting settlement eligibility."
    )
    available_balance = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal('0.00'),
        help_text="Eligible earnings available for withdrawal request."
    )
    withdrawal_processing = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal('0.00'),
        help_text="Amounts atomically reserved for submitted/approved withdrawal requests."
    )
    total_withdrawn = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal('0.00'),
        help_text="Total amounts successfully paid out to the seller."
    )
    reversed_adjusted = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal('0.00'),
        help_text="Refunds, chargebacks, and financial corrections."
    )
    total_lifetime_earnings = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal('0.00'),
        help_text="Cumulative net seller earnings across all verified orders."
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(available_balance__gte=Decimal('0.00')), name='seller_balance_available_non_negative'),
            models.CheckConstraint(condition=models.Q(withdrawal_processing__gte=Decimal('0.00')), name='seller_balance_processing_non_negative'),
        ]

    def __str__(self):
        return f"Balance({self.seller.business_name}): Avail ₹{self.available_balance} | Pending ₹{self.pending_earnings}"


class SellerFinancialLedger(models.Model):
    class TransactionType(models.TextChoices):
        ORDER_EARNING = 'ORDER_EARNING', 'Order Product Earning'
        DELIVERY_ALLOCATION = 'DELIVERY_ALLOCATION', 'Delivery Charge Allocation'
        ELIGIBILITY_RELEASE = 'ELIGIBILITY_RELEASE', 'Return Period Eligibility Release'
        WITHDRAWAL_RESERVE = 'WITHDRAWAL_RESERVE', 'Withdrawal Balance Reserved'
        WITHDRAWAL_RELEASE = 'WITHDRAWAL_RELEASE', 'Withdrawal Reserve Released'
        WITHDRAWAL_PAID = 'WITHDRAWAL_PAID', 'Withdrawal Payout Completed'
        REFUND_REVERSAL = 'REFUND_REVERSAL', 'Refund / Chargeback Reversal'
        ADMIN_ADJUSTMENT = 'ADMIN_ADJUSTMENT', 'Admin Financial Adjustment'

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        POSTED = 'POSTED', 'Posted'
        RESERVED = 'RESERVED', 'Reserved'
        COMPLETED = 'COMPLETED', 'Completed'
        REVERSED = 'REVERSED', 'Reversed'

    seller = models.ForeignKey(ManufacturerProfile, on_delete=models.CASCADE, related_name='ledger_entries')
    order = models.ForeignKey(Order, on_delete=models.SET_NULL, null=True, blank=True, related_name='seller_ledger_entries')
    order_item = models.ForeignKey(OrderItem, on_delete=models.SET_NULL, null=True, blank=True, related_name='ledger_entries')
    payment = models.ForeignKey(Payment, on_delete=models.SET_NULL, null=True, blank=True, related_name='seller_ledger_entries')
    transaction_reference = models.CharField(max_length=80, unique=True, db_index=True)
    transaction_type = models.CharField(max_length=32, choices=TransactionType.choices, db_index=True)

    product_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    commission_deduction = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    delivery_allocation = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    refund_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    adjustment_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    signed_amount = models.DecimalField(max_digits=12, decimal_places=2)

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.POSTED, db_index=True)
    description = models.TextField(blank=True, default='')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_ledger_entries')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise ValueError("SellerFinancialLedger entries are immutable and cannot be modified.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("SellerFinancialLedger entries are immutable and cannot be deleted.")

    def __str__(self):
        return f"Ledger {self.transaction_reference} ({self.transaction_type}: ₹{self.signed_amount})"


class SellerWithdrawal(models.Model):
    class Status(models.TextChoices):
        REQUESTED = 'REQUESTED', 'Requested'
        UNDER_REVIEW = 'UNDER_REVIEW', 'Under Review'
        APPROVED = 'APPROVED', 'Approved'
        PROCESSING = 'PROCESSING', 'Processing'
        PAID = 'PAID', 'Paid'
        REJECTED = 'REJECTED', 'Rejected'
        FAILED = 'FAILED', 'Failed'
        CANCELLED = 'CANCELLED', 'Cancelled'

    request_reference = models.CharField(max_length=64, unique=True, db_index=True)
    seller = models.ForeignKey(ManufacturerProfile, on_delete=models.CASCADE, related_name='withdrawals')
    requested_amount = models.DecimalField(
        max_digits=12, decimal_places=2,
        validators=[MinValueValidator(Decimal('300.00'))]
    )
    available_balance_snapshot = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    bank_verification_status_snapshot = models.CharField(max_length=30, blank=True, default='PENDING')
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.REQUESTED, db_index=True)

    seller_notes = models.TextField(blank=True, default='')
    admin_internal_note = models.TextField(blank=True, default='')
    rejection_reason = models.TextField(blank=True, default='')

    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_withdrawals')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    payout_provider = models.CharField(max_length=50, default='RAZORPAY_ROUTE_SANDBOX')
    provider_payout_reference = models.CharField(max_length=120, blank=True, default='', db_index=True)
    bank_reference = models.CharField(max_length=120, blank=True, default='')
    failure_reason = models.TextField(blank=True, default='')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.request_reference} - {self.seller.business_name} (₹{self.requested_amount} · {self.status})"


class FinancialAuditLog(models.Model):
    actor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='financial_audit_logs')
    action = models.CharField(max_length=80, db_index=True)
    target_model = models.CharField(max_length=60, db_index=True)
    target_id = models.CharField(max_length=64, db_index=True)
    seller = models.ForeignKey(ManufacturerProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='financial_audit_logs')
    withdrawal = models.ForeignKey(SellerWithdrawal, on_delete=models.SET_NULL, null=True, blank=True, related_name='audit_logs')
    reason = models.TextField(blank=True, default='')
    previous_state = models.JSONField(default=dict, blank=True)
    new_state = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise ValueError("FinancialAuditLog entries are immutable and cannot be modified.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("FinancialAuditLog entries are immutable and cannot be deleted.")

    def __str__(self):
        return f"FinancialAudit[{self.action}] {self.target_model}#{self.target_id}"


class OrderComplaint(models.Model):
    class IssueCategory(models.TextChoices):
        DAMAGED = 'DAMAGED', 'Damaged Product'
        DEFECTIVE_SPOILED = 'DEFECTIVE_SPOILED', 'Defective or Spoiled Product'
        EXPIRED = 'EXPIRED', 'Expired Product'
        INCORRECT_MISSING = 'INCORRECT_MISSING', 'Incorrect or Missing Product'
        OTHER = 'OTHER', 'Other Issue'

    class Status(models.TextChoices):
        SUBMITTED = 'SUBMITTED', 'Submitted'
        UNDER_REVIEW = 'UNDER_REVIEW', 'Under Review'
        EVIDENCE_REQUESTED = 'EVIDENCE_REQUESTED', 'Additional Evidence Requested'
        REFUND_APPROVED = 'REFUND_APPROVED', 'Refund Approved'
        REPLACEMENT_APPROVED = 'REPLACEMENT_APPROVED', 'Replacement Approved'
        REJECTED = 'REJECTED', 'Rejected'
        RESOLVED = 'RESOLVED', 'Resolved'

    complaint_reference = models.CharField(max_length=64, unique=True, db_index=True)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='complaints')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='order_complaints')

    customer_name = models.CharField(max_length=150)
    registered_email = models.EmailField()
    contact_number = models.CharField(max_length=25)
    product_name = models.CharField(max_length=200)
    issue_category = models.CharField(max_length=32, choices=IssueCategory.choices, default=IssueCategory.DAMAGED)
    description = models.TextField()
    supporting_images = models.JSONField(default=list, blank=True)

    status = models.CharField(max_length=32, choices=Status.choices, default=Status.SUBMITTED, db_index=True)
    admin_notes = models.TextField(blank=True, default='')
    rejection_reason = models.TextField(blank=True, default='')
    refund_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))

    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_complaints')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.complaint_reference} - #{self.order.order_number} ({self.status})"






