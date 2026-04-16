# FitStore
> Django 6 e-commerce магазин фітнес-товарів — спортивне харчування, обладнання, одяг, аксесуари.

## Quick Facts

| | |
|---|---|
| **Stack** | Python 3, Django 6.0.1, PostgreSQL (psycopg 3), vanilla JS |
| **Run dev server** | `cd fitness && python manage.py runserver` |
| **Run migrations** | `cd fitness && python manage.py migrate` |
| **Make migrations** | `cd fitness && python manage.py makemigrations` |
| **Seed data** | `cd fitness && python manage.py seed_products` |
| **Django shell** | `cd fitness && python manage.py shell` |
| **Install deps** | `pip install -r fitness/requirements.txt` |
| **Virtual env** | `.venv/` at project root |
| **Admin** | `/admin/` — superuser only |

## Key Directories

- `fitness/` — Django project root (contains `manage.py`)
- `fitness/fitness/` — Project config package (settings, urls, wsgi, asgi)
- `fitness/accounts/` — Custom email-based auth app (User model, login, register, profile)
- `fitness/shop/` — Main e-commerce app (products, categories, cart, orders, wishlist, promo codes)
- `fitness/templates/` — Django HTML templates (base, auth, shop pages, account dashboard)
- `fitness/static/` — CSS, JS, favicon
- `fitness/media/` — User-uploaded product images (uploads to `products/`)
- `fitness/shop/management/commands/` — Custom management commands

## Code Style

- Python 3, Django 6.0.1 conventions throughout
- Snake_case for variables/functions, PascalCase for classes, UPPER_CASE for constants
- Use `select_for_update()` inside `transaction.atomic` for any stock or inventory mutation
- Never hardcode secrets — read all sensitive values from `.env` via `python-dotenv`
- Cart is dual-mode: anonymous users → `request.session["cart"]` dict keyed by string product ID; authenticated users → `Cart` + `CartItem` DB models
- All cart/wishlist/search AJAX endpoints return `{"ok": true/false, ...}` JSON — never redirect
- Always use `product.final_price` (not raw `product.price`) in cart totals and order line items
- `merge_session_into_user()` must be called immediately after every `auth.login()`

## Git Conventions

- Branches: `feat/description`, `fix/description`, `refactor/description`, `chore/description`
- Commits: `feat: add X`, `fix: resolve Y`, `refactor: simplify Z`, `chore: update deps`
- PR titles match the commit style; include a short test plan in the PR body

## Critical Rules

### Cart & Stock

- Every cart mutation (`add`, `update`, `remove`) must validate `product.in_stock()` and quantity ≤ `product.stock_quantity`
- Never bypass `select_for_update()` in `_place_order_from_cart()` — it prevents overselling under concurrent checkouts
- Any new cart-related view must handle both session (anonymous) and DB (authenticated) modes
- CartItem quantity is validated to 1–999 at the model level; enforce the same in view logic

### Orders

- Order creation must be wrapped in `@transaction.atomic` — no exceptions
- Snapshot `product.title` and `product.final_price` into `OrderItem.title` / `OrderItem.unit_price` at purchase time; never reference live product data from a historical order
- Decrement `product.stock_quantity` atomically inside the same transaction as order creation
- After successful order: clear the user's cart completely

### Authentication

- Auth uses email as `USERNAME_FIELD` — never query `User.objects.get(username=...)`
- Always import the custom model: `from accounts.models import User` or use `get_user_model()`
- Profile form phone field uses regex `^\+?[\d\s\-()]{7,20}$` — keep validation consistent

### Security

- All state-changing forms and AJAX endpoints require CSRF tokens
- Never expose raw DB errors or stack traces in API JSON responses
- Admin stats view (`/admin/shop/order/stats/`) is staff-only — protect with `@staff_member_required`
- Card validation (16-digit number, MM/YY expiry, 3–4 digit CVC) must also run server-side — never trust JS validation alone
- PromoCode.users M2M restricts promo codes to specific users — always check membership before applying

### Templates

- All pages must extend `base.html` — never create standalone HTML files
- Use `{% url 'name' %}` for every internal link — never hardcode paths
- Context processor `header_counts` injects `cart_count` and `wishlist_count` globally — do not recalculate in individual views
- Toast notifications are triggered via the toast system in `base.html` — pass messages through `django.contrib.messages`

## Testing

- Write tests for all new views, models, and business logic
- Use Django's `TestCase` for DB-hitting tests
- Always test both anonymous and authenticated flows for cart, wishlist, and checkout
- Stock edge cases to cover: zero stock, exact stock quantity, quantity above stock limit, concurrent checkouts
- Order tests must verify: stock decremented, cart cleared, OrderItem prices snapshotted correctly

## Agent Activation

> **Rule:** for any new backend feature, invoke **feature-planner** first. Only after the plan is approved, proceed to the implementation agents.

| Task | Agent | Model |
| --- | --- | --- |
| Planning a new feature or significant refactor | **feature-planner** | Opus |
| Reviewing any written/changed Python/Django code | **code-reviewer** | Opus |
| Implementing cart, orders, products, wishlist, promos | **shop-feature** | Sonnet |
| Creating or reviewing database migrations | **db-migration** | Sonnet |
| Commits, branches, pull requests | **github-workflow** | Sonnet |

### Typical workflow for a new feature

1. `feature-planner` → produces step-by-step plan
2. `db-migration` → implements model + migration changes (if any)
3. `shop-feature` → implements views, URLs, templates, JS
4. `code-reviewer` → reviews all changes
5. `github-workflow` → commits and opens PR

## Common Commands

```bash
# Development
cd fitness && python manage.py runserver            # Start dev server on :8000
cd fitness && python manage.py shell                # Django interactive shell

# Database
cd fitness && python manage.py makemigrations       # Generate migration files
cd fitness && python manage.py migrate              # Apply all pending migrations
cd fitness && python manage.py seed_products        # Seed 20 sample products
cd fitness && python manage.py createsuperuser      # Create admin superuser

# Static files
cd fitness && python manage.py collectstatic        # Collect static files for production

# Dependencies
pip install -r fitness/requirements.txt             # Install all dependencies
pip freeze > fitness/requirements.txt               # Update requirements file

# Git
git checkout -b feat/description                    # New feature branch
git add -p                                          # Stage changes interactively
git commit -m "feat: add description"               # Conventional commit
```
