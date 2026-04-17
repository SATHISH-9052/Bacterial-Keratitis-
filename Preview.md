# 🔬 Bacterial Keratitis AI System — Preview

> A comprehensive AI-powered screening and hospital management platform for detecting Bacterial Keratitis from eye images.

---

## 🏠 Landing Page

The public-facing landing page at `/home` introduces the system with:
- Hero section with AI eye screening branding
- Feature grid (Image Upload → AI Analysis → Risk Report → Hospital Integration → Analytics → Security)
- Quick access to Staff Login and Telegram Bot

**URL**: `http://127.0.0.1:5000/home`

---

## 🔐 Login Page

Split-panel design:
- **Left Panel** — System branding + eye hero illustration
- **Right Panel** — Clean login form with username/password

**URL**: `http://127.0.0.1:5000/auth/login`
**Credentials**: `admin` / `150105`

---

## 📊 Dashboard

Real-time metrics pulled from both databases:

| Metric | Source |
|---|---|
| Total Patients | hospital.db |
| Active Staff | hospital.db |
| Total Bot Users | history.db (Telegram) |
| Linked Users | history.db |
| Avg Model Accuracy | history.db + feedback |
| Risk Distribution | history.db |
| Recent Patients | hospital.db |

**URL**: `http://127.0.0.1:5000/`

---

## 👥 Patient Management

### Patient Directory (`/patients`)
- Full list with avatar, name, age, Health ID, phone
- **Working filter** — instant client-side search
- Edit / Delete buttons (RBAC-gated)
- "New Intake" button

### Patient Registration (`/patients/add`)
- Auto Health ID generation (`HID-XXXX-XXXX`)
- Pre-registers in bot's history.db for future bot linking
- Fields: Name, Age, Gender, Phone, WhatsApp, Blood Group

### Patient Detail (`/patients/<id>`)
- Patient info card + AI screening status
- Bot screening history (from history.db)
- WhatsApp referral button (sends Health ID + bot link)
- Edit / Delete / Add Clinical Note actions

---

## 🧠 AI Screening Reports

Live data from the Telegram bot's `history.db`:

| Column | Description |
|---|---|
| Patient | Name + Telegram ID |
| Health ID | Linked health ID |
| Prediction | keratitis / normal / other |
| Confidence | Visual progress bar + percentage |
| Risk | High (red) / Medium (yellow) / Low (green) badge |
| Timestamp | When the screening was done |

**URL**: `http://127.0.0.1:5000/ml/`

---

## 🤖 Bot Users

Dedicated page listing all Telegram bot registered users:

| Column | Description |
|---|---|
| User | Name + medical notes preview |
| Health ID | Linked ID (or "Pre-registered") |
| Age / Blood | Demographics |
| Telegram ID | Chat ID |
| Screenings | Count of AI screenings |
| Last Activity | Most recent screening |
| Status | Active (linked) / Pending (pre-registered) |

**URL**: `http://127.0.0.1:5000/bot-users/`

---

## 📈 Analytics

### Charts
1. **ML Prediction vs User Feedback** — Grouped bar chart comparing AI predictions against user feedback (correct/incorrect)
2. **AI Prediction Distribution** — Doughnut chart (keratitis / normal / other breakdown)
3. **Risk Level Distribution** — Horizontal bar chart (High / Medium / Low risk counts)

### Key Insights Panel
- High risk percentage
- Model accuracy based on feedback
- Feedback response rate

**URL**: `http://127.0.0.1:5000/analytics/`

---

## 👤 Staff Management

- Staff list with role badges (color-coded)
- Toggle active/inactive (Management+ only)
- Delete staff (Admin only, with self-deletion protection)
- **Dynamic profile panel** — Shows current user's role and permission levels
- Create new staff (Admin: any role / Management: up to Doctor)

**URL**: `http://127.0.0.1:5000/staff/`

---

## ⚙️ Settings

- **Account Information** — View your profile details
- **Change Password** — Validates current password before allowing change

**URL**: `http://127.0.0.1:5000/settings/`

---

## 🔍 Global Search

AJAX-powered search bar in the top navigation:
- Searches across patients (name, Health ID, phone)
- Searches staff (name, username) for Manager+
- Searches bot users (name, Health ID)
- Results show icon, name, type, and clickable link

---

## 🤖 Telegram Bot Features (`@Eyehealthcarebot`)

| Command | Function |
|---|---|
| `/start` | Begin registration |
| `/history` | View past screenings |
| `/clear_history` | Clear screening history |
| `/link <HealthID>` | Link to hospital account |
| `/help` | Show available commands |
| *Send an image* | Run AI screening |

### Bot Workflow
```
/start → Enter Name → Age → Blood Group → Medical Info → Health ID → Ready!
Upload Image → Eye Validation → AI Analysis → Results + Grad-CAM → Feedback
```

### AI Analysis Output
```
🩺 Bacterial Keratitis Analysis Result

📋 Condition: KERATITIS
📊 Confidence: 92.3%
⚠️ Risk Level: HIGH

🔍 Recommendation: Please consult an ophthalmologist immediately.

📸 Grad-CAM Attention Map: [heatmap image]
```

---

## 🔒 RBAC (Role-Based Access Control)

```
Level 7: Admin          ← Full system access
Level 6: Management     ← Staff management + Analytics
Level 5: Doctor         ← AI Screening + Bot Users
Level 4: Nurse          ← Medical records
Level 3: Lab Assistant  ← Lab results
Level 2: Receptionist   ← Patient management
Level 1: General        ← Dashboard only
```

---

## 🗄️ Database Schema

### hospital.db
- `staff` — username, password_hash, role_id, is_active
- `patients` — name, age, gender, phone, whatsapp, health_id, blood_group
- `roles` — role_name, level (1-7)
- `medical_records` — patient_id, record_type, notes, added_by
- `consultations` — patient_id, prescriptions
- `lab_results` — patient_id, test_type, result, added_by
- `ml_reports` — patient_id, prediction, confidence, source
- `audit_log` — staff_id, action, target_table, target_id, timestamp

### history.db (Bot)
- `users` — health_id, name, age, blood_group, medical_notes, telegram_id
- `history` — health_id, timestamp, condition, confidence, risk
- `feedback` — health_id, user_feedback, timestamp

---

*Last updated: March 2026*
