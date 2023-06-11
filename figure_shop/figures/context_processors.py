from django.conf import settings
from django.db.models import Sum
from django.utils.functional import SimpleLazyObject

from .models import CartFigures


def shop(request):
    """Thông tin cửa hàng và số lượng trong giỏ cho header; giỏ chỉ truy vấn khi template thật sự dùng tới."""
    def cart_count():
        user = getattr(request, 'user', None)
        if user is None or not user.is_authenticated:
            return 0
        lines = CartFigures.objects.filter(cart__user=user, figure__in_stock__gt=0)
        return lines.aggregate(n=Sum('quantity'))['n'] or 0

    return {'shop': settings.SHOP, 'cart_count': SimpleLazyObject(cart_count)}
