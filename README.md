# Bacterial Keratitis AI Screening & Hospital Management System

> **AI-Powered Corneal Infection Detection** using Deep Learning Ensemble Models with Telegram Bot Integration and a Full Hospital Management Portal.

---

## 📋 Table of Contents

- [Overview](#overview)
- [System Architecture](#system-architecture)
- [Models Used](#models-used)
- [Training Pipeline](#training-pipeline)
- [Project Structure](#project-structure)
- [Features](#features)
- [Installation](#installation)
- [Running the Project](#running-the-project)
- [Ngrok Setup (Public Access)](#ngrok-setup-public-access)
- [Default Credentials](#default-credentials)
- [Tech Stack](#tech-stack)

---

## 🔬 Overview

Bacterial Keratitis is a serious corneal infection that can cause permanent vision loss if not detected early. This system provides:

1. **Telegram Bot (`@Eyehealthcarebot`)** — Patients upload eye images via Telegram. The AI analyzes them in real-time using an ensemble of DenseNet121 + EfficientNet-B0 and returns a risk assessment with Grad-CAM visual explanations.

2. **Hospital Management Web Portal** — Staff (doctors, nurses, admins) manage patients, view AI screening results, track analytics, and coordinate care through a role-based web dashboard.

3. **WhatsApp Integration** — Hospitals can send referral messages to patients via WhatsApp with their Health ID and bot link.

---

## 🏗️ System Architecture

```
┌────────────────────────────────────────────────────────────────┐
│                        PATIENT SIDE                            │
│                                                                │
│   📱 Telegram App ──→ @Eyehealthcarebot                       │
│       │                                                        │
│       ▼                                                        │
│   🤖 bot.py (Python Telegram Bot)                              │
│       │                                                        │
│       ├── Eye Validation (MobileNetV2)                         │
│       ├── AI Analysis (DenseNet121 + EfficientNet-B0 Ensemble) │
│       ├── Grad-CAM Heatmap Generation                          │
│       ├── Risk Assessment (High/Medium/Low)                    │
│       └── User Registration & History ──→ history.db           │
│                                                                │
├────────────────────────────────────────────────────────────────┤
│                        HOSPITAL SIDE                           │
│                                                                │
│   🌐 Flask Web App (app.py)                                    │
│       │                                                        │
│       ├── Landing Page (/home)                                 │
│       ├── Authentication (/auth/login)                         │
│       ├── Dashboard (/) ──→ Live bot stats from history.db     │
│       ├── Patient Management (/patients)                       │
│       ├── AI Screening Reports (/ml) ──→ Reads history.db     │
│       ├── Bot Users (/bot-users) ──→ Reads history.db         │
│       ├── Analytics (/analytics) ──→ ML vs Feedback charts    │
│       ├── Staff Management (/staff)                            │
│       ├── Medical Records (/medical)                           │
│       ├── Lab Results (/lab)                                   │
│       ├── Settings (/settings) ──→ Password change            │
│       └── Search API (/search) ──→ AJAX search                │
│                                                                │
│   💾 hospital.db ←──→ Patient/Staff/Audit/Lab data            │
│   💾 history.db  ←──→ Bot users/screenings/feedback           │
└────────────────────────────────────────────────────────────────┘
```

---

## 🧠 Models Used

### 1. DenseNet121 (Primary Classifier)
- **Purpose**: Classifies eye images into `keratitis`, `normal`, or `other`
- **Architecture**: 121-layer Dense Convolutional Network with dense connections between layers
- **Checkpoint**: `keratitis_bot/densenet121_model_best.pth.tar`
- **Why DenseNet**: Excellent feature reuse, parameter efficient, strong performance on medical images
- **Classes**: 3 (keratitis, normal, other)

### 2. EfficientNet-B0 (Ensemble Partner)
- **Purpose**: Secondary classifier to improve prediction confidence via ensemble averaging
- **Architecture**: Compound-scaled CNN that balances depth, width, and resolution
- **Library**: `timm` (PyTorch Image Models)
- **Checkpoint**: `keratitis_bot/efficientnet_b0_model_best.pth.tar`
- **Why EfficientNet**: State-of-the-art accuracy with fewer parameters

### 3. MobileNetV2 (Eye Validator)
- **Purpose**: Pre-screening — validates that uploaded images actually contain a human eye before AI analysis
- **Architecture**: Lightweight inverted residual blocks optimized for mobile
- **Checkpoint**: `keratitis_bot/eye_validator_model.pth`
- **Classes**: 2 (eye / not_eye)
- **Why MobileNetV2**: Fast inference, small model size, suitable for real-time validation

### 4. Ensemble Strategy
```
Final Prediction = Average(DenseNet121_softmax, EfficientNet-B0_softmax)
```
- Both models produce softmax probability distributions
- Probabilities are averaged element-wise
- The class with the highest averaged probability is selected
- Confidence = maximum averaged probability

### 5. Grad-CAM (Visual Explanation)
- **Method**: Gradient-weighted Class Activation Mapping
- **Applied to**: DenseNet121's final convolutional layer (`features.denseblock4.denselayer16.conv2`)
- **Purpose**: Generates a heatmap highlighting which regions of the eye image the model focused on
- **Condition**: Only generated when the prediction is NOT "normal" with ≥85% confidence

---

## 🏋️ Training Pipeline

### Training Script
```
keratitis_training_v1.py
```

### Supported Architectures
| Architecture | Flag | Image Size |
|---|---|---|
| DenseNet121 | `--arch densenet121` | 224×224 |
| EfficientNet-B0 | `--arch efficientnet_b0` | 224×224 |
| EfficientNet-B3 | `--arch efficientnet_b3` | 300×300 |
| ResNet50 | `--arch resnet50` | 224×224 |
| InceptionV3 | `--arch inception_v3` | 299×299 |
| AlexNet | `--arch alexnet` | 224×224 |

### Training Command
```bash
python keratitis_training_v1.py --data ./data --arch densenet121 --epochs 80 --batch-size 64 --lr 0.001
```

### Dataset Structure
```
data/
├── train1/          # Training images
│   ├── keratitis/   # Bacterial keratitis images
│   ├── normal/      # Healthy eye images
│   └── other/       # Other eye conditions
└── val1/            # Validation images
    ├── keratitis/
    ├── normal/
    └── other/
```

### Eye Validator Training
```bash
python train_eye_validator.py
```
- Uses `eye_validator_dataset/` with `eye/` and `not_eye/` subfolders
- Binary classification with MobileNetV2

### Data Augmentation
- Random Horizontal Flip
- Random Rotation (±15°)
- Color Jitter (brightness, contrast, saturation, hue)
- Random Resized Crop
- Normalization: ImageNet mean/std `[0.485, 0.456, 0.406]` / `[0.229, 0.224, 0.225]`

### Hyperparameters
- **Optimizer**: SGD with momentum (0.9)
- **Weight Decay**: 5e-5
- **Learning Rate**: 0.001 (with StepLR decay every 30 epochs)
- **Epochs**: 80
- **Batch Size**: 64

---

## 📁 Project Structure

```
Keratitis-Source-master Anti/
│
├── keratitis_bot/                     # Telegram Bot Module
│   ├── bot.py                         # Main bot (1000+ lines)
│   ├── densenet121_model_best.pth.tar # DenseNet121 weights (~54MB)
│   ├── efficientnet_b0_model_best.pth.tar # EfficientNet-B0 weights (~31MB)
│   ├── eye_validator_model.pth        # MobileNetV2 eye validator (~9MB)
│   ├── history.db                     # Bot SQLite DB (users, history, feedback)
│   ├── images/                        # Uploaded patient images
│   └── feedback_dataset/              # User feedback collection
│
├── hospital_system/                   # Flask Web Application
│   ├── app.py                         # Main Flask app + blueprint registration
│   ├── config.py                      # Flask configuration
│   │
│   ├── auth/                          # Authentication & RBAC
│   │   └── rbac.py                    # Role-based access control (7 levels)
│   │
│   ├── db/                            # Database layer
│   │   ├── database.py                # SQLite connection helpers
│   │   └── hospital.db                # Main hospital database
│   │
│   ├── routes/                        # All Flask route blueprints
│   │   ├── auth_routes.py             # Login / Logout
│   │   ├── dashboard_routes.py        # Dashboard with live bot stats
│   │   ├── patient_routes.py          # CRUD + Health ID generation
│   │   ├── staff_routes.py            # Staff CRUD + toggle active
│   │   ├── medical_routes.py          # Clinical notes
│   │   ├── lab_routes.py              # Lab results
│   │   ├── ml_routes.py               # AI Screening (reads bot data)
│   │   ├── analytics_routes.py        # ML vs Feedback analytics
│   │   ├── bot_users_routes.py        # Bot user directory
│   │   ├── settings_routes.py         # Password change
│   │   ├── search_routes.py           # Global AJAX search API
│   │   └── whatsapp_routes.py         # WhatsApp referral
│   │
│   ├── templates/                     # Jinja2 HTML templates
│   │   ├── landing.html               # Public landing page
│   │   ├── login.html                 # Redesigned login page
│   │   ├── base.html                  # Main layout (sidebar + nav)
│   │   ├── dashboard/admin.html       # Dashboard
│   │   ├── patients/                  # list, detail, add, edit
│   │   ├── staff/list.html            # Staff management
│   │   ├── ml_reports/list.html       # AI Screening results
│   │   ├── analytics/dashboard.html   # ML vs Feedback charts
│   │   ├── bot_users/list.html        # Bot user directory
│   │   ├── settings/index.html        # Account settings
│   │   ├── medical/                   # Medical records
│   │   ├── lab/                       # Lab results
│   │   └── errors/                    # 403, 404 pages
│   │
│   └── static/
│       ├── css/style.css              # Main dark-theme stylesheet
│       └── img/eye_hero.png           # Landing page hero image
│
├── keratitis_training_v1.py           # Model training script
├── keratitis_testing_v1.py            # Model evaluation script
├── train_eye_validator.py             # Eye validator training
├── data/                              # Training dataset
├── requirements.txt                   # Python dependencies
├── README.md                          # This file
└── Preview.md                         # Visual preview documentation
```

---

## ✨ Features

### 🤖 Telegram Bot (`@Eyehealthcarebot`)
- User registration with name, age, blood group, medical info
- Auto Health ID generation (`HID-XXXX-XXXX`)
- Eye image validation (reject non-eye images)
- AI screening with DenseNet121 + EfficientNet-B0 ensemble
- Conditional Grad-CAM (only for non-normal or low-confidence results)
- Risk level assessment (High / Medium / Low)
- Screening history (`/history` command)
- User feedback collection (correct/incorrect)
- Hospital linking via `/link` command
- Pre-registration detection (hospital-created accounts)
- Guest mode support

### 🏥 Hospital Web Portal
- **Landing Page** — Public-facing page with features overview and bot link
- **Dashboard** — Real-time stats from both hospital DB and bot DB
- **Patient Management** — Add, edit, delete with auto Health ID and bot pre-registration
- **AI Screening Reports** — Live bot screening results (condition, confidence, risk, timestamps)
- **Bot Users** — Full directory of Telegram bot users with screening counts
- **Analytics** — ML Prediction vs Feedback comparison chart, prediction distribution, risk distribution, insights
- **Staff Management** — Create, toggle active/inactive, delete (RBAC-controlled)
- **Medical Records** — Clinical notes attached to patients
- **Lab Results** — Lab queue and results tracking
- **Settings** — Password change with validation
- **Global Search** — AJAX-powered search across patients, staff, and bot users
- **WhatsApp Referral** — Send bot link with Health ID via WhatsApp

### 🔒 Security
- **7-Level RBAC**: General Employee → Receptionist → Lab Assistant → Nurse → Doctor → Management → Admin
- Password hashing with Werkzeug
- Session-based authentication
- Audit logging for all sensitive actions
- Self-deletion protection for staff

---

## 🚀 Installation

### Prerequisites
- Python 3.9 or higher
- pip (Python package manager)
- A Telegram Bot Token (from [@BotFather](https://t.me/BotFather))

### Step 1: Clone the Repository
```bash
git clone <repository-url>
cd "Keratitis-Source-master Anti"
```

### Step 2: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Verify Model Files
Ensure these files exist in `keratitis_bot/`:
- `densenet121_model_best.pth.tar` (~54 MB)
- `efficientnet_b0_model_best.pth.tar` (~31 MB)
- `eye_validator_model.pth` (~9 MB)

### Step 4: Configure Bot Token
Edit `keratitis_bot/bot.py` and set your Telegram bot token:
```python
TOKEN = "YOUR_TELEGRAM_BOT_TOKEN_HERE"
```

---

## ▶️ Running the Project

### Option 1: Local Development

#### Terminal 1 — Start the Telegram Bot
```bash
cd keratitis_bot
python bot.py
```
Expected output:
```
✅ DenseNet121 loaded
✅ EfficientNet-B0 loaded
✅ Eye validator loaded
Bot is running...
```

#### Terminal 2 — Start the Hospital Web Portal
```bash
cd hospital_system
python app.py
```
Expected output:
```
* Running on http://127.0.0.1:5000
* Debug mode: on
```

#### Access Points
| Service | URL |
|---|---|
| Landing Page | http://127.0.0.1:5000/home |
| Login Page | http://127.0.0.1:5000/auth/login |
| Dashboard | http://127.0.0.1:5000/ |
| Telegram Bot | https://t.me/Eyehealthcarebot |

---

### Option 2: Ngrok (Public Access)

Ngrok creates a public URL that tunnels to your local Flask server. This is useful for:
- Sharing the hospital portal with remote team members
- Testing from other devices
- Demo/presentation purposes

#### Step 1: Install Ngrok
Download from [https://ngrok.com/download](https://ngrok.com/download) and add to PATH.

#### Step 2: Sign Up & Authenticate
```bash
ngrok config add-authtoken YOUR_AUTH_TOKEN
```

#### Step 3: Start Ngrok Tunnel
```bash
ngrok http 5000
```

#### Step 4: Access the Public URL
Ngrok will output something like:
```
Forwarding  https://abc123.ngrok-free.app -> http://localhost:5000
```

Use `https://abc123.ngrok-free.app` to access the portal from anywhere.

> **Note**: The Telegram bot runs independently and does not need ngrok — it connects to Telegram's API directly. Ngrok is only needed to expose the hospital web portal publicly.

---

## 🔐 Default Credentials

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `150105` |
| Management | `Management` | *(set during creation)* |
| Doctor | `Doctor1` | *(set during creation)* |

### RBAC Levels
| Level | Role | Permissions |
|---|---|---|
| 1 | General Employee | Dashboard only |
| 2 | Receptionist | + Patient management |
| 3 | Lab Assistant | + Lab results |
| 4 | Nurse | + Medical records |
| 5 | Doctor | + AI screening, Bot users |
| 6 | Management | + Staff management, Analytics |
| 7 | Admin | Full access, create any staff |

---

## 🛠️ Tech Stack

| Component | Technology |
|---|---|
| **AI/ML** | PyTorch, timm, torchvision |
| **Deep Learning Models** | DenseNet121, EfficientNet-B0, MobileNetV2 |
| **Explainability** | Grad-CAM (Gradient-weighted Class Activation Mapping) |
| **Bot Framework** | python-telegram-bot v20+ |
| **Web Framework** | Flask 3.0 |
| **Database** | SQLite3 (hospital.db + history.db) |
| **Frontend** | HTML5, Vanilla CSS, Chart.js, Font Awesome |
| **Image Processing** | OpenCV, Pillow |
| **Authentication** | Flask Sessions + Werkzeug password hashing |
| **External APIs** | Telegram Bot API, WhatsApp (wa.me links) |

---

## 📊 Workflow

```
Patient Journey:
1. Patient receives WhatsApp referral from hospital → contains Health ID + bot link
2. Patient opens @Eyehealthcarebot on Telegram
3. Patient uses /link command to link their Health ID (or registers as new user)
4. Patient uploads eye image
5. Bot validates image is a real eye (MobileNetV2)
6. Bot runs DenseNet121 + EfficientNet ensemble analysis
7. Bot returns: condition, confidence, risk level, Grad-CAM heatmap
8. Bot saves result to history.db
9. Hospital portal reflects results in real-time (Dashboard, AI Screening, Analytics)
10. Doctor reviews results and provides clinical follow-up

Hospital Staff Journey:
1. Staff logs in via /auth/login
2. Dashboard shows live stats from both databases
3. Staff registers patients → auto Health ID → bot pre-registration
4. Staff sends WhatsApp referral with Health ID
5. Staff monitors AI Screening page for bot results
6. Staff reviews analytics (ML vs Feedback) for model performance
7. Admin manages staff roles and permissions
```

---

## 📄 License

This project is developed for research and educational purposes in the field of biomedical engineering and AI-assisted ophthalmology.

---

*Built with ❤️ for early detection of Bacterial Keratitis*
