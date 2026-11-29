from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    RegisterView, LoginView, CurrentUserView, AddressViewSet,
    SendEmailOTPView, VerifyEmailOTPView, ResetPasswordView, RequestSellerAccessView,
    BrandListView, BrandDetailView,
    CategoryViewSet, ProductViewSet, check_pincode_serviceability,
    CartView, CheckoutQuoteView, CreateOrderView, VerifyPaymentView,
    CashfreePaymentStatusView, CashfreeWebhookView,
    OrderLookupView, CustomerOrdersView,
    DeliveryOrderLookupView, DeliveryOrderMarkDeliveredView, DeliveryActiveOrdersView,
    CourierRegisterView, CourierLoginView, CourierProfileView,
    CourierForgotPasswordView, CourierResetPasswordView,
    AdminCourierListView, AdminCourierDetailView, AdminCourierApproveView,
    AdminCourierRejectView, AdminCourierSuspendView, AdminCourierReactivateView,
    AdminCourierAssignOrderView, AdminCourierStatsView,
    ManufacturerRegisterView, ManufacturerProfileView, ManufacturerProductViewSet,
    ManufacturerOrdersView, ManufacturerFinancialsView, SellerRulesPDFView,
    AdminMetricsView, AdminManufacturerViewSet, AdminProductViewSet,
    AdminOrderViewSet, AdminCommissionView, AdminSettlementsView, AdminAuditLogsView,
    AdminUserViewSet, AdminSellerRequestView, PlatformSettingsView, AdminToggleSellerRegistrationView,
    AdminToggleMaintenanceModeView, MaintenanceNotifyView, AdminMaintenanceSubscribersView,
    AdminResearchReportView, HeroBannerViewSet, AdminHeroBannerViewSet,
    AdminCategoryViewSet, PublicNotificationView,
    PublicStorefrontNoticeView, AdminStorefrontNoticeViewSet, AdminOrbitalShowcaseView,
    CustomerRewardWalletView, CustomerRewardScanView, CustomerRewardVerifyTokenView,
    AdminRewardOverviewView, AdminRewardQRListView, AdminRewardPrintLabelsView,
    AdminRewardSettingsView, AdminRewardRevokeQRView, AdminRewardAdjustBalanceView,
    AdminRewardSuspiciousLogsView, AdminRewardExportTransactionsView,
    PublicCommunityReviewsView, ProductImageServeView, BrandImageServeView,
    CheckoutShippingQuoteView,
    AdminDeliveryOverviewView, AdminCourierServiceListCreateView, AdminCourierServiceDetailView,
    AdminDeliveryZoneListCreateView, AdminDeliveryZoneDetailView,
    AdminDeliveryRateListCreateView, AdminDeliveryRateDetailView,
    AdminDeliveryRateToggleLockView, AdminDeliveryRateApproveView,
    AdminApplyPresetsView, AdminShippingPromotionListCreateView,
    AdminShippingPromotionDetailView, AdminToggleMfgRateApprovalRequirementView,
    ManufacturerDeliveryRateListCreateView, ManufacturerDeliveryRateDetailView,
    ManufacturerDeliveryQuotePreviewView, ManufacturerShippingHistoryView,
    GetItTodayProductsView, GetItTodayDetectLocationView, ManufacturerSameDaySettingsView,
    PaymentCreateOrderView, PaymentVerifyUnifiedView, PaymentWebhookUnifiedView,
    PaymentStatusDetailView, SellerPaymentProfileView, SellerSettlementsView,
    SellerTransactionsView, AdminPaymentsOverviewView, AdminCommissionsOverviewView,
    AdminSettlementsOverviewView,
    AdminPaymentRequestListView, AdminPaymentRequestDetailView,
    AdminPaymentRequestApproveView, AdminPaymentRequestRejectView,
    AdminPaymentRequestReviewView,
    SellerEarningsOverviewView, SellerWithdrawalCreateView,
    AdminSellerEarningsListView, AdminSellerEarningsDetailView,
    DeleteMyAccountView,
    CustomerComplaintView, AdminComplaintListView, AdminComplaintActionView,
    ManufacturerSameDayFeeView, CustomerSameDayFeeDecisionView, AdminSameDayRequestsView,
    AdminReviewsView, ManufacturerReviewsView, AdminClearOrdersDataView
)

router = DefaultRouter()
router.register(r'addresses', AddressViewSet, basename='address')
router.register(r'categories', CategoryViewSet, basename='category')
router.register(r'products', ProductViewSet, basename='product')
router.register(r'hero-banners', HeroBannerViewSet, basename='hero-banner')
router.register(r'manufacturer/products', ManufacturerProductViewSet, basename='manufacturer-product')
router.register(r'admin/users', AdminUserViewSet, basename='admin-user')
router.register(r'admin/manufacturers', AdminManufacturerViewSet, basename='admin-manufacturer')
router.register(r'admin/products', AdminProductViewSet, basename='admin-product')
router.register(r'admin/orders', AdminOrderViewSet, basename='admin-order')
router.register(r'admin/hero-banners', AdminHeroBannerViewSet, basename='admin-hero-banner')
router.register(r'admin/categories', AdminCategoryViewSet, basename='admin-category')
router.register(r'admin/storefront-notices', AdminStorefrontNoticeViewSet, basename='admin-storefront-notice')

urlpatterns = [
    # Auth & Resend Email OTP
    path('auth/register/', RegisterView.as_view(), name='auth-register'),
    path('auth/login/', LoginView.as_view(), name='auth-login'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    path('auth/me/', CurrentUserView.as_view(), name='auth-me'),
    path('auth/delete-account/', DeleteMyAccountView.as_view(), name='auth-delete-account'),
    path('auth/send-otp/', SendEmailOTPView.as_view(), name='auth-send-otp'),
    path('auth/verify-otp/', VerifyEmailOTPView.as_view(), name='auth-verify-otp'),
    path('auth/reset-password/', ResetPasswordView.as_view(), name='auth-reset-password'),
    path('auth/request-seller-access/', RequestSellerAccessView.as_view(), name='request-seller-access'),
    
    # Storefront & Brands (Amazon-style Brand Spotlight)
    path('notifications/', PublicNotificationView.as_view(), name='public-notifications'),
    path('storefront-notices/', PublicStorefrontNoticeView.as_view(), name='public-storefront-notices'),
    path('admin/orbital-showcase/', AdminOrbitalShowcaseView.as_view(), name='admin-orbital-showcase'),
    path('community-reviews/', PublicCommunityReviewsView.as_view(), name='community-reviews'),
    path('reviews/', PublicCommunityReviewsView.as_view(), name='reviews-list'),
    path('products/<int:pk>/image/', ProductImageServeView.as_view(), name='product-image-serve'),
    path('brands/', BrandListView.as_view(), name='brands-list'),
    path('brands/<int:pk>/image/', BrandImageServeView.as_view(), name='brand-image-serve'),
    path('brands/<slug:slug>/', BrandDetailView.as_view(), name='brand-detail'),
    path('pincode/check/', check_pincode_serviceability, name='pincode-check'),
    path('get-it-today/', GetItTodayProductsView.as_view(), name='get-it-today'),
    path('get-it-today/detect-location/', GetItTodayDetectLocationView.as_view(), name='get-it-today-detect-location'),
    
    # Cart & Checkout
    path('cart/', CartView.as_view(), name='cart'),
    path('checkout/quote/', CheckoutQuoteView.as_view(), name='checkout-quote'),
    path('checkout/shipping-quote/', CheckoutShippingQuoteView.as_view(), name='checkout-shipping-quote'),
    path('checkout/create-order/', CreateOrderView.as_view(), name='create-order'),
    
    # Marketplace Payment Infrastructure & Lifecycle
    path('payments/create-order/', PaymentCreateOrderView.as_view(), name='payment-create-order'),
    path('payments/verify/', PaymentVerifyUnifiedView.as_view(), name='payment-verify-unified'),
    path('payments/webhook/', PaymentWebhookUnifiedView.as_view(), name='payment-webhook-unified'),
    path('payments/status/<str:order_id>/', PaymentStatusDetailView.as_view(), name='payment-status-detail'),
    path('payments/cashfree-webhook/', CashfreeWebhookView.as_view(), name='cashfree-webhook'),
    path('payments/cashfree-status/<str:order_number>/', CashfreePaymentStatusView.as_view(), name='cashfree-payment-status'),
    path('orders/lookup/<str:order_number>/', OrderLookupView.as_view(), name='order-lookup'),
    path('orders/my-orders/', CustomerOrdersView.as_view(), name='customer-orders'),
    path('orders/<str:order_number>/same-day-decision/', CustomerSameDayFeeDecisionView.as_view(), name='customer-same-day-decision'),
    path('complaints/', CustomerComplaintView.as_view(), name='customer-complaints'),
    
    # Delivery Portal (Accessed directly via /delivery & QR scan - Protected for Approved Couriers)
    path('delivery/active/', DeliveryActiveOrdersView.as_view(), name='delivery-active-orders'),
    path('delivery/order/<str:identifier>/mark-delivered/', DeliveryOrderMarkDeliveredView.as_view(), name='delivery-order-delivered'),
    path('delivery/order/<path:identifier>/', DeliveryOrderLookupView.as_view(), name='delivery-order-lookup'),

    # Courier Authentication & Portal Management
    path('courier/register/', CourierRegisterView.as_view(), name='courier-register'),
    path('courier/login/', CourierLoginView.as_view(), name='courier-login'),
    path('courier/profile/', CourierProfileView.as_view(), name='courier-profile'),
    path('courier/forgot-password/', CourierForgotPasswordView.as_view(), name='courier-forgot-password'),
    path('courier/reset-password/', CourierResetPasswordView.as_view(), name='courier-reset-password'),

    # Admin Courier Fleet Management
    path('admin/couriers/stats/', AdminCourierStatsView.as_view(), name='admin-couriers-stats'),
    path('admin/couriers/', AdminCourierListView.as_view(), name='admin-couriers-list'),
    path('admin/couriers/<int:pk>/', AdminCourierDetailView.as_view(), name='admin-couriers-detail'),
    path('admin/couriers/<int:pk>/approve/', AdminCourierApproveView.as_view(), name='admin-couriers-approve'),
    path('admin/couriers/<int:pk>/reject/', AdminCourierRejectView.as_view(), name='admin-couriers-reject'),
    path('admin/couriers/<int:pk>/suspend/', AdminCourierSuspendView.as_view(), name='admin-couriers-suspend'),
    path('admin/couriers/<int:pk>/reactivate/', AdminCourierReactivateView.as_view(), name='admin-couriers-reactivate'),
    path('admin/couriers/<int:pk>/assign-order/', AdminCourierAssignOrderView.as_view(), name='admin-couriers-assign-order'),

    # Admin Delivery & Shipping Management
    path('admin/delivery/overview/', AdminDeliveryOverviewView.as_view(), name='admin-delivery-overview'),
    path('admin/delivery/couriers/', AdminCourierServiceListCreateView.as_view(), name='admin-delivery-couriers'),
    path('admin/delivery/couriers/<int:pk>/', AdminCourierServiceDetailView.as_view(), name='admin-delivery-courier-detail'),
    path('admin/delivery/zones/', AdminDeliveryZoneListCreateView.as_view(), name='admin-delivery-zones'),
    path('admin/delivery/zones/<int:pk>/', AdminDeliveryZoneDetailView.as_view(), name='admin-delivery-zone-detail'),
    path('admin/delivery/rates/', AdminDeliveryRateListCreateView.as_view(), name='admin-delivery-rates'),
    path('admin/delivery/rates/<int:pk>/', AdminDeliveryRateDetailView.as_view(), name='admin-delivery-rate-detail'),
    path('admin/delivery/rates/<int:pk>/toggle-lock/', AdminDeliveryRateToggleLockView.as_view(), name='admin-delivery-rate-toggle-lock'),
    path('admin/delivery/rates/<int:pk>/approve/', AdminDeliveryRateApproveView.as_view(), name='admin-delivery-rate-approve'),
    path('admin/delivery/presets/apply/', AdminApplyPresetsView.as_view(), name='admin-delivery-apply-presets'),
    path('admin/delivery/promotions/', AdminShippingPromotionListCreateView.as_view(), name='admin-delivery-promotions'),
    path('admin/delivery/promotions/<int:pk>/', AdminShippingPromotionDetailView.as_view(), name='admin-delivery-promotion-detail'),
    path('admin/delivery/toggle-mfg-approval/', AdminToggleMfgRateApprovalRequirementView.as_view(), name='admin-delivery-toggle-mfg-approval'),

    # Manufacturer Portal & Delivery Management
    path('manufacturer/register/', ManufacturerRegisterView.as_view(), name='mfg-register'),
    path('manufacturer/profile/', ManufacturerProfileView.as_view(), name='mfg-profile'),
    path('manufacturer/orders/', ManufacturerOrdersView.as_view(), name='mfg-orders'),
    path('manufacturer/orders/same-day-fee/', ManufacturerSameDayFeeView.as_view(), name='mfg-same-day-fee'),
    path('manufacturer/reviews/', ManufacturerReviewsView.as_view(), name='mfg-reviews'),
    path('admin/same-day-requests/', AdminSameDayRequestsView.as_view(), name='admin-same-day-requests'),
    path('admin/reviews/', AdminReviewsView.as_view(), name='admin-reviews'),
    path('admin/reviews/<int:pk>/', AdminReviewsView.as_view(), name='admin-review-detail'),
    path('admin/clear-orders-data/', AdminClearOrdersDataView.as_view(), name='admin-clear-orders-data'),
    path('manufacturer/financials/', ManufacturerFinancialsView.as_view(), name='mfg-financials'),
    path('manufacturer/delivery/rates/', ManufacturerDeliveryRateListCreateView.as_view(), name='mfg-delivery-rates'),
    path('manufacturer/delivery/rates/<int:pk>/', ManufacturerDeliveryRateDetailView.as_view(), name='mfg-delivery-rate-detail'),
    path('manufacturer/delivery/quote-preview/', ManufacturerDeliveryQuotePreviewView.as_view(), name='mfg-delivery-quote-preview'),
    path('manufacturer/delivery/shipping-history/', ManufacturerShippingHistoryView.as_view(), name='mfg-delivery-shipping-history'),
    path('manufacturer/same-day-settings/', ManufacturerSameDaySettingsView.as_view(), name='mfg-same-day-settings'),
    path('seller/rules-pdf/', SellerRulesPDFView.as_view(), name='seller-rules-pdf'),

    # Seller Payment Profile & Settlements (Marketplace Architecture)
    path('sellers/payment-profile/', SellerPaymentProfileView.as_view(), name='seller-payment-profile'),
    path('sellers/settlements/', SellerSettlementsView.as_view(), name='seller-settlements'),
    path('sellers/transactions/', SellerTransactionsView.as_view(), name='seller-transactions'),
    path('sellers/earnings/', SellerEarningsOverviewView.as_view(), name='seller-earnings'),
    path('sellers/withdrawals/', SellerWithdrawalCreateView.as_view(), name='seller-withdrawals'),
    
    # Platform Settings & Maintenance
    path('platform-settings/', PlatformSettingsView.as_view(), name='platform-settings'),
    path('maintenance/notify/', MaintenanceNotifyView.as_view(), name='maintenance-notify'),

    # Wangs Rewards (Customer QR Loyalty & Delivery Confirmation)
    path('rewards/wallet/', CustomerRewardWalletView.as_view(), name='rewards-wallet'),
    path('rewards/scan/', CustomerRewardScanView.as_view(), name='rewards-scan'),
    path('rewards/verify/<str:token>/', CustomerRewardVerifyTokenView.as_view(), name='rewards-verify-token'),

    # Admin Portal Rewards Management
    path('admin/rewards/overview/', AdminRewardOverviewView.as_view(), name='admin-rewards-overview'),
    path('admin/rewards/qrcodes/', AdminRewardQRListView.as_view(), name='admin-rewards-qrcodes'),
    path('admin/rewards/print-labels/<str:order_number>/', AdminRewardPrintLabelsView.as_view(), name='admin-rewards-print-labels'),
    path('admin/rewards/settings/', AdminRewardSettingsView.as_view(), name='admin-rewards-settings'),
    path('admin/rewards/revoke/<int:pk>/', AdminRewardRevokeQRView.as_view(), name='admin-rewards-revoke-qr'),
    path('admin/rewards/adjust-balance/', AdminRewardAdjustBalanceView.as_view(), name='admin-rewards-adjust-balance'),
    path('admin/rewards/suspicious-logs/', AdminRewardSuspiciousLogsView.as_view(), name='admin-rewards-suspicious-logs'),
    path('admin/rewards/export-transactions/', AdminRewardExportTransactionsView.as_view(), name='admin-rewards-export-transactions'),

    # Admin Portal
    path('admin/metrics/', AdminMetricsView.as_view(), name='admin-metrics'),
    path('admin/seller-requests/', AdminSellerRequestView.as_view(), name='admin-seller-requests'),
    path('admin/toggle-seller-registration/', AdminToggleSellerRegistrationView.as_view(), name='admin-toggle-seller-reg'),
    path('admin/toggle-maintenance-mode/', AdminToggleMaintenanceModeView.as_view(), name='admin-toggle-maintenance-mode'),
    path('admin/commission/', AdminCommissionView.as_view(), name='admin-commission'),
    path('admin/commissions/', AdminCommissionsOverviewView.as_view(), name='admin-commissions-overview'),
    path('admin/settlements/', AdminSettlementsView.as_view(), name='admin-settlements'),
    path('admin/payment-requests/', AdminPaymentRequestListView.as_view(), name='admin-payment-requests'),
    path('admin/payment-requests/<int:pk>/', AdminPaymentRequestDetailView.as_view(), name='admin-payment-request-detail'),
    path('admin/payment-requests/<int:pk>/approve/', AdminPaymentRequestApproveView.as_view(), name='admin-payment-request-approve'),
    path('admin/payment-requests/<int:pk>/reject/', AdminPaymentRequestRejectView.as_view(), name='admin-payment-request-reject'),
    path('admin/payment-requests/<int:pk>/review/', AdminPaymentRequestReviewView.as_view(), name='admin-payment-request-review'),
    path('admin/seller-earnings/', AdminSellerEarningsListView.as_view(), name='admin-seller-earnings'),
    path('admin/seller-earnings/<int:seller_id>/', AdminSellerEarningsDetailView.as_view(), name='admin-seller-earnings-detail'),
    path('admin/complaints/', AdminComplaintListView.as_view(), name='admin-complaints'),
    path('admin/complaints/<int:pk>/action/', AdminComplaintActionView.as_view(), name='admin-complaint-action'),
    path('admin/payments/', AdminPaymentsOverviewView.as_view(), name='admin-payments-overview'),
    path('admin/maintenance-subscribers/', AdminMaintenanceSubscribersView.as_view(), name='admin-maintenance-subscribers'),
    path('admin/audit-logs/', AdminAuditLogsView.as_view(), name='admin-audit-logs'),
    path('admin/research-reports/', AdminResearchReportView.as_view(), name='admin-research-reports'),

    # Router endpoints
    path('', include(router.urls)),
]
