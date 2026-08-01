# Adaptive FraudShield

## Adaptive AI-Based Behavioral Fraud Prevention System for Secure Digital Transactions

A production-quality, full-stack fraud **prevention** system that analyzes transactions **before** payment authorization using LSTM deep learning, behavioral profiling, and a dynamic risk engine with explainable AI.

---

## Key Innovation

> **This system PREVENTS fraud before payment, not after.**
> Money is never deducted until the transaction passes through a 10-dimension risk analysis engine.

---

## Features

| # | Feature | Description |
|---|---------|-------------|
| 1 | Behavioral Profiling | Auto-learns user spending patterns, merchants, locations, devices |
| 2 | Pre-Transaction Analysis | 10-dimension risk scoring before payment authorization |
| 3 | LSTM Deep Learning | TensorFlow/Keras neural network for fraud probability prediction |
| 4 | Dynamic Risk Engine | Auto-approve / OTP / Hold / Block based on risk score |
| 5 | Explainable AI | Shows WHY a transaction is risky with contribution percentages |
| 6 | Live Transaction Stream | Real-time WebSocket monitoring with 2-second updates |
| 7 | Real-Time Monitoring | Start/stop monitoring with live counters and charts |
| 8 | Fraud Prevention | Transaction hold mechanism - money NOT transferred until verified |
| 9 | OTP Authentication | 6-digit OTP with countdown, resend, and max attempts |
| 10 | Adaptive Learning | System learns when users approve suspicious transactions |
| 11 | Fraud Alerts | Browser notifications, email/SMS simulation, alert history |
| 12 | Case Management | Analyst workflow: Open, Investigate, Resolve, False Positive |
| 13 | Behavior Timeline | 30-day charts for spending, merchants, locations, devices |
| 14 | Risk Analytics | Pie charts, bar charts, heatmaps, radar charts, timelines |
| 15 | Transaction Simulator | Generate 100-5000 realistic transactions for testing |
| 16 | Decision Engine | Four-tier: Low=Approve, Medium=OTP, High=Hold, Critical=Block |
| 17 | Audit Logs | Complete trail: User, Action, Time, Decision, Reason |
| 18 | Export | PDF, CSV, Excel reports with professional formatting |
| 19 | Dark/Light Mode | Toggle between themes with persistent preference |
| 20 | Responsive Design | Desktop, tablet, and mobile optimized |

---

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| Backend | Python, Flask, Flask-Login, Flask-Mail, SQLAlchemy, SQLite |
| AI/ML | TensorFlow/Keras (LSTM), Scikit-learn, NumPy, Pandas |
| Frontend | HTML5, CSS3, Bootstrap 5, JavaScript, AJAX, Chart.js, Plotly |
| Real-time | Flask-SocketIO, WebSockets |
| Security | bcrypt, OTP Authentication, RBAC, Session Management, CSRF Protection |
| Export | ReportLab (PDF), OpenPyXL (Excel), CSV |

---

## Installation

```bash
# 1. Clone or navigate to the project
cd Adaptive_FraudShield

# 2. Create virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/Mac

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the application
python app.py

# 5. Open browser
# http://127.0.0.1:5000
```

### Demo Accounts

| Role | Username | Password |
|------|----------|----------|
| Admin | admin | admin123 |
| Customer | john | pass123 |
| Customer | jane | pass123 |
| Analyst | analyst | analyst123 |

---

## Project Structure

```
Adaptive_FraudShield/
├── app.py                    # Main application entry point
├── config.py                 # Configuration settings
├── extensions.py             # Flask extension initialization
├── requirements.txt          # Python dependencies
├── README.md                 # Documentation
├── database.db               # SQLite database (auto-created)
│
├── models/                   # SQLAlchemy database models
│   ├── user.py               # User model with RBAC
│   ├── transaction.py        # Transaction tracking
│   ├── behavior_profile.py   # Behavioral profiling
│   ├── device.py             # Device fingerprinting
│   ├── location.py           # Location tracking
│   ├── otp.py                # OTP management
│   ├── alert.py              # Alert notifications
│   ├── risk_score.py         # Risk score history
│   ├── audit_log.py          # Audit trail
│   └── case.py               # Fraud case management
│
├── services/                 # Business logic layer
│   ├── fraud_engine.py       # Core 10-dimension fraud analysis
│   ├── ml_model.py           # LSTM deep learning model
│   ├── behavior_service.py   # Behavioral profiling service
│   ├── transaction_service.py # Transaction orchestration
│   └── alert_service.py      # Alert management
│
├── api/                      # Flask blueprint routes
│   ├── auth.py               # Login, register, forgot password
│   ├── customer.py           # Customer dashboard & payments
│   ├── admin.py              # Admin dashboard & management
│   ├── analyst.py            # Analyst dashboard & cases
│   └── monitoring.py         # Real-time monitoring
│
├── utils/                    # Utility modules
│   ├── security.py           # Password hashing, OTP, decorators
│   ├── helpers.py            # Merchant data, generators
│   └── export.py             # PDF, CSV, Excel export
│
├── templates/                # Jinja2 HTML templates
│   ├── base.html             # Master layout with sidebar
│   ├── auth/                 # Login, register, forgot password
│   ├── customer/             # Customer dashboard, transactions
│   ├── admin/                # Admin dashboard, users, reports
│   ├── analyst/              # Analyst dashboard, cases
│   ├── monitoring/           # Live monitoring dashboard
│   └── errors/               # 403, 404 error pages
│
├── static/                   # Static assets
│   ├── css/style.css         # Main stylesheet (dark/light mode)
│   └── js/app.js             # Main JavaScript (OTP, theme, WS)
│
├── training/                 # ML model training
│   └── train_model.py        # Standalone training script
│
├── logs/                     # Application logs
└── uploads/                  # File uploads
```

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                        CLIENT LAYER                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │ Customer │  │  Admin   │  │ Analyst  │  │ Monitor  │   │
│  │Dashboard │  │Dashboard │  │Dashboard │  │Dashboard │   │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘   │
│       │              │              │              │         │
│  ┌────┴──────────────┴──────────────┴──────────────┴─────┐  │
│  │              Bootstrap 5 + Chart.js + Plotly           │  │
│  └───────────────────────┬───────────────────────────────┘  │
└──────────────────────────┼──────────────────────────────────┘
                           │ AJAX / WebSocket
┌──────────────────────────┼──────────────────────────────────┐
│                    API LAYER (Flask)                         │
│  ┌────────┐  ┌──────────┐  ┌─────────┐  ┌──────────────┐  │
│  │  Auth  │  │ Customer │  │  Admin  │  │   Analyst    │  │
│  │ Routes │  │  Routes  │  │ Routes  │  │   Routes     │  │
│  └───┬────┘  └────┬─────┘  └────┬────┘  └──────┬───────┘  │
└──────┼────────────┼─────────────┼───────────────┼──────────┘
       │            │             │               │
┌──────┼────────────┼─────────────┼───────────────┼──────────┐
│      │       SERVICE LAYER      │               │          │
│  ┌───┴────────────┴─────────────┴───────────────┴───────┐  │
│  │              Transaction Service                      │  │
│  │         (Orchestrates all services)                   │  │
│  └──┬────────┬────────────┬────────────┬────────────────┘  │
│     │        │            │            │                    │
│  ┌──┴──┐ ┌──┴───┐  ┌─────┴────┐ ┌─────┴─────┐            │
│  │Fraud│ │  ML  │  │Behavior │ │  Alert    │            │
│  │Engne│ │Model │  │Service  │ │ Service   │            │
│  │(10D)│ │(LSTM)│  │(Adapt)  │ │(WebSocket)│            │
│  └──┬──┘ └──┬───┘  └────┬────┘ └─────┬─────┘            │
└─────┼───────┼───────────┼─────────────┼────────────────────┘
      │       │           │             │
┌─────┼───────┼───────────┼─────────────┼────────────────────┐
│     │    DATA LAYER     │             │                     │
│  ┌──┴───────┴───────────┴─────────────┴──────────────────┐ │
│  │              SQLAlchemy ORM + SQLite                    │ │
│  │  ┌─────┐┌──────┐┌────────┐┌───┐┌──────┐┌─────┐       │ │
│  │  │Users││Txns  ││Profiles││OTP││Alerts││Cases│       │ │
│  │  └─────┘└──────┘└────────┘└───┘└──────┘└─────┘       │ │
│  └────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

---

## Pre-Transaction Fraud Prevention Workflow

```
Customer clicks PAY
        │
        ▼
┌──────────────────┐
│ Create PENDING   │  (Money NOT deducted)
│ Transaction      │
└────────┬─────────┘
         │
         ▼
┌──────────────────────────────────────────┐
│         10-DIMENSION RISK ANALYSIS       │
│                                          │
│  1. Amount Anomaly     (Z-score)         │
│  2. Location Anomaly   (Known places)    │
│  3. Device Anomaly     (Known devices)   │
│  4. Merchant Anomaly   (Known merchants) │
│  5. Velocity Anomaly   (Txns/5 min)      │
│  6. Frequency Anomaly  (Daily pattern)   │
│  7. Time Anomaly       (Unusual hours)   │
│  8. Country Anomaly    (High-risk)       │
│  9. IP Anomaly         (Known IPs)       │
│  10. Behavior Anomaly  (Overall pattern) │
│                                          │
│  + LSTM ML Prediction (0-1)              │
│  = Blended Risk Score (0-100)            │
└────────────────┬─────────────────────────┘
                 │
    ┌────────────┼────────────┬──────────────┐
    │            │            │              │
    ▼            ▼            ▼              ▼
┌───────┐  ┌─────────┐  ┌────────┐    ┌─────────┐
│0 - 30 │  │31 - 60  │  │61 - 80 │    │81 - 100 │
│ LOW   │  │ MEDIUM  │  │ HIGH   │    │CRITICAL │
│       │  │         │  │        │    │         │
│APPROVE│  │  OTP    │  │ HOLD   │    │ BLOCK   │
│(Green)│  │(Orange) │  │Security│    │ Notify  │
│       │  │         │  │Questions│   │ Freeze  │
│Deduct │  │Verify   │  │Device  │    │ Alert   │
│Money  │  │Then     │  │Verify  │    │ Admin   │
│       │  │Deduct   │  │        │    │         │
└───────┘  └─────────┘  └────────┘    └─────────┘
```

---

## ER Diagram

```
┌──────────────┐     ┌──────────────────┐     ┌──────────────┐
│    Users     │     │  Transactions    │     │   Devices    │
├──────────────┤     ├──────────────────┤     ├──────────────┤
│ id (PK)      │──┐  │ id (PK)          │  ┌──│ id (PK)      │
│ username     │  │  │ user_id (FK)     │──┘  │ user_id (FK) │
│ email        │  │  │ transaction_id   │     │ device_type  │
│ password_hash│  │  │ amount           │     │ browser      │
│ role         │  │  │ merchant         │     │ is_trusted   │
│ balance      │  │  │ risk_score       │     └──────────────┘
│ risk_level   │  │  │ status           │
│ is_frozen    │  │  │ fraud_probability│     ┌──────────────┐
└──────────────┘  │  └──────────────────┘     │  Locations   │
                  │                            ├──────────────┤
┌──────────────┐  │  ┌──────────────────┐  ┌──│ id (PK)      │
│BehaviorProf. │  │  │   Risk Scores    │  │  │ user_id (FK) │
├──────────────┤  │  ├──────────────────┤  │  │ country      │
│ id (PK)      │  │  │ id (PK)          │  │  │ city         │
│ user_id (FK) │──┘  │ transaction_id   │  │  │ ip_address   │
│ avg_amount   │     │ overall_score    │  │  └──────────────┘
│ fav_merchants│     │ amount_score     │  │
│ common_hours │     │ location_score   │  │  ┌──────────────┐
│ known_devices│     │ device_score     │  │  │    OTPs      │
└──────────────┘     │ ...10 dimensions │  │  ├──────────────┤
                     └──────────────────┘  │  │ id (PK)      │
┌──────────────┐                           │  │ user_id (FK) │
│   Alerts     │     ┌──────────────────┐  │  │ otp_code     │
├──────────────┤     │   Audit Logs     │  │  │ is_valid     │
│ id (PK)      │     ├──────────────────┤  │  └──────────────┘
│ user_id (FK) │     │ id (PK)          │  │
│ alert_type   │     │ user_id (FK)     │──┘  ┌──────────────┐
│ severity     │     │ action           │     │    Cases     │
│ title        │     │ decision         │     ├──────────────┤
│ message      │     │ reason           │     │ id (PK)      │
│ risk_score   │     │ ip_address       │     │ user_id (FK) │
└──────────────┘     └──────────────────┘     │ status       │
                                              │ priority     │
                                              └──────────────┘
```

---

## API Documentation

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET/POST | `/login` | User login |
| GET/POST | `/register` | User registration |
| GET/POST | `/forgot-password` | Password reset |
| GET | `/logout` | User logout |

### Customer Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/customer/dashboard` | Customer dashboard |
| POST | `/customer/pay` | Initiate payment (AJAX) |
| POST | `/customer/verify-otp` | Verify OTP (AJAX) |
| POST | `/customer/resend-otp` | Resend OTP (AJAX) |
| POST | `/customer/cancel-transaction` | Cancel transaction |
| GET | `/customer/transactions` | Transaction history |
| GET | `/customer/transaction/<id>` | Transaction detail |
| GET | `/customer/behavior-profile` | Behavior profile |
| GET | `/customer/alerts` | Fraud alerts |

### Admin Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/admin/dashboard` | Admin command center |
| GET | `/admin/users` | User management |
| GET | `/admin/transactions` | All transactions |
| GET | `/admin/audit-logs` | Audit trail |
| GET | `/admin/reports` | Reports page |
| GET | `/admin/export/<format>` | Export PDF/CSV/Excel |
| POST | `/admin/api/simulate` | Transaction simulator |
| POST | `/admin/api/train-model` | Train ML model |
| POST | `/admin/api/toggle-user/<id>` | Freeze/activate user |

### Analyst Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/analyst/dashboard` | Analyst dashboard |
| POST | `/analyst/case/create` | Open fraud case |
| GET | `/analyst/case/<id>` | Case details |
| POST | `/analyst/case/<id>/update` | Update case status |
| POST | `/analyst/approve-transaction` | Approve held transaction |
| POST | `/analyst/reject-transaction` | Reject held transaction |

### Monitoring
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/monitoring/dashboard` | Live monitoring |
| POST | `/monitoring/api/start` | Start monitoring |
| POST | `/monitoring/api/stop` | Stop monitoring |

---

## Database Tables

| Table | Records | Description |
|-------|---------|-------------|
| users | User accounts | Authentication, roles, balance |
| transactions | Payment records | Amount, merchant, risk, status |
| behavior_profiles | User patterns | Spending habits, locations, devices |
| devices | Device fingerprints | Known devices per user |
| locations | Location history | Known countries, cities, IPs |
| otps | OTP codes | Transaction verification |
| alerts | Fraud alerts | Notifications across channels |
| risk_scores | Risk analysis | 10-dimension score breakdown |
| audit_logs | System audit | Complete action trail |
| cases | Fraud cases | Analyst investigation workflow |

---

## License

This project is developed for educational purposes and engineering presentation.

---

## Author

Built with Flask, TensorFlow, and modern web technologies.
