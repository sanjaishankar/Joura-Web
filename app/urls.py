from django.urls import path

from app.views import (
    address_detail_view, address_list_create_view, cart_add_view, cart_clear_view,
    cart_item_view, cart_view, category_detail_view, category_list_create_view,
    change_password_view, contact_create_view, contact_list_view, home,
    login_view, logout_view, newsletter_subscribe_view, order_cancel_view,
    order_create_view, order_detail_view, order_list_view, order_status_update_view,
    product_detail_view, product_image_add_view, product_image_delete_view,
    product_list_create_view, product_review_list_create_view, profile_view,
    register_view, review_delete_view, wishlist_toggle_view, wishlist_view,
)

urlpatterns = [
    path("", home, name="home"),

    # ---- auth ----
    path("api/auth/register/", register_view, name="register"),
    path("api/auth/login/", login_view, name="login"),
    path("api/auth/logout/", logout_view, name="logout"),
    path("api/auth/profile/", profile_view, name="profile"),
    path("api/auth/change-password/", change_password_view, name="change-password"),

    # ---- addresses ----
    path("api/addresses/", address_list_create_view, name="address-list"),
    path("api/addresses/<int:pk>/", address_detail_view, name="address-detail"),

    # ---- categories ----
    path("api/categories/", category_list_create_view, name="category-list"),
    path("api/categories/<int:pk>/", category_detail_view, name="category-detail"),

    # ---- products ----
    path("api/products/", product_list_create_view, name="product-list"),
    path("api/products/<int:pk>/", product_detail_view, name="product-detail"),
    path("api/products/<int:pk>/images/", product_image_add_view, name="product-image-add"),
    path("api/products/images/<int:pk>/", product_image_delete_view, name="product-image-delete"),

    # ---- reviews ----
    path("api/products/<int:pk>/reviews/", product_review_list_create_view, name="review-list"),
    path("api/reviews/<int:pk>/", review_delete_view, name="review-delete"),

    # ---- cart ----
    path("api/cart/", cart_view, name="cart"),
    path("api/cart/add/", cart_add_view, name="cart-add"),
    path("api/cart/items/<int:pk>/", cart_item_view, name="cart-item"),
    path("api/cart/clear/", cart_clear_view, name="cart-clear"),

    # ---- wishlist ----
    path("api/wishlist/", wishlist_view, name="wishlist"),
    path("api/wishlist/<int:pk>/toggle/", wishlist_toggle_view, name="wishlist-toggle"),

    # ---- orders ----
    path("api/orders/", order_list_view, name="order-list"),
    path("api/orders/create/", order_create_view, name="order-create"),
    path("api/orders/<int:pk>/", order_detail_view, name="order-detail"),
    path("api/orders/<int:pk>/status/", order_status_update_view, name="order-status"),
    path("api/orders/<int:pk>/cancel/", order_cancel_view, name="order-cancel"),

    # ---- newsletter / contact ----
    path("api/newsletter/subscribe/", newsletter_subscribe_view, name="newsletter-subscribe"),
    path("api/contact/", contact_create_view, name="contact-create"),
    path("api/contact/messages/", contact_list_view, name="contact-list"),
]