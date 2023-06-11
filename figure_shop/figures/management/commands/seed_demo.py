from django.core.management.base import BaseCommand
from django.db import transaction

from figures.models import Figure, Notification

COVERS = 'covers/2023/07/'
# Tên, ảnh, giá và tồn kho mẫu
FIGURES = [
    ("LEGO Creator 10255 Assembly Square", 'Lego-Creator-10255.png', 7900000, 3),
    ("LEGO Creator 10267 Gingerbread House", 'Lego-Creator-10267.jpg', 2900000, 5),
    ("Pokemon Terrarium Collection 1", 'Poke-Terr-01.jpg', 850000, 12),
    ("Pokemon Terrarium Collection 8", 'Poke-Terr-08.png', 890000, 9),
    ("Pokemon Terrarium Collection 10", 'Poke-Terr-10.jpg', 920000, 7),
    ("Pokemon Terrarium Collection 13", 'Poke-Terr-13.jpg', 950000, 10),
    ("Naruto Uzumaki Rasengan", 'Naruto-Rasengan.jpg', 550000, 8),
    ("Naruto Shippuden Sasuke Chidori", 'Sasuke-Chidori.jpg', 690000, 6),
    ("One Piece Luffy Haki", 'OP-Luffy-Haki.jpg', 720000, 6),
    ("One Piece Zoro Fighting", 'OP-Zoro-Fighting.jpg', 680000, 4),
    ("One Piece Sanji Diable Jambe", 'OP-Sanji-Diable-Jambe.jpg', 750000, 2),
    ("RG Evangelion Unit-03", 'RG-Eva-03.jpg', 1250000, 4),
    ("RG Evangelion Unit-08", 'RG-Eva-08.jpg', 1150000, 5),
    ("RG Evangelion Mark.06", 'RG-Eva-06.png', 1200000, 5),
    ("RG Evangelion Unit-02", 'RG-Eva-02.jpg', 1100000, 7),
    ("RG Evangelion Unit-01", 'RG-Eva-01.jpg', 1100000, 9),
    ("MG Gundam Dynames", 'MG-Dynames.jpg', 1350000, 5),
    ("PG Unleashed RX-78-2 Gundam", 'PG-Unleashed-RX-78-2.jpg', 6500000, 2),
]
NOTIFICATIONS = [
    ("Khai trương cửa hàng", '21/shop.jpg', "Cửa hàng chính thức mở cửa, mời các bạn ghé xem."),
    ("Giảm giá 25% mừng khai trương", '21/25-sale.jpg', "Áp dụng cho các sản phẩm có sẵn tại cửa hàng."),
    ("Evangelion RG đã về hàng", '22/eva-new-arrivals.jpg', "Dòng Real Grade Evangelion đã có mặt tại cửa hàng."),
]


class Command(BaseCommand):
    help = "Tạo dữ liệu mẫu từ các ảnh có sẵn (chỉ chạy khi chưa có sản phẩm nào)"

    @transaction.atomic
    def handle(self, *args, **options):
        if Figure.objects.exists() or Notification.objects.exists():
            self.stdout.write("Đã có dữ liệu, không tạo thêm.")
            return
        for name, cover, price, stock in FIGURES:
            Figure.objects.create(
                name=name, cover=COVERS + cover, price=price, in_stock=stock,
                description=f"<p>{name} là sản phẩm mẫu. Vào trang quản lý để sửa giá, tồn kho và mô tả.</p>")
        for name, image, text in NOTIFICATIONS:
            Notification.objects.create(
                name=name, content=f'<p>{text}</p><p><img alt="" src="/static/inserted/2023/07/{image}"></p>')
        self.stdout.write(self.style.SUCCESS(f"Đã tạo {len(FIGURES)} sản phẩm mẫu."))
