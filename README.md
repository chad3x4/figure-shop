# Figure Shop

An online store for figures and model kits, built with Django. Customers can browse and search products, fill a cart, place orders, and track them. Staff get an admin area for products, orders and announcements, plus a monthly revenue page.

The website itself is in Vietnamese.

![Home page](docs/home.jpg)

## Run it locally

You need Python 3.12 or newer (tested with Python 3.15). The commands below are for PowerShell on Windows, starting from the repository root.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python figure_shop\manage.py migrate
.venv\Scripts\python figure_shop\manage.py seed_demo
.venv\Scripts\python figure_shop\manage.py createsuperuser
.venv\Scripts\python figure_shop\manage.py runserver
```

Then open http://127.0.0.1:8000. The admin area is at `/admin/modes/`; sign in with the account you made with `createsuperuser`.

`seed_demo` adds 18 sample products using the images in this repository. Their prices and stock levels are made up. It does nothing if the database already has products or announcements.

Data is stored in SQLite, in `figure_shop/db.sqlite3`. That file is not committed.

## Store details

The owner's name, address, phone number and bank account are set in `SHOP` in `figure_shop/figure_shop/settings.py`. They are placeholders: replace them before taking real orders, because customers who pay by bank transfer are shown that account number.

## Tests

```powershell
.venv\Scripts\python figure_shop\manage.py test figures
```

## Images

Product images are converted to smaller WebP files the first time they are viewed, and saved in `figure_shop/figures/static/cache/`. The originals are not changed, and you can delete the cache folder at any time.
