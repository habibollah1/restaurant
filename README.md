# Anarak Restaurant

Anarak is a full-stack restaurant ordering platform. The repository contains a Django REST API and a React single-page application for browsing a food catalog, managing carts, placing orders, and starting Zarinpal payments.

The user interface is Persian and uses a right-to-left layout.

## Features

### Backend

- Food catalog with search, filtering, sorting, and pagination
- Food categories
- Food comments
- Guest carts identified by the `X-Cart-Token` header
- Authenticated customer carts
- Guest cart merge after login
- Admin-only coupon records, plus coupon application on a customer cart
- Order creation from a cart, order details, and order cancellation
- Customer profile at `/customers/me/`
- JWT authentication with token refresh, verify, and logout
- User registration and password reset through Djoser
- Optional email control through `DJANGO_EMAIL_ENABLED`
- Request rate limiting
- A management command that expires unpaid orders
- Zarinpal payment request, callback, verification, and status handling
- Optional online payment control through `DJANGO_ONLINE_PAYMENT_ENABLED`
- OpenAPI schema and Swagger UI
- Django administration panel

Unpaid-order expiration and its schedule are separate:

- The backend includes `python manage.py expire_unpaid_orders`.
- Development Compose does not schedule that command.
- Production Compose defines an `expire-orders` service that runs the command on an interval.

### Frontend

- Restaurant homepage and food menu
- Category listing and food detail pages
- Shopping cart and checkout pages
- Registration, login, and password reset pages
- Order history and order detail pages
- Payment result pages
- Customer profile and About page
- Persian interface with RTL layout

Checkout creates an order from the current cart. Payment is started from the order detail page.

## Technology Stack

### Backend

| Technology | Version |
|---|---|
| Python | 3.12 in the backend Docker image |
| Django | 5.2.18 |
| Django REST Framework | 3.16.0 |
| Simple JWT | 5.5.1 |
| Djoser | 2.3.3 |
| drf-spectacular | 0.30.0 |
| MySQL | 8.0 |
| Gunicorn | 23.0.0 |

Development Compose runs Django with `runserver`. Gunicorn is the process configured for the production Compose overlay.

### Frontend

| Technology | Version |
|---|---|
| React | 19.3.1 |
| React Router DOM | 7.18.5 |
| Vite | 8.3.5 |
| Tailwind CSS | 4.3.3 |
| Node.js | 22 in the frontend Docker image |

The React, React Router, Vite, and Tailwind versions above are the versions locked in `frontend/package-lock.json`.

Local frontend development needs Node.js and npm. The locked `react-router-dom` package declares Node.js `>=20`. Node.js 22 is the version used by `frontend/Dockerfile`, not a separately verified requirement for every local machine.

### Infrastructure

- Docker and Docker Compose
- MySQL
- Nginx in the production Compose overlay
- Gunicorn in the production Compose overlay

## Architecture

The backend and frontend are separate applications.

During development:

- Django serves the REST API on port `8000`.
- MySQL runs as a Docker Compose service and is published on `127.0.0.1:3307`.
- Vite serves the frontend separately from development Compose.
- Vite proxies API paths to `http://localhost:8000`.
- Vite uses its default port `5173` unless that port is unavailable. If Vite selects another port, update the local CORS, CSRF, and frontend URL settings to match.

Development Compose starts only the Django backend and MySQL. It does not start the React development server, Nginx, or the unpaid-order scheduler.

## Getting Started

### Requirements

- Git
- Docker Desktop, or Docker Engine with Docker Compose
- Node.js and npm for local frontend development

### 1. Clone the repository

```bash
git clone https://github.com/habibollah1/restaurant.git
cd restaurant
```

### 2. Configure environment variables

Create a private backend environment file from the example:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

`.env.example` contains placeholders and local development defaults. Replace placeholder values before starting the stack, including:

- `DJANGO_SECRET_KEY`
- `DJANGO_DATABASE_PASSWORD`
- `DJANGO_DATABASE_ROOT_PASSWORD`

Keep `DJANGO_DATABASE_HOST=db` when the backend runs in development Compose.

`ZARINPAL_MERCHANT_ID` is empty in the development section of `.env.example`. The payment gateway rejects a payment request when the merchant ID is not configured. Set a valid merchant ID before starting a Zarinpal payment.

`DJANGO_EMAIL_ENABLED` and `DJANGO_ONLINE_PAYMENT_ENABLED` default to `True`. SMTP and live online payment can be left temporarily unavailable for an initial deployment by setting the matching flag to `False`. When email is disabled, starting recovery through `POST /auth/users/reset_password/` and `POST /auth/users/reset_username/` returns HTTP 503. Starting a Zarinpal payment requires online payment to be enabled. An unpaid order without a Payment may be expired and canceled by `expire_unpaid_orders` after the TTL. See `.env.example` and `docs/PRODUCTION.md`.

Do not commit `.env`. Do not put real secrets in `.env.example` or in this README.

The frontend can run with the default empty API base URL. In that mode, Vite proxies API requests to the local backend. If the API is hosted on another origin, copy `frontend/.env.example` and set `VITE_API_BASE_URL`.

### 3. Start the backend and database

From the repository root:

```bash
docker compose up --build
```

This starts:

- Django on `http://localhost:8000`
- MySQL, reachable from the host at `127.0.0.1:3307`

The backend container entrypoint runs migrations when `RUN_MIGRATIONS=1`. The development example sets that value.

### 4. Start the frontend

In a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

Vite prints the local URL after startup. With the default Vite port, that URL is `http://localhost:5173`.

## API Documentation

When the backend is running with development settings and `DJANGO_DEBUG=True`:

- Swagger UI: `http://localhost:8000/api/docs/`
- OpenAPI schema: `http://localhost:8000/api/schema/`

Those documentation routes are public while `DEBUG` is true. When `DEBUG` is false, they are limited to staff users.

Protected endpoints expect this header:

```text
Authorization: JWT <access-token>
```

The API uses the `JWT` prefix. It does not use `Bearer`.

## Authentication and Guest Carts

Authentication uses Djoser and Simple JWT:

- `POST /auth/users/` registers a user
- `POST /auth/jwt/create/` returns tokens
- `POST /auth/jwt/refresh/` refreshes the access token
- `POST /auth/jwt/verify/` verifies a token
- `POST /auth/jwt/logout/` blacklists a refresh token
- `POST /auth/users/reset_password/` starts password reset when email is enabled
- `POST /auth/users/reset_password_confirm/` confirms password reset

Guest carts do not use JWT. Creating an anonymous cart returns a `guest_token`. Later guest cart requests must send that value in the `X-Cart-Token` header.

After login, the guest cart can be merged into the authenticated cart with `POST /carts/merge/`. That request needs both the JWT header and `X-Cart-Token`.

Coupon application is separate from coupon administration. A logged-in customer applies a coupon with `POST /carts/{id}/apply_coupon/`. Guests cannot apply coupons.

## Main API Endpoints

| Endpoint | Description |
|---|---|
| `/foods/` | Food catalog |
| `/foods/{id}/comments/` | Comments for one food |
| `/categories/` | Food categories |
| `/coupons/` | Admin-only coupon management |
| `/customers/me/` | Authenticated customer profile |
| `/carts/` | Create or inspect carts |
| `/carts/current/` | Current cart for the logged-in user or guest token |
| `/carts/{id}/items/` | Cart items |
| `/carts/{id}/apply_coupon/` | Apply a coupon to a customer cart |
| `/carts/merge/` | Merge a guest cart into the authenticated cart |
| `/orders/` | Create and list orders |
| `/orders/{id}/cancel/` | Cancel an order |
| `/auth/users/` | Registration and account routes |
| `/auth/jwt/create/` | Obtain JWT tokens |
| `/auth/jwt/refresh/` | Refresh an access token |
| `/payments/start/` | Start a Zarinpal payment for an order when online payment is enabled |
| `/payments/callback/` | Zarinpal callback |
| `/payments/status/` | Payment status for an owned order |

Swagger UI is the complete API reference for the routes exposed by the current backend.

## Payment Integration

The repository includes a Zarinpal integration with:

- Payment request creation
- Sandbox and production gateway configuration
- Amount conversion from toman to rial
- Payment verification
- Callback handling and redirect to frontend result pages
- Payment status lookup for the order owner

Development settings may keep `ZARINPAL_SANDBOX=true`. Production settings require `ZARINPAL_SANDBOX` to be explicitly `false`. A merchant ID is required when `DJANGO_ONLINE_PAYMENT_ENABLED` is `True`, which is the default.

The payment flow is implemented in code. A successful live production transaction has not been independently verified in this repository documentation. Starting a payment also requires online payment to be enabled and a configured `ZARINPAL_MERCHANT_ID`. Temporary disablement of SMTP or online payment is described in `.env.example` and `docs/PRODUCTION.md`.

## Testing

The repository contains backend Django tests and frontend tests written with Node.js `node:test`.

Backend tests live under `menu/tests/`, `payments/tests/`, and the `core` app. A standard Django invocation is:

```bash
python manage.py test
```

That command needs a Python environment with the project dependencies and database settings. It was not executed while this README was written. Whether the Compose MySQL user can create the test database was not verified here.

The frontend has seven `*.test.js` files and no npm `test` script. Those files use `node:test`. Some of them load JSX through Vite. A Node test-runner invocation has not been verified for this README.

No passing test result is claimed.

## Project Structure

```text
restaurant/
├── config/                 # Django settings, URLs, and OpenAPI schema
├── core/                   # Custom user model and authentication routes
├── menu/                   # Catalog, carts, orders, coupons, and comments
├── payments/               # Zarinpal payment integration
├── frontend/               # React frontend
├── docker/                 # Backend entrypoint and helper scripts
├── nginx/                  # Nginx configuration for production Compose
├── docs/                   # Additional project documentation
├── Dockerfile
├── docker-compose.yml
├── docker-compose.prod.yml
├── requirements.txt
└── .env.example
```

## Production Deployment

Production-oriented Compose and Nginx files are present:

- `docker-compose.yml`
- `docker-compose.prod.yml`
- `nginx/`
- `docs/PRODUCTION.md`

`docs/PRODUCTION.md` describes production environment variables and runtime layout. That document still refers to the earlier Parsian brand in places, so treat the current code and Compose files as the source of truth when the document and the repository differ.

This README does not claim that production deployment, HTTPS, or live payment processing has been completed or verified in a target environment. Those items need to be checked on the deployment host before they are treated as operational.

## Project Status

Anarak currently includes:

- Django REST APIs for catalog, carts, orders, authentication, and payments
- A React frontend for the ordering flow
- Development and production Docker Compose files
- OpenAPI and Swagger documentation
- Backend and frontend test files

The following items remain unverified or incomplete for a public release claim:

- Current backend and frontend test results
- A successful live Zarinpal transaction
- Production HTTPS and deployment verification
- A repository license

## License

No license file is included in this repository. Contact the repository owner before reusing or distributing the code.
