from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import F, Max, Min, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .admin import admin_site
from .models import Cart, CartFigures, Figure, Notification, Order, OrdersFigures, User

SORTS = {
    'new': ("Mới nhất", ('-created_date', '-id')),
    'price': ("Giá thấp đến cao", ('price', 'id')),
    '-price': ("Giá cao đến thấp", ('-price', 'id')),
}

# (từ khoá tìm kiếm, tên hiển thị, ảnh trong static/)
SERIES = [
    ('gundam', "Gundam", 'inserted/2023/07/22/gunpla.jpg'),
    ('eva', "Evangelion", 'inserted/2023/07/22/eva-new-arrivals.jpg'),
    ('one piece', "One Piece", 'inserted/2023/07/22/op-series.jpg'),
    ('naruto', "Naruto", 'inserted/2023/07/22/naruto-series.jpg'),
    ('pokemon', "Pokémon", 'inserted/2023/07/22/Pokemon-Series.png'),
    ('lego', "LEGO Creator", 'inserted/2023/07/31/lego-creator-series.jpg'),
]

ORDER_STEPS = ["Đang xử lý", "Đã thanh toán", "Đang giao hàng", "Đã giao hàng"]


def in_stock():
    return Figure.objects.filter(in_stock__gt=0).defer('description')


def get_cart(user):
    """Tài khoản tạo bằng createsuperuser chưa có giỏ, nên tạo khi cần."""
    return Cart.objects.filter(user=user).first() or Cart.objects.create(user=user)


def cart_lines(user):
    return (CartFigures.objects.filter(cart__user=user, figure__in_stock__gt=0)
            .select_related('figure').order_by('id'))


def safe_next(request, default='home'):
    url = request.POST.get('next') or request.GET.get('next') or ''
    if url_has_allowed_host_and_scheme(url, {request.get_host()}, request.is_secure()):
        return url
    return default


# ---------- Trang chung ----------

def index(request):
    names = [name.lower() for name in in_stock().values_list('name', flat=True)]
    series = [s for s in SERIES if any(s[0] in name for name in names)]
    return render(request, 'home/index.html', {
        'figures': in_stock().order_by('-created_date', '-id')[:5],
        'affordable': in_stock().filter(price__lt=1_000_000).order_by('price', 'id')[:6],
        'series': series,
        'has_eva': any(s[0] == 'eva' for s in series),
        'notifications': Notification.objects.defer('content')[:3],
    })


def about_view(request):
    return render(request, 'home/about.html')


def notifications_view(request):
    return render(request, 'home/notifications.html',
                  {'notifications': Notification.objects.defer('content')})


def notification_detail(request, id):
    return render(request, 'home/notification-details.html',
                  {'notification': get_object_or_404(Notification, pk=id)})


# ---------- Tài khoản ----------

def signin_view(request):
    if request.user.is_authenticated:
        return redirect(safe_next(request))
    return render(request, 'home/signin.html', {'next': request.GET.get('next', '')})


def signin(request):
    if request.method != 'POST':
        return redirect('signin')
    username = request.POST.get('username', '')
    user = authenticate(request, username=username, password=request.POST.get('password', ''))
    if user is None:
        return render(request, 'home/signin.html', {
            'message': "Tên đăng nhập hoặc mật khẩu chưa chính xác",
            'username': username,
            'next': request.POST.get('next', ''),
        })
    login(request, user)
    return redirect(safe_next(request))


def signup_view(request):
    return render(request, 'home/signup.html')


def signup(request):
    if request.method != 'POST':
        return redirect('signup')
    data = {key: request.POST.get(key, '').strip() for key in ('username', 'fname', 'lname', 'mail')}
    password = request.POST.get('password', '')
    user = User(username=data['username'], first_name=data['fname'],
                last_name=data['lname'], email=data['mail'])
    errors = []
    if User.objects.filter(username=user.username).exists():
        errors.append("Tên tài khoản đã được sử dụng")
    if password != request.POST.get('cfpassword'):
        errors.append("Mật khẩu nhập lại không trùng khớp")
    else:
        try:
            user.clean_fields(exclude=['password', 'avatar'])
            validate_password(password, user)
        except ValidationError as error:
            errors.extend(error.messages)
    if errors:
        return render(request, 'home/signup.html', {'errors': errors, 'data': data})

    user.set_password(password)
    with transaction.atomic():
        user.save()
        Cart.objects.create(user=user)
    messages.success(request, "Tạo tài khoản thành công, mời bạn đăng nhập.")
    return redirect('signin')


@require_POST
def logout_view(request):
    logout(request)
    return redirect('home')


# ---------- Sản phẩm ----------

def figures_view(request):
    keyword = request.GET.get('keyword', '').strip()
    sort = request.GET.get('sort')
    if sort not in SORTS:
        sort = 'new'
    figures = in_stock().order_by(*SORTS[sort][1])
    if keyword:
        figures = figures.filter(name__icontains=keyword)
    return render(request, 'home/figures.html', {
        'page': Paginator(figures, 12).get_page(request.GET.get('page')),
        'keyword': keyword,
        'sort': sort,
        'sorts': [(key, label) for key, (label, _) in SORTS.items()],
    })


def figure_detail(request, id):
    figure = get_object_or_404(Figure, pk=id)
    return render(request, 'home/figure-details.html', {
        'figure': figure,
        'others': in_stock().exclude(pk=id).order_by('-created_date', '-id')[:4],
    })


# ---------- Giỏ hàng ----------

def parse_quantity(request):
    try:
        return int(request.POST.get('quantity', 1))
    except ValueError:
        return 1


@login_required
def cart_view(request):
    lines = list(cart_lines(request.user))
    return render(request, 'home/cart.html', {
        'lines': lines,
        'total': sum(line.total for line in lines),
    })


@require_POST
@login_required
def cart_add(request, id):
    figure = get_object_or_404(Figure, pk=id)
    cart = get_cart(request.user)
    line = CartFigures.objects.filter(cart=cart, figure=figure).first()
    held = line.quantity if line else 0
    quantity = min(held + max(parse_quantity(request), 1), figure.in_stock)
    if quantity <= held:
        messages.error(request, f"{figure.name} không còn đủ hàng để thêm.")
    else:
        CartFigures.objects.update_or_create(cart=cart, figure=figure, defaults={'quantity': quantity})
        messages.success(request, f"Đã thêm {figure.name} vào giỏ.")
    return redirect(safe_next(request, 'cart'))


@require_POST
@login_required
def cart_update(request, id):
    """Đổi số lượng; bằng 0 thì xoá khỏi giỏ."""
    line = get_object_or_404(CartFigures.objects.select_related('figure'),
                             cart__user=request.user, figure_id=id)
    quantity = parse_quantity(request)
    if quantity <= 0:
        line.delete()
        messages.success(request, f"Đã xoá {line.figure.name} khỏi giỏ.")
    else:
        line.quantity = min(quantity, line.figure.in_stock)
        line.save(update_fields=['quantity'])
        if quantity > line.quantity:
            messages.error(request, f"{line.figure.name} chỉ còn {line.quantity} sản phẩm.")
    return redirect('cart')


# ---------- Đơn hàng ----------

@login_required
def purchase_view(request):
    lines = list(cart_lines(request.user))
    if not lines:
        return redirect('cart')
    return render(request, 'home/purchase.html', {
        'lines': lines,
        'total': sum(line.total for line in lines),
        'payments': Order.Payment.choices,
    })


@require_POST
@login_required
def create_order(request):
    receiver_name = request.POST.get('receiver-name', '').strip()
    to_address = request.POST.get('to-address', '').strip()
    payment = request.POST.get('payment-mode')
    if not (receiver_name and to_address and payment in Order.Payment.values
            and len(receiver_name) <= 50 and len(to_address) <= 255):
        messages.error(request, "Vui lòng điền đúng người nhận, địa chỉ và phương thức thanh toán.")
        return redirect('purchase')

    with transaction.atomic():
        # Khoá sản phẩm để hai người không cùng mua món cuối cùng
        lines = list(cart_lines(request.user).select_for_update())
        if not lines:
            return redirect('cart')
        for line in lines:
            if line.quantity > line.figure.in_stock:
                messages.error(request, f"{line.figure.name} chỉ còn {line.figure.in_stock} sản phẩm, "
                                        "bạn hãy giảm số lượng.")
                return redirect('cart')
        order = Order.objects.create(
            user=request.user, receiver_name=receiver_name, to_address=to_address,
            payment_method=payment, total_payment=sum(line.total for line in lines))
        OrdersFigures.objects.bulk_create(
            OrdersFigures(order=order, figure=line.figure, quantity=line.quantity) for line in lines)
        for line in lines:
            Figure.objects.filter(pk=line.figure_id).update(in_stock=F('in_stock') - line.quantity)
        CartFigures.objects.filter(pk__in=[line.pk for line in lines]).delete()

    messages.success(request, "Đặt hàng thành công. Cảm ơn bạn!")
    return redirect('order_detail', id=order.pk)


@login_required
def orders_view(request):
    orders = Order.objects.filter(user=request.user).annotate(items=Sum('ordersfigures__quantity'))
    return render(request, 'home/orders.html', {'orders': orders.order_by('-created_date')})


@login_required
def order_detail(request, id):
    order = get_object_or_404(Order, pk=id, user=request.user)
    return render(request, 'home/order-details.html', {
        'order': order,
        'lines': order.ordersfigures_set.select_related('figure'),
        'steps': ORDER_STEPS if order.status in ORDER_STEPS else [],
        'step': ORDER_STEPS.index(order.status) + 1 if order.status in ORDER_STEPS else 0,
    })


# ---------- Quản trị ----------

def modes_view(request):
    return render(request, 'admin/admin-mode-selection.html', admin_site.each_context(request))


def statistics_view(request):
    if not request.user.is_superuser:
        return redirect('home')
    span = Order.objects.aggregate(first=Min('created_date'), last=Max('created_date'))
    this_year = timezone.localtime().year
    first, last = (timezone.localtime(d).year if d else this_year for d in (span['first'], span['last']))
    years = list(range(max(last, this_year), first - 1, -1))
    try:
        year = int(request.GET.get('year', last))
    except ValueError:
        year = last
    if year not in years:
        year = last

    totals = [0] * 12
    count = 0
    for created, payment in (Order.objects.filter(created_date__year=year).order_by()
                             .values_list('created_date', 'total_payment')):
        totals[timezone.localtime(created).month - 1] += payment
        count += 1
    top = max(totals)
    return render(request, 'admin/admin-statistics.html', {
        **admin_site.each_context(request),
        'year': year, 'years': years, 'total': sum(totals), 'count': count,
        'months': [{'month': i, 'value': v, 'percent': round(v * 100 / top) if top else 0}
                   for i, v in enumerate(totals, 1)],
    })
