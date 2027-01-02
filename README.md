# Jotemo Agencies

Jotemo Agencies is a Django real-estate and property-management system for Naivasha, Kenya. It combines a public property listing website with role-based administration and agent workspaces for managing properties, tenants, rent-payment records, and customer inquiries.

The project uses Django templates and server-rendered dashboards, Tailwind CSS 4 for styling, React with Vite for interactive UI components, SQLite for local development, and PostgreSQL through `DATABASE_URL` for hosted environments.

## Features

### Public website

- Home page with a featured-property section
- Property catalogue with location, price, status, room details, and image galleries
- Individual property detail pages using unique slugs
- About, services, and contact pages
- Responsive desktop and mobile navigation
- Contact inquiry form with basic validation

### Admin workspace

Available at `/dashboard/admin/`:

- Portfolio overview with property, tenant, and inquiry metrics
- Create, view, edit, and delete property listings
- Upload multiple images for a property
- Manage property status, location, type, listing type, price, rooms, size, and assigned caretaker
- Create, edit, deactivate, and delete admin or agent accounts
- Assign role groups to users
- Register, edit, and delete tenants
- Review, assign, and resolve inquiries
- Read-only inquiry API at `/dashboard/admin/inquiries/api/`

The Django admin interface is also available at `/admin/`.

### Agent workspace

Available at `/dashboard/agent/`:

- Overview metrics for properties, active tenants, inquiries, and rent due
- View property listings and update property status
- View tenant records and current-month payment status
- Mark a tenant as paid or unpaid
- Store an optional M-Pesa or bank reference and payment date
- Send a rent reminder to one tenant or all unpaid active tenants
- View and update inquiry status
- Separate agent and admin session cookies, allowing both dashboards to remain logged in at the same time in one browser

### Communications

- Tenant reminders are sent through the Brevo API when `BREVO_API_KEY` is configured
- Django's configured email backend is used when Brevo is not configured
- Django's console email backend is the local fallback

## Design Strategy

The design strategy is derived from `documentation.txt` and focuses on clear separation of responsibility:

- **Admin is the system owner:** an administrator manages properties, staff, agents, tenants, caretakers, and inquiries.
- **Agents manage assigned operations:** each agent has a dashboard for properties, tenant records, inquiries, and monthly rent activity.
- **Caretakers connect to properties:** every property can record an assigned caretaker, and agents can manage the operational details for their portfolio.
- **Properties support varied real-estate listings:** houses, apartments, plots, commercial properties, rooms, sale listings, rental listings, status, and location are represented.
- **Tenancy is separate:** tenants are linked to properties and units and have their own rent, lease-start, status, and monthly payment records.
- **Support is customer-facing:** public inquiries are stored centrally, then reviewed and assigned by an admin or handled in the agent workspace.
- **Billing reminders are operationally important:** the system identifies unpaid active tenants and sends reminder notifications.
- **Receipts and payment confirmation should be branded:** future receipt integrations should include Jotemo Agencies branding and payment information.

The planned payment flow is to notify tenants around the 20th or 25th of each month and send a follow-up reminder near the 30th if payment has not been recorded. This reduces confusion when a tenant has paid earlier and the agent is not aware.

M-Pesa payment integration and SMS provider integration are planned improvements. A production implementation should reconcile M-Pesa callbacks or payment references with `RentPayment` records rather than relying only on manual status updates.

### Visual system

The interface uses a consistent Naivasha real-estate identity:

- Forest green for primary branding and navigation
- Deep crimson for important accents and active dashboard items
- Soft green success surfaces and red error surfaces
- Fanwood Text for display, headline, and heading text
- Lato for titles, labels, and body copy
- Source Code Pro for monospace text
- Responsive gutters, consistent border radii, and accessible mobile navigation
- Tailwind theme tokens in `static/css/input.css`

## Project Structure

```text
JotemoAgencies/
|-- Admin/                  Admin dashboard views, URLs, and templates
|-- Agent/                  Authentication, agent dashboard, reminders, and templates
|-- JotemoAgencies/         Django project settings, URLs, middleware, and views
|-- Properties/             Property and property-image models, catalogue, and templates
|-- Support/                Public inquiry form and inquiry model/API
|-- Tenancy/                Tenant and monthly rent-payment models
|-- media/                  Uploaded property media
|-- static/
|   |-- css/                Tailwind input and compiled CSS
|   |-- js/                 React/Vite entry and compiled JavaScript
|   `-- images/             Static website images
|-- templates/              Public website templates
|-- db.sqlite3              Local SQLite database
|-- documentation.txt       Original system design notes
|-- manage.py
|-- requirements.txt
|-- package.json
`-- vite.config.mjs
```

## Data Model

| Model | Purpose |
|---|---|
| `Property` | Listing title, slug, location, type, listing type, price, status, rooms, size, caretaker name, and description |
| `PropertyImage` | One or more images attached to a property |
| `Tenant` | Tenant identity, contact details, linked property, unit, rent amount, lease start, and status |
| `RentPayment` | Monthly rent due, amount paid, status, payment reference, and payment date |
| `Inquiry` | Customer name, contact details, optional property, message, status, and assigned user |
| Django `User` and `Group` | Authentication plus `Admin` and `Agent` roles |

## Requirements

- Python 3.12 or newer
- Django 6.1
- Node.js and npm
- A virtual environment is recommended
- SQLite for local development
- Optional PostgreSQL database or hosted database URL
- Optional Supabase project for media storage
- Optional Brevo account/API key for production email

## Local Setup

### 1. Create and activate a virtual environment

From the project directory:

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS/Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install Python dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Install frontend dependencies

```bash
npm install
```

### 4. Create the local environment file

Create `.env` in the project root if you need to override the defaults.


### 5. Apply database migrations

```bash
python manage.py migrate
```

### 6. Create an administrator

```bash
python manage.py createsuperuser
```

The superuser is automatically treated as an admin by the application. Additional admin and agent accounts can be created from `/dashboard/admin/users/`.

The role groups are created automatically when the admin user-management page is opened.

### 7. Build the frontend assets

For one build that compiles both JavaScript and CSS:

```bash
npm run build
```

For Tailwind development with automatic rebuilding:

```bash
npm run watch:css
```

### 8. Start Django

```bash
python manage.py runserver
```

Open `http://127.0.0.1:8000/`.

## Main Routes

| Area | Route |
|---|---|
| Home | `/` |
| About | `/about/` |
| Services | `/services/` |
| Properties | `/properties/` |
| Property detail | `/properties/<slug>/` |
| Contact/inquiries | `/contacts/` |
| Login | `/login/` |
| Logout | `/logout/?role=admin` or `/logout/?role=agent` |
| Admin dashboard | `/dashboard/admin/` |
| Admin users | `/dashboard/admin/users/` |
| Admin properties | `/dashboard/admin/properties/` |
| Admin tenants | `/dashboard/admin/tenants/` |
| Admin inquiries | `/dashboard/admin/inquiries/` |
| Agent dashboard | `/dashboard/agent/` |
| Agent properties | `/dashboard/agent/properties/` |
| Agent tenants | `/dashboard/agent/tenants/` |
| Agent inquiries | `/dashboard/agent/inquiries/` |
| Django admin | `/admin/` |

## Typical Workflows

### Add and publish a property

1. Sign in with an admin account.
2. Open **Properties** in `/dashboard/admin/properties/`.
3. Enter the title, location, property type, listing type, price, status, rooms, size, and caretaker.
4. Upload up to 20 property images.
5. Save the listing. It becomes available on the public property catalogue.

### Register a tenant

1. Open **Tenants** in the admin dashboard.
2. Enter the tenant name, phone, optional email, property, unit number, rent amount, lease start, and status.
3. Use the agent or admin workspace to review monthly rent status.

### Record rent

1. Open **Agent Tenants**.
2. Find the tenant for the current month.
3. Mark the tenant paid and optionally add an M-Pesa or bank payment reference.
4. Marking the tenant again as paid toggles the record back to unpaid.

### Send reminders

- Send an individual reminder from the tenant row.
- Send all reminders for unpaid active tenants for the current month.
- Reminders are sent only to tenants with an email address.
- Already-paid tenants are skipped.

### Handle an inquiry

1. A visitor submits `/contacts/`.
2. The inquiry appears in the admin or agent dashboard.
3. Set status to `New`, `Assigned`, or `Resolved`.
4. Admins can assign a Django user as the assigned agent.

## Environment and Deployment

### Variables

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Django signing and encryption key; set a strong unique value in production |
| `DEBUG` | Set to `True` for development and `False` for production |
| `ALLOWED_HOSTS` | Comma-separated hostnames |
| `CSRF_TRUSTED_ORIGINS` | Comma-separated trusted origins |
| `DATABASE_URL` | PostgreSQL or other supported database URL; SQLite is used when empty |
| `DEFAULT_FROM_EMAIL` | Default sender for Django email |
| `BREVO_API_KEY` | Enables the Brevo API reminder sender |
| `BREVO_SENDER_EMAIL` | Verified Brevo sender address |
| `BREVO_SENDER_NAME` | Display name for reminder emails |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_KEY` | Supabase service key |
| `SUPABASE_BUCKET` | Supabase bucket; defaults to `property_images` |

Never commit `.env`, database credentials, API keys, or real Supabase credentials to source control.

### Static and media files

The project uses WhiteNoise for static files and Django Supabase storage for the default media backend. Before deploying, configure Supabase storage and run:

```bash
npm run build
python manage.py collectstatic --noinput
python manage.py migrate
```

For local development, ensure `media/` is writable and verify that the configured storage backend is appropriate for your environment.

## Testing and Validation

Run Django checks and tests:

```bash
python manage.py check
python manage.py test
```

Validate frontend assets:

```bash
npm run build
```

Before deployment, verify user roles, migrations, media uploads, email credentials, static assets, allowed hosts, and database backup/recovery.

## Current Limitations and Planned Improvements

- Automated M-Pesa payment reconciliation is not yet implemented.
- Automatic 20th/25th and 30th monthly reminders are planned but are not scheduled in the current code.
- SMS delivery is planned but has no provider integration yet.
- Tenant payment records are manual or require an entered reference.
- The current property caretaker field is stored as a name rather than a separate caretaker model.
- The agent property query currently exposes the full property portfolio rather than property-specific agent assignments.
- No recurring job scheduler or Celery/cron configuration is included.
