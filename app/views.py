from django.contrib.auth import authenticate
from django.db import transaction
from django.shortcuts import get_object_or_404, render
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response

from app.models import (
    Address, Cart, CartItem, Category, ContactMessage, NewsletterSubscriber,
    Order, OrderItem, Product, ProductImage, Review, User, WishlistItem,
)
from app.serializers import (
    AddressSerializer, CartSerializer, CategorySerializer, ChangePasswordSerializer,
    ContactMessageSerializer, LoginSerializer, NewsletterSerializer, OrderCreateSerializer,
    OrderSerializer, OrderStatusUpdateSerializer, ProductDetailSerializer,
    ProductImageSerializer, ProductListSerializer, ProductWriteSerializer,
    RegisterSerializer, ReviewSerializer, UserSerializer, WishlistItemSerializer,
)

SHIPPING_FEES = {"standard": 0, "express": 99}


# Renders the SPA shell shipped separately (home.html). Kept so the
# existing `path('', home, name='home')` in project/urls.py keeps working.
def home(request):
    return render(request, "home.html")


# ============================================================================
# AUTH
# ============================================================================
@api_view(["POST"])
@permission_classes([])
def register_view(request):
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = serializer.save()
    token, _ = Token.objects.get_or_create(user=user)
    Cart.objects.get_or_create(user=user)
    return Response(
        {"token": token.key, "user": UserSerializer(user).data},
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([])
def login_view(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    # authenticate() re-hashes the submitted password and compares it
    # against the stored hash — the "decrypt/verify" step.
    user = authenticate(
        username=serializer.validated_data["username"],
        password=serializer.validated_data["password"],
    )
    if not user:
        return Response({"detail": "Invalid credentials."}, status=status.HTTP_401_UNAUTHORIZED)
    token, _ = Token.objects.get_or_create(user=user)
    Cart.objects.get_or_create(user=user)
    return Response({"token": token.key, "user": UserSerializer(user).data})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout_view(request):
    request.user.auth_token.delete()
    return Response({"detail": "Logged out."})


@api_view(["GET", "PUT"])
@permission_classes([IsAuthenticated])
def profile_view(request):
    if request.method == "GET":
        return Response(UserSerializer(request.user).data)
    serializer = UserSerializer(request.user, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def change_password_view(request):
    serializer = ChangePasswordSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = request.user
    if not user.check_password(serializer.validated_data["old_password"]):
        return Response({"detail": "Old password is incorrect."}, status=status.HTTP_400_BAD_REQUEST)
    user.set_password(serializer.validated_data["new_password"])
    user.save()
    return Response({"detail": "Password updated successfully."})


# ============================================================================
# ADDRESS
# ============================================================================
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def address_list_create_view(request):
    if request.method == "GET":
        addresses = Address.objects.filter(user=request.user)
        return Response(AddressSerializer(addresses, many=True).data)
    serializer = AddressSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    if serializer.validated_data.get("is_default"):
        Address.objects.filter(user=request.user).update(is_default=False)
    serializer.save(user=request.user)
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(["GET", "PUT", "DELETE"])
@permission_classes([IsAuthenticated])
def address_detail_view(request, pk):
    address = get_object_or_404(Address, pk=pk, user=request.user)
    if request.method == "GET":
        return Response(AddressSerializer(address).data)
    if request.method == "DELETE":
        address.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    serializer = AddressSerializer(address, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    if serializer.validated_data.get("is_default"):
        Address.objects.filter(user=request.user).update(is_default=False)
    serializer.save()
    return Response(serializer.data)


# ============================================================================
# CATEGORY
# ============================================================================
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def category_list_create_view(request):
    if request.method == "GET":
        categories = Category.objects.all()
        return Response(CategorySerializer(categories, many=True).data)
    if not request.user.is_staff:
        return Response({"detail": "Admin only."}, status=status.HTTP_403_FORBIDDEN)
    serializer = CategorySerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(["GET", "PUT", "DELETE"])
@permission_classes([IsAuthenticated])
def category_detail_view(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == "GET":
        return Response(CategorySerializer(category).data)
    if not request.user.is_staff:
        return Response({"detail": "Admin only."}, status=status.HTTP_403_FORBIDDEN)
    if request.method == "DELETE":
        category.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    serializer = CategorySerializer(category, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)


# ============================================================================
# PRODUCT
# ============================================================================
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def product_list_create_view(request):
    if request.method == "GET":
        products = Product.objects.filter(is_active=True).select_related("category")

        category = request.GET.get("category")
        search = request.GET.get("q")
        min_price = request.GET.get("min_price")
        max_price = request.GET.get("max_price")
        size = request.GET.get("size")
        featured = request.GET.get("featured")
        best_seller = request.GET.get("best_seller")
        ordering = request.GET.get("ordering")  # price, -price, -created_at

        if category:
            products = products.filter(category__slug=category)
        if search:
            products = products.filter(name__icontains=search)
        if min_price:
            products = products.filter(price__gte=min_price)
        if max_price:
            products = products.filter(price__lte=max_price)
        if size:
            products = products.filter(sizes__contains=[size])
        if featured == "true":
            products = products.filter(is_featured=True)
        if best_seller == "true":
            products = products.filter(is_best_seller=True)
        if ordering:
            products = products.order_by(ordering)

        serializer = ProductListSerializer(products, many=True, context={"request": request})
        return Response(serializer.data)

    if not request.user.is_staff:
        return Response({"detail": "Admin only."}, status=status.HTTP_403_FORBIDDEN)
    serializer = ProductWriteSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    product = serializer.save(created_by=request.user)
    return Response(ProductDetailSerializer(product, context={"request": request}).data,
                     status=status.HTTP_201_CREATED)


@api_view(["GET", "PUT", "DELETE"])
@permission_classes([IsAuthenticated])
def product_detail_view(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "GET":
        return Response(ProductDetailSerializer(product, context={"request": request}).data)
    if not request.user.is_staff:
        return Response({"detail": "Admin only."}, status=status.HTTP_403_FORBIDDEN)
    if request.method == "DELETE":
        product.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    serializer = ProductWriteSerializer(product, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(ProductDetailSerializer(product, context={"request": request}).data)


@api_view(["POST"])
@permission_classes([IsAdminUser])
def product_image_add_view(request, pk):
    product = get_object_or_404(Product, pk=pk)
    serializer = ProductImageSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save(product=product)
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(["DELETE"])
@permission_classes([IsAdminUser])
def product_image_delete_view(request, pk):
    image = get_object_or_404(ProductImage, pk=pk)
    image.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


# ============================================================================
# REVIEWS
# ============================================================================
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def product_review_list_create_view(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "GET":
        return Response(ReviewSerializer(product.reviews.all(), many=True).data)
    if Review.objects.filter(product=product, user=request.user).exists():
        return Response({"detail": "You have already reviewed this product."},
                         status=status.HTTP_400_BAD_REQUEST)
    serializer = ReviewSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save(product=product, user=request.user)
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def review_delete_view(request, pk):
    review = get_object_or_404(Review, pk=pk)
    if review.user != request.user and not request.user.is_staff:
        return Response({"detail": "Not allowed."}, status=status.HTTP_403_FORBIDDEN)
    review.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


# ============================================================================
# CART
# ============================================================================
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def cart_view(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)
    return Response(CartSerializer(cart).data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def cart_add_view(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)
    product = get_object_or_404(Product, pk=request.data.get("product"))
    size = request.data.get("size", "")
    color = request.data.get("color", "")
    quantity = int(request.data.get("quantity", 1))

    item, created = CartItem.objects.get_or_create(
        cart=cart, product=product, size=size, color=color,
        defaults={"quantity": quantity},
    )
    if not created:
        item.quantity += quantity
        item.save()
    return Response(CartSerializer(cart).data, status=status.HTTP_201_CREATED)


@api_view(["PUT", "DELETE"])
@permission_classes([IsAuthenticated])
def cart_item_view(request, pk):
    item = get_object_or_404(CartItem, pk=pk, cart__user=request.user)
    if request.method == "DELETE":
        item.delete()
        return Response(CartSerializer(item.cart).data)
    quantity = int(request.data.get("quantity", item.quantity))
    if quantity <= 0:
        item.delete()
    else:
        item.quantity = quantity
        item.save()
    cart, _ = Cart.objects.get_or_create(user=request.user)
    return Response(CartSerializer(cart).data)


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def cart_clear_view(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)
    cart.items.all().delete()
    return Response(CartSerializer(cart).data)


# ============================================================================
# WISHLIST
# ============================================================================
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def wishlist_view(request):
    items = WishlistItem.objects.filter(user=request.user).select_related("product")
    return Response(WishlistItemSerializer(items, many=True, context={"request": request}).data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def wishlist_toggle_view(request, pk):
    product = get_object_or_404(Product, pk=pk)
    item = WishlistItem.objects.filter(user=request.user, product=product).first()
    if item:
        item.delete()
        return Response({"wishlisted": False})
    WishlistItem.objects.create(user=request.user, product=product)
    return Response({"wishlisted": True}, status=status.HTTP_201_CREATED)


# ============================================================================
# ORDERS
# ============================================================================
@api_view(["POST"])
@permission_classes([IsAuthenticated])
@transaction.atomic
def order_create_view(request):
    serializer = OrderCreateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    cart = get_object_or_404(Cart, user=request.user)
    cart_items = cart.items.select_related("product")
    if not cart_items.exists():
        return Response({"detail": "Your cart is empty."}, status=status.HTTP_400_BAD_REQUEST)

    address = get_object_or_404(Address, pk=data["address_id"], user=request.user)

    for cart_item in cart_items:
        if cart_item.quantity > cart_item.product.stock:
            return Response(
                {"detail": f"Insufficient stock for {cart_item.product.name}."},
                status=status.HTTP_400_BAD_REQUEST,
            )

    subtotal = sum(ci.subtotal for ci in cart_items)
    shipping_fee = SHIPPING_FEES.get(data["delivery_method"], 0)
    total = subtotal + shipping_fee

    order = Order.objects.create(
        user=request.user,
        address=address,
        subtotal=subtotal,
        shipping_fee=shipping_fee,
        total=total,
        payment_method=data["payment_method"],
        delivery_method=data["delivery_method"],
    )
    for cart_item in cart_items:
        OrderItem.objects.create(
            order=order,
            product=cart_item.product,
            product_name=cart_item.product.name,
            price=cart_item.product.price,
            size=cart_item.size,
            color=cart_item.color,
            quantity=cart_item.quantity,
        )
        cart_item.product.stock -= cart_item.quantity
        cart_item.product.save()

    cart_items.delete()
    return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def order_list_view(request):
    if request.user.is_staff and request.GET.get("all") == "true":
        orders = Order.objects.all()
    else:
        orders = Order.objects.filter(user=request.user)
    return Response(OrderSerializer(orders, many=True).data)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def order_detail_view(request, pk):
    if request.user.is_staff:
        order = get_object_or_404(Order, pk=pk)
    else:
        order = get_object_or_404(Order, pk=pk, user=request.user)
    return Response(OrderSerializer(order).data)


@api_view(["PUT"])
@permission_classes([IsAdminUser])
def order_status_update_view(request, pk):
    order = get_object_or_404(Order, pk=pk)
    serializer = OrderStatusUpdateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    order.status = serializer.validated_data["status"]
    order.save()
    return Response(OrderSerializer(order).data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@transaction.atomic
def order_cancel_view(request, pk):
    order = get_object_or_404(Order, pk=pk, user=request.user)
    if order.status in ("shipped", "delivered", "cancelled"):
        return Response({"detail": f"Order already {order.status}, cannot cancel."},
                         status=status.HTTP_400_BAD_REQUEST)
    for item in order.items.all():
        if item.product:
            item.product.stock += item.quantity
            item.product.save()
    order.status = "cancelled"
    order.save()
    return Response(OrderSerializer(order).data)


# ============================================================================
# NEWSLETTER / CONTACT
# ============================================================================
@api_view(["POST"])
@permission_classes([])
def newsletter_subscribe_view(request):
    serializer = NewsletterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    if NewsletterSubscriber.objects.filter(email=serializer.validated_data["email"]).exists():
        return Response({"detail": "Already subscribed."}, status=status.HTTP_200_OK)
    serializer.save()
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([])
def contact_create_view(request):
    serializer = ContactMessageSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([IsAdminUser])
def contact_list_view(request):
    messages = ContactMessage.objects.all().order_by("-created_at")
    return Response(ContactMessageSerializer(messages, many=True).data)