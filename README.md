# Trust Monthly Contribution Management System

A clean, responsive, full-stack web application for managing monthly financial contributions made by members of a Trust. Built with **Angular** frontend, **Python FastAPI** backend, **SQLite** database, and **openpyxl** for Excel report generation.

---

## 1. Project Overview

The Trust Monthly Contribution Management System provides an easy-to-use platform for trust administrators to:
- **Track Members**: Register and manage trust members with contact details.
- **Record Monthly Contributions**: Log monthly member donations/contributions with member selection, month, amount (₹), and payment date.
- **Prevent Duplicate Payments**: Automatically prevents accidental double payments for the same member in the same month.
- **Real-Time Dashboard**: View key statistics including Total Members, Total Contributions (₹), Current Month Collection (₹), and Number of Payments Recorded.
- **Search & Filter Payments**: Filter records by month, member, or text search with live total recalculation.
- **Export to Excel**: Download professionally styled Excel spreadsheets (`.xlsx`) with headers, formatted currency amounts, and sum totals.

---

## 2. Technology Stack

### Frontend
- **Angular 22+**: Standalone components, reactive design
- **HTML5 & CSS3**: Modern styling with custom CSS variables and responsive media queries
- **Bootstrap Icons**: Vector icon library for intuitive UI elements
- **Angular HttpClient**: Direct communication with FastAPI REST endpoints

### Backend
- **Python 3.10+** (Python 3.13 supported)
- **FastAPI**: Modern, fast web framework with automatic OpenAPI Swagger documentation
- **Uvicorn**: High-performance ASGI server
- **SQLAlchemy 2.0**: Object Relational Mapping (ORM) and query builder
- **Pydantic 2.0**: Data validation and schema serialization
- **openpyxl**: Automated styled Excel workbook generation

### Database
- **SQLite (`trust.db`)**: Lightweight, self-contained relational database with foreign key relationships

---

## 3. Project Structure

```
MoneyContributionSystem/
├── backend/
│   ├── main.py              # FastAPI application, CORS middleware, API routes, startup seeding
│   ├── database.py          # SQLite database connection & SQLAlchemy sessionmaker
│   ├── models.py            # Member and Contribution SQLAlchemy ORM models
│   ├── schemas.py           # Pydantic schemas for request validation & response serialization
│   ├── crud.py              # Database query logic (CRUD operations & dashboard calculations)
│   ├── excel_export.py      # openpyxl Excel spreadsheet generator with formatting & totals
│   ├── test_backend.py      # Integration test script verifying database & API operations
│   ├── requirements.txt     # Python backend dependencies
│   └── trust.db             # SQLite database file (created automatically on startup)
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout/
│   │   │   │   ├── header/        # Header component (live date, admin profile, mobile toggle)
│   │   │   │   └── sidebar/       # Responsive navigation sidebar & quick Excel export action
│   │   │   ├── pages/
│   │   │   │   ├── dashboard/     # 4 Summary stat cards & quick action navigation
│   │   │   │   ├── members/       # Member management table, search, add/edit modal, delete
│   │   │   │   ├── contributions/ # Contribution entry form with dropdowns & validation
│   │   │   │   └── payment-records/ # Searchable/filterable payment table with Excel export
│   │   │   ├── services/
│   │   │   │   ├── member.ts       # MemberService communicating with /api/members
│   │   │   │   └── contribution.ts # ContributionService for /api/contributions, /dashboard, Excel
│   │   │   ├── app.config.ts      # Angular app config with provideHttpClient & provideRouter
│   │   │   ├── app.routes.ts      # Route configuration
│   │   │   ├── app.ts / app.html  # Root layout with responsive mobile navigation
│   │   │   └── app.css
│   │   ├── index.html             # Application entry HTML
│   │   ├── styles.css             # Global UI styles, alert banners, modal overlays
│   │   └── main.ts                # Angular bootstrap entry
│   ├── angular.json               # Angular CLI configuration
│   └── package.json               # Frontend dependencies & npm scripts
│
└── README.md                      # Complete system documentation
```

---

## 4. How to Run the Backend (Python FastAPI)

### Step 1: Open Terminal in `backend` Directory
```bash
cd backend
```

### Step 2: (Optional) Create and Activate Virtual Environment
**On Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```
*(Note: If `python` is not directly in your PATH, invoke using `py` or the full path such as `& "C:\Users\<user>\AppData\Local\Programs\Python\Python313\python.exe"`)*

### Step 3: Install Required Packages
```bash
pip install -r requirements.txt
```

### Step 4: Start FastAPI Server
```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```
- The backend will start on: **`http://127.0.0.1:8000`**
- Interactive Swagger API Documentation: **`http://127.0.0.1:8000/docs`**
- ReDoc Documentation: **`http://127.0.0.1:8000/redoc`**

> **Note on Initial Data**: On first startup, the application automatically creates `trust.db` and populates 10 sample members and records so you can immediately test the dashboard and table features.

---

## 5. How to Run the Frontend (Angular)

### Step 1: Open Terminal in `frontend` Directory
```bash
cd frontend
```

### Step 2: Install Node Dependencies (if not already installed)
```bash
npm install
```

### Step 3: Start the Angular Development Server
```bash
npm start
# or
ng serve
```
- Open your browser at: **`http://localhost:4200`**

### Step 4: Run Tests & Production Build
```bash
# Run unit tests
npm test -- --watch=false

# Compile production bundle
npm run build
```

---

## 6. REST API Endpoints

FastAPI exposes the following REST API endpoints:

### Member Endpoints
| Method | Endpoint | Description | Status Code |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/members` | Retrieve all registered members | 200 OK |
| `POST` | `/api/members` | Create a new member (`name`, `phone`) | 201 Created |
| `GET` | `/api/members/{id}` | Get a specific member by ID | 200 OK |
| `PUT` | `/api/members/{id}` | Update member name or phone | 200 OK |
| `DELETE`| `/api/members/{id}` | Delete member and cascade delete their payments | 200 OK |

### Contribution Endpoints
| Method | Endpoint | Description | Status Code |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/contributions` | Get contributions (filter by `?member_id=` or `?month=`) | 200 OK |
| `POST` | `/api/contributions` | Record a contribution (validates duplicate month/member) | 201 Created / 400 Bad Request |
| `GET` | `/api/contributions/{id}` | Get a specific contribution by ID | 200 OK |
| `PUT` | `/api/contributions/{id}` | Update a contribution record | 200 OK |
| `DELETE`| `/api/contributions/{id}` | Delete a contribution record | 200 OK |

### Dashboard & Export Endpoints
| Method | Endpoint | Description | Status Code |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/dashboard` | Returns summary statistics (`total_members`, `total_contributions`, `current_month_collection`, `payments_recorded`) | 200 OK |
| `GET` | `/api/export/excel` | Generates and downloads styled Excel sheet (`.xlsx`) | 200 OK (Streaming) |

---

## 7. Database Structure (SQLite)

The SQLite database file `trust.db` contains two relational tables:

### `members` Table
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | Primary Key, Auto-increment | Member ID |
| `name` | String(100) | Not Null, Indexed | Full name |
| `phone` | String(20) | Nullable | Optional phone number |
| `created_at` | DateTime | Default UTC now | Registration timestamp |

### `contributions` Table
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | Primary Key, Auto-increment | Contribution transaction ID |
| `member_id` | Integer | Foreign Key (`members.id`, ON DELETE CASCADE), Not Null | Associated member |
| `month` | String(20) | Not Null, Indexed | Month (e.g., "November") |
| `amount` | Float | Not Null, > 0 | Amount contributed in ₹ |
| `payment_date`| String(20) | Not Null | Date of payment (`YYYY-MM-DD`) |
| `created_at` | DateTime | Default UTC now | Record creation timestamp |

---

## 8. Duplicate Payment Protection

To prevent accidental double contributions, the system applies both frontend and backend checks:
- If an admin submits a contribution for **Abdul Rahman** for the month of **November**, and later attempts to record another contribution for **Abdul Rahman** for **November**, the backend returns:
  ```json
  {
    "detail": "Contribution for this member and month already exists."
  }
  ```
- The Angular frontend intercepts this HTTP 400 response and displays the exact warning banner directly on the form so the admin can rectify the entry without losing other field inputs.

---

## 9. How Excel Export Works

1. The user clicks **"Export to Excel"** in the sidebar, on the dashboard, or in the Payment Records header.
2. The Angular `ContributionService` sends an HTTP GET request to `/api/export/excel`.
3. The FastAPI backend queries all contribution records joined with member details.
4. `excel_export.py` generates an in-memory workbook using `openpyxl`:
   - Adds a title banner: `"TRUST MONTHLY CONTRIBUTION MANAGEMENT SYSTEM"`
   - Adds a generation timestamp and summary metadata
   - Adds column headers: `S.No`, `Member Name`, `Month`, `Amount (₹)`, `Payment Date`
   - Applies alternating zebra striping and cell borders
   - Formats amounts as Indian Currency (`₹#,##0.00`)
   - Computes a total summary row with double underlines
   - Auto-adjusts column widths
5. FastAPI streams the file back as `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` with `Content-Disposition: attachment`.
6. The frontend creates a transient object URL (`window.URL.createObjectURL(blob)`) and triggers an automatic browser download named `trust_contributions_YYYY-MM-DD.xlsx`.

---

## 10. How Frontend Communicates with Backend

```
[ Angular Single Page App ]
       │
       │ HTTP GET / POST / PUT / DELETE via Angular HttpClient
       ▼
[ FastAPI REST API (port 8000) ]
       │
       ├── CORS Middleware (permits requests from Angular)
       ├── Pydantic Schemas (validates input parameters)
       ├── CRUD Operations (SQLAlchemy Session)
       │
       ▼
[ SQLite Database (trust.db) ]
       │
       ▼ (On Export)
[ openpyxl StreamingResponse ]
       │
       ▼ (Downloads file in browser)
[ .xlsx Excel File ]
```

All API URLs are centralized inside `src/app/services/member.ts` and `src/app/services/contribution.ts` for clean code organization.

---

## 11. Member Self-Service Submission (Google Form-Style)

Trust members do **not** need to wait for an administrator to type their contributions. Two options are supported:

### Option A: Built-in Member Submission Portal (Ready to Use)
A clean, responsive Google Form-styled page is built directly into the application at:
```
http://localhost:4200/submit-payment
```
**Features:**
- Shareable link that opens on any smartphone or browser.
- Members select their name, month, amount (₹), payment date, payment mode (UPI, NetBanking, Cash), and optional Bill / Transaction UTR reference.
- Immediately performs duplicate payment checks and saves the record into `trust.db`.
- Provides the member with an instant confirmation card and printable digital receipt.
- The administrator can copy this link anytime from **Payment Records** or the **Dashboard** via the **"Share Member Form Link"** button.

### Option B: Connecting an Actual Google Form (via Google Apps Script)
If you prefer to distribute a live Google Form link (`forms.google.com`):
1. Create a Google Form with fields:
   - `Member Name` (Multiple choice or Short answer)
   - `Month` (Dropdown)
   - `Amount` (Number)
   - `Payment Date` (Date)
   - `Transaction / Bill ID` (Short answer)
2. In Google Forms, click the **Three Dots (⋮) &rarr; Script Editor**.
3. Paste the following Apps Script code:
```javascript
function onFormSubmit(e) {
  var responses = e.response.getItemResponses();
  var memberName = responses[0].getResponse();
  var month = responses[1].getResponse();
  var amount = parseFloat(responses[2].getResponse());
  var paymentDate = responses[3].getResponse();
  var transactionId = responses.length > 4 ? responses[4].getResponse() : "";

  // 1. Look up member ID from FastAPI
  var backendUrl = "http://YOUR_SERVER_IP:8000/api";
  var membersResponse = UrlFetchApp.fetch(backendUrl + "/members");
  var members = JSON.parse(membersResponse.getContentText());
  var member = members.find(function(m) {
    return m.name.toLowerCase() === memberName.toLowerCase();
  });

  if (!member) return;

  // 2. Post contribution to FastAPI backend
  var payload = {
    member_id: member.id,
    month: month,
    amount: amount,
    payment_date: paymentDate,
    payment_mode: "Google Form / UPI",
    transaction_id: transactionId
  };

  var options = {
    method: "post",
    contentType: "application/json",
    payload: JSON.stringify(payload),
    muteHttpExceptions: true
  };

  UrlFetchApp.fetch(backendUrl + "/contributions", options);
}
```
4. Set an **Installable Trigger**: Select `onFormSubmit` &rarr; Event Source: `From form` &rarr; Event Type: `On form submit`.
5. Whenever a member submits the Google Form, it posts directly to your FastAPI backend and saves into SQLite!

