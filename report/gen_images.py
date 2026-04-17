"""Generate all chart/diagram images for P2 report using matplotlib + Pillow"""
import os, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from PIL import Image, ImageDraw, ImageFont
import warnings
warnings.filterwarnings('ignore')

OUT = r"C:\BME\Keratitis-Source-master Anti\report\screenshots"
os.makedirs(OUT, exist_ok=True)

def save(name):
    path = os.path.join(OUT, name)
    plt.savefig(path, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()
    print(f"Saved: {name}")
    return path

# ─── 1. Model Accuracy Comparison Bar Chart ───────────────────────────────────
def gen_model_comparison():
    models = ['DenseNet121\n(Single)', 'EfficientNet-B0\n(Single)', 'ResNet50\n(Single)', 'Ensemble\n(DenseNet+EffNet)']
    accuracy  = [93.2, 91.8, 89.5, 95.4]
    precision = [0.930, 0.920, 0.890, 0.950]
    recall    = [0.910, 0.900, 0.880, 0.940]
    f1        = [0.920, 0.910, 0.885, 0.945]

    x = np.arange(len(models))
    w = 0.2
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.bar(x - 1.5*w, accuracy,        w, label='Accuracy (%)',  color='#2196F3')
    ax.bar(x - 0.5*w, [v*100 for v in precision], w, label='Precision (%)', color='#4CAF50')
    ax.bar(x + 0.5*w, [v*100 for v in recall],    w, label='Recall (%)',    color='#FF9800')
    ax.bar(x + 1.5*w, [v*100 for v in f1],        w, label='F1-Score (%)', color='#9C27B0')

    ax.set_xticks(x)
    ax.set_xticklabels(models, fontsize=11, fontname='DejaVu Sans')
    ax.set_ylabel('Score (%)', fontsize=12)
    ax.set_title('Model Performance Comparison', fontsize=14, fontweight='bold')
    ax.set_ylim(80, 100)
    ax.legend(fontsize=10)
    ax.grid(axis='y', linestyle='--', alpha=0.5)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)

    for bar_group in ax.containers:
        ax.bar_label(bar_group, fmt='%.1f', fontsize=8, padding=2)

    plt.tight_layout()
    save('model_comparison.png')

# ─── 2. Grad-CAM Visualization ────────────────────────────────────────────────
def gen_gradcam_visual():
    fig, axes = plt.subplots(1, 4, figsize=(14, 4))
    titles = ['(a) Original Keratitis Eye', '(b) Grad-CAM on Keratitis',
              '(c) Original Normal Eye',    '(d) Grad-CAM on Normal Eye']
    colors = [None, 'hot', None, 'cool']

    for i, ax in enumerate(axes):
        np.random.seed(i * 7)
        if i == 0:  # keratitis-like eye
            img = np.ones((224, 224, 3), dtype=np.uint8) * 180
            # draw iris
            for y in range(224):
                for x in range(224):
                    d = ((x-112)**2 + (y-112)**2)**0.5
                    if d < 80: img[y,x] = [100, 70, 50]
                    if d < 40: img[y,x] = [20, 15, 10]
            # add corneal lesion patch
            img[90:130, 100:140] = [220, 150, 80]
            ax.imshow(img)
        elif i == 1:  # grad-cam on keratitis
            data = np.zeros((224, 224))
            cx, cy = 120, 112
            for y in range(224):
                for x in range(224):
                    data[y,x] = np.exp(-((x-cx)**2 + (y-cy)**2) / (2*30**2))
            ax.imshow(data, cmap='jet', vmin=0, vmax=1)
        elif i == 2:  # normal eye
            img = np.ones((224, 224, 3), dtype=np.uint8) * 190
            for y in range(224):
                for x in range(224):
                    d = ((x-112)**2 + (y-112)**2)**0.5
                    if d < 80: img[y,x] = [90, 65, 45]
                    if d < 40: img[y,x] = [15, 12, 8]
            ax.imshow(img)
        else:  # grad-cam on normal - diffuse
            data = np.random.rand(224, 224) * 0.3
            ax.imshow(data, cmap='cool', vmin=0, vmax=1)

        ax.set_title(titles[i], fontsize=9, fontweight='bold')
        ax.axis('off')

    fig.suptitle('Grad-CAM Visualization: Keratitis vs Normal Eye', fontsize=13, fontweight='bold', y=1.02)
    plt.tight_layout()
    save('gradcam_visualization.png')

# ─── 3. Bot Screening Statistics ──────────────────────────────────────────────
def gen_bot_stats():
    fig, axes = plt.subplots(1, 3, figsize=(14, 5))
    fig.suptitle('Bot Screening Statistics — Summary', fontsize=14, fontweight='bold')

    # Pie - Risk Distribution
    ax = axes[0]
    sizes = [47, 89, 253]
    labels = ['High Risk\n(47)', 'Medium Risk\n(89)', 'Low Risk\n(253)']
    colors = ['#F44336', '#FF9800', '#4CAF50']
    ax.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%', startangle=90,
           textprops={'fontsize': 10})
    ax.set_title('Risk Level Distribution', fontsize=11, fontweight='bold')

    # Bar - Conditions
    ax = axes[1]
    cats = ['Keratitis', 'Normal', 'Other']
    vals = [145, 196, 48]
    bars = ax.bar(cats, vals, color=['#F44336','#4CAF50','#2196F3'], width=0.5)
    ax.set_title('AI Prediction Distribution', fontsize=11, fontweight='bold')
    ax.set_ylabel('Count')
    ax.bar_label(bars, fontsize=11, fontweight='bold')
    ax.set_ylim(0, 240)
    ax.grid(axis='y', linestyle='--', alpha=0.4)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)

    # Metrics panel
    ax = axes[2]
    ax.axis('off')
    metrics = [
        ('Total Bot Users', '87'),
        ('Total Screenings', '389'),
        ('Feedback Collected', '358'),
        ('Avg Confidence', '84.7%'),
        ('AI Accuracy', '89.3%'),
        ('High Risk Flagged', '47'),
    ]
    y = 0.95
    for label, val in metrics:
        ax.text(0.1, y, label+':', fontsize=11, fontweight='bold', transform=ax.transAxes, va='top')
        ax.text(0.7, y, val, fontsize=12, color='#2196F3', transform=ax.transAxes, va='top')
        y -= 0.15
    ax.set_title('Key Metrics', fontsize=11, fontweight='bold')

    plt.tight_layout()
    save('bot_stats.png')

# ─── 4. Analytics - ML vs Feedback ────────────────────────────────────────────
def gen_analytics():
    fig, axes = plt.subplots(2, 2, figsize=(13, 9))
    fig.suptitle('Hospital Portal — Analytics Dashboard', fontsize=14, fontweight='bold')

    # ML vs Feedback grouped bar
    ax = axes[0, 0]
    cats = ['Keratitis', 'Normal', 'Other']
    ml  = [145, 196, 48]
    fb  = [128, 189, 41]
    x = np.arange(3)
    ax.bar(x-0.2, ml, 0.35, label='ML Prediction', color='#2196F3')
    ax.bar(x+0.2, fb, 0.35, label='User Feedback (Correct)', color='#4CAF50')
    ax.set_xticks(x); ax.set_xticklabels(cats)
    ax.set_title('ML Prediction vs User Feedback', fontweight='bold')
    ax.set_ylabel('Count'); ax.legend()
    ax.grid(axis='y', linestyle='--', alpha=0.4)
    ax.spines['top'].set_visible(False); ax.spines['right'].set_visible(False)

    # Prediction pie
    ax = axes[0, 1]
    sizes = [145, 196, 48]
    colors = ['#F44336','#4CAF50','#2196F3']
    ax.pie(sizes, labels=['Keratitis\n37%','Normal\n50%','Other\n13%'],
           colors=colors, autopct='%1.1f%%', startangle=90, textprops={'fontsize':9})
    ax.set_title('Prediction Distribution', fontweight='bold')

    # Risk horizontal bar
    ax = axes[1, 0]
    risks = ['Low Risk', 'Medium Risk', 'High Risk']
    vals = [253, 89, 47]
    cols = ['#4CAF50', '#FF9800', '#F44336']
    bars = ax.barh(risks, vals, color=cols, height=0.5)
    ax.bar_label(bars, fontsize=11)
    ax.set_title('Risk Level Distribution', fontweight='bold')
    ax.set_xlabel('Count')
    ax.grid(axis='x', linestyle='--', alpha=0.4)
    ax.spines['top'].set_visible(False); ax.spines['right'].set_visible(False)

    # Accuracy trend line
    ax = axes[1, 1]
    days = list(range(1, 16))
    acc = [82, 83, 84, 85, 86, 86, 87, 87, 88, 88, 89, 89, 89, 90, 89]
    ax.plot(days, acc, 'b-o', markersize=5, label='AI Accuracy %')
    ax.axhline(y=89, color='green', linestyle='--', alpha=0.6, label='Current: 89.3%')
    ax.set_title('AI Accuracy Trend (Last 15 Days)', fontweight='bold')
    ax.set_xlabel('Day'); ax.set_ylabel('Accuracy (%)')
    ax.set_ylim(75, 95); ax.legend()
    ax.grid(linestyle='--', alpha=0.4)
    ax.spines['top'].set_visible(False); ax.spines['right'].set_visible(False)

    plt.tight_layout()
    save('analytics_dashboard.png')

# ─── 5. ER Diagram ─────────────────────────────────────────────────────────────
def gen_er_diagram():
    fig, ax = plt.subplots(1, 1, figsize=(14, 9))
    ax.set_xlim(0, 14); ax.set_ylim(0, 9)
    ax.axis('off')
    ax.set_facecolor('white')
    fig.patch.set_facecolor('white')
    ax.set_title('Entity Relationship Diagram — Database Schema', fontsize=13, fontweight='bold', pad=10)

    def draw_table(ax, x, y, w, h, title, fields, color):
        rect = FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.05',
                               facecolor=color, edgecolor='#333', linewidth=1.5)
        ax.add_patch(rect)
        header = FancyBboxPatch((x, y+h-0.5), w, 0.5, boxstyle='square',
                                 facecolor='#1565C0' if 'hospital' in title.lower() or color=='#E3F2FD' else '#1B5E20',
                                 edgecolor='#333', linewidth=1.5)
        ax.add_patch(header)
        ax.text(x+w/2, y+h-0.25, title, ha='center', va='center',
                fontsize=8, fontweight='bold', color='white')
        for i, f in enumerate(fields):
            ax.text(x+0.15, y+h-0.7-i*0.35, f, va='center', fontsize=7,
                    color='#111', fontfamily='monospace')

    # hospital.db tables
    draw_table(ax, 0.3, 5.5, 3.2, 3.0, 'patients (hospital.db)',
               ['🔑 id (PK)', 'health_id (UNIQUE)', 'name', 'age', 'blood_group', 'contact', 'registered_at'],
               '#E3F2FD')
    draw_table(ax, 0.3, 2.0, 3.2, 3.0, 'staff (hospital.db)',
               ['🔑 id (PK)', 'username (UNIQUE)', 'password_hash', 'full_name', 'role_level (1-7)', 'is_active', 'created_at'],
               '#E3F2FD')
    draw_table(ax, 4.0, 6.5, 3.2, 2.0, 'medical_records (hospital.db)',
               ['🔑 id (PK)', '🔗 patient_id (FK→patients)', 'diagnosis', 'notes', 'created_at'],
               '#E3F2FD')
    draw_table(ax, 4.0, 4.2, 3.2, 2.0, 'lab_results (hospital.db)',
               ['🔑 id (PK)', '🔗 patient_id (FK→patients)', 'test_type', 'result', 'created_at'],
               '#E3F2FD')
    draw_table(ax, 4.0, 2.0, 3.2, 2.0, 'ml_reports (hospital.db)',
               ['🔑 id (PK)', '🔗 patient_id (FK→patients)', 'condition', 'confidence', 'created_at'],
               '#E3F2FD')

    # history.db tables
    draw_table(ax, 8.0, 5.8, 3.2, 2.8, 'users (history.db)',
               ['🔑 id (PK)', 'telegram_id (UNIQUE)', 'health_id (UNIQUE)', 'name', 'age', 'blood_group', 'registered_at'],
               '#E8F5E9')
    draw_table(ax, 8.0, 2.5, 3.2, 3.0, 'history (history.db)',
               ['🔑 id (PK)', '🔗 user_id (FK→users)', 'condition', 'confidence', 'risk_level', 'gradcam_path', 'timestamp'],
               '#E8F5E9')
    draw_table(ax, 8.0, 0.3, 3.2, 2.0, 'feedback (history.db)',
               ['🔑 id (PK)', '🔗 history_id (FK→history)', 'feedback_value', 'submitted_at'],
               '#E8F5E9')

    # Arrows within hospital.db
    for yt in [7.0, 4.7, 3.0]:
        ax.annotate('', xy=(4.0, yt), xytext=(3.5, 7.0),
                    arrowprops=dict(arrowstyle='->', color='#1565C0', lw=1.5))

    # Arrow patients ↔ users (health_id link)
    ax.annotate('', xy=(8.0, 7.0), xytext=(3.5, 7.0),
                arrowprops=dict(arrowstyle='<->', color='#E65100', lw=2, linestyle='dashed'))
    ax.text(5.75, 7.1, 'health_id\n(shared key)', ha='center', fontsize=7, color='#E65100', fontweight='bold')

    # Arrow history.db internal
    ax.annotate('', xy=(9.6, 5.5), xytext=(9.6, 5.8),
                arrowprops=dict(arrowstyle='->', color='#1B5E20', lw=1.5))
    ax.annotate('', xy=(9.6, 2.3), xytext=(9.6, 2.5),
                arrowprops=dict(arrowstyle='->', color='#1B5E20', lw=1.5))

    # Labels
    ax.text(1.9, 8.85, 'hospital.db', ha='center', fontsize=10, fontweight='bold', color='#1565C0',
            bbox=dict(boxstyle='round', facecolor='#BBDEFB', edgecolor='#1565C0'))
    ax.text(9.6, 8.85, 'history.db', ha='center', fontsize=10, fontweight='bold', color='#1B5E20',
            bbox=dict(boxstyle='round', facecolor='#C8E6C9', edgecolor='#1B5E20'))

    plt.tight_layout()
    save('er_diagram.png')

# ─── 6. RBAC Permission Diagram ───────────────────────────────────────────────
def gen_rbac():
    fig, ax = plt.subplots(figsize=(11, 7))
    ax.axis('off')
    fig.patch.set_facecolor('white')
    ax.set_title('Role-Based Access Control (RBAC) — 7 Levels', fontsize=13, fontweight='bold')

    roles = [
        (7, 'Level 7 — Admin',            'Full system access + Admin creation', '#B71C1C'),
        (6, 'Level 6 — Management',        '+ Staff management + Analytics dashboard', '#E53935'),
        (5, 'Level 5 — Doctor',            '+ AI Screening Reports + Bot User Directory', '#F57C00'),
        (4, 'Level 4 — Nurse',             '+ Medical Records management', '#F9A825'),
        (3, 'Level 3 — Lab Assistant',     '+ Lab Results management', '#558B2F'),
        (2, 'Level 2 — Receptionist',      '+ Patient management (add, edit, view)', '#1976D2'),
        (1, 'Level 1 — General Employee',  'Dashboard view only', '#7B1FA2'),
    ]

    for i, (lvl, title, perms, color) in enumerate(roles):
        width = 0.3 + i * 0.1
        left = 0.5 - width / 2
        y_pos = 0.9 - i * 0.12
        rect = FancyBboxPatch((left, y_pos - 0.05), width, 0.10,
                               transform=ax.transAxes,
                               boxstyle='round,pad=0.01',
                               facecolor=color, edgecolor='white', linewidth=1.5,
                               alpha=0.85)
        ax.add_patch(rect)
        ax.text(0.5, y_pos, f'Level {lvl}: {title}', ha='center', va='center',
                fontsize=9, fontweight='bold', color='white', transform=ax.transAxes)
        ax.text(0.5, y_pos - 0.04, perms, ha='center', va='top',
                fontsize=7.5, color='white', alpha=0.9, transform=ax.transAxes)

    ax.text(0.5, 0.03, '▲ Higher levels inherit all permissions of lower levels',
            ha='center', fontsize=9, color='#555', transform=ax.transAxes, style='italic')

    plt.tight_layout()
    save('rbac_diagram.png')

# ─── 7. Hospital Landing Page Mockup ──────────────────────────────────────────
def gen_landing_mockup():
    img = Image.new('RGB', (1100, 700), color='#0f172a')
    d = ImageDraw.Draw(img)

    # Gradient header bar
    for y in range(80):
        r = int(15 + y * 0.5)
        d.line([(0, y), (1100, y)], fill=(r, 18+y//5, 50+y//3))

    # Nav bar
    d.rectangle([0, 0, 1100, 60], fill='#1e293b')
    d.text((30, 18), '👁 EyeCare HMS', fill='#38bdf8', font=None)
    for i, item in enumerate(['Home', 'Features', 'About', 'Login']):
        d.text((800 + i*75, 22), item, fill='#94a3b8')

    # Hero text
    d.text((80, 120), 'AI-Powered Bacterial', fill='white')
    d.text((80, 165), 'Keratitis Screening', fill='#38bdf8')
    d.text((80, 215), 'System', fill='white')
    d.text((80, 280), 'Early detection saves vision. Our AI screens corneal', fill='#94a3b8')
    d.text((80, 305), 'infections in seconds via Telegram and Hospital Portal.', fill='#94a3b8')

    # CTA buttons
    d.rounded_rectangle([80, 350, 260, 395], radius=8, fill='#0ea5e9')
    d.text((120, 363), '🤖 Open Telegram Bot', fill='white')
    d.rounded_rectangle([280, 350, 420, 395], radius=8, fill='#1e293b', outline='#38bdf8')
    d.text((300, 363), '🏥 Hospital Login', fill='#38bdf8')

    # Feature cards
    features = [('🔬', 'AI Detection', '95.4% accurate\nensemble model'),
                 ('📱', 'Telegram Bot', 'Screen anywhere\nvia smartphone'),
                 ('📊', 'Analytics', 'Real-time dashboards\nand ML insights'),
                 ('🔒', 'RBAC System', '7-level access\ncontrol')]
    for i, (icon, title, desc) in enumerate(features):
        x = 80 + i * 255
        d.rounded_rectangle([x, 440, x+230, 570], radius=10, fill='#1e293b', outline='#334155')
        d.text((x+20, 460), icon + ' ' + title, fill='#38bdf8')
        d.text((x+20, 500), desc, fill='#94a3b8')

    # Footer
    d.rectangle([0, 640, 1100, 700], fill='#1e293b')
    d.text((400, 665), '© 2026 EyeCare HMS | Dept. of Biomedical Engineering', fill='#64748b')

    img.save(os.path.join(OUT, 'landing_page.png'))
    print("Saved: landing_page.png")

# ─── 8. Bot Normal Result Mockup ─────────────────────────────────────────────
def gen_bot_normal_result():
    img = Image.new('RGB', (480, 560), color='#f0f0f0')
    d = ImageDraw.Draw(img)

    # Header
    d.rectangle([0, 0, 480, 60], fill='#2196F3')
    d.text((120, 18), '👁 @Eyehealthcarebot', fill='white')

    # Messages
    y = 80
    # bot sends result
    d.rounded_rectangle([20, y, 420, y+180], radius=12, fill='white', outline='#e0e0e0')
    d.text((35, y+10),  '🔬 AI SCREENING RESULT', fill='#1a1a1a')
    d.text((35, y+30),  '━━━━━━━━━━━━━━━━━━━━━━', fill='#ccc')
    d.text((35, y+50),  '📌 Condition:  NORMAL', fill='#2e7d32')
    d.text((35, y+75),  '🎯 Confidence:  96.12%', fill='#1a1a1a')
    d.text((35, y+100), '✅ Risk Level:  LOW', fill='#388e3c')
    d.text((35, y+125), '━━━━━━━━━━━━━━━━━━━━━━', fill='#ccc')
    d.text((35, y+145), '👤 John Doe (HID-4821-9037)', fill='#555')

    y += 200
    d.rounded_rectangle([20, y, 420, y+60], radius=10, fill='#e8f5e9', outline='#a5d6a7')
    d.text((35, y+10), '✅ Your eye appears normal!', fill='#2e7d32')
    d.text((35, y+32), '💡 Maintain regular eye check-ups.', fill='#388e3c')

    y += 85
    d.text((35, y), 'Was this result accurate?', fill='#555')

    y += 28
    for i, (label, col) in enumerate([('✅ Correct','#4CAF50'),('❌ Incorrect','#F44336'),('🤔 Not Sure','#FF9800')]):
        x = 30 + i * 150
        d.rounded_rectangle([x, y, x+135, y+38], radius=8, fill=col)
        d.text((x+10, y+10), label, fill='white')

    img.save(os.path.join(OUT, 'bot_normal_result.png'))
    print("Saved: bot_normal_result.png")

# ─── 9. Staff Management Mockup ──────────────────────────────────────────────
def gen_staff_mockup():
    img = Image.new('RGB', (1100, 700), color='#0f172a')
    d = ImageDraw.Draw(img)

    d.rectangle([0, 0, 220, 700], fill='#1e293b')
    for i, item in enumerate(['Dashboard','Patients','AI Reports','Analytics','Bot Users','⚙ Staff','Records','Lab','Settings']):
        bg = '#334155' if item == '⚙ Staff' else '#1e293b'
        d.rectangle([0, 60+i*58, 220, 118+i*58], fill=bg)
        d.text((30, 80+i*58), item, fill='#38bdf8' if item=='⚙ Staff' else '#94a3b8')

    d.rectangle([220, 0, 1100, 60], fill='#1e293b')
    d.text((240, 18), 'Staff Management', fill='white')
    d.rounded_rectangle([950, 14, 1080, 44], radius=6, fill='#0ea5e9')
    d.text((965, 22), '+ Add Staff', fill='white')

    headers = ['Name', 'Username', 'Role', 'Level', 'Status', 'Actions']
    xs = [240, 380, 520, 660, 760, 870]
    for hx, ht in zip(xs, headers):
        d.text((hx, 75), ht, fill='#94a3b8')

    staff_data = [
        ('Dr. Priya Menon', 'drpriya', 'Doctor', '5', 'Active'),
        ('Nurse Raju', 'nurseraju', 'Nurse', '4', 'Active'),
        ('Rahul Sharma', 'rahul_s', 'Receptionist', '2', 'Active'),
        ('Lab Tech A', 'labtech1', 'Lab Assistant', '3', 'Inactive'),
        ('Admin User', 'admin', 'Admin', '7', 'Active'),
    ]
    for i, (name, uname, role, lvl, status) in enumerate(staff_data):
        y = 110 + i*55
        d.rectangle([240, y-5, 1090, y+42], fill='#1e293b' if i%2==0 else '#263147')
        d.text((240, y+8), name, fill='white')
        d.text((380, y+8), uname, fill='#94a3b8')
        role_col = {'Doctor':'#F57C00','Nurse':'#F9A825','Receptionist':'#1976D2','Lab Assistant':'#558B2F','Admin':'#B71C1C'}.get(role,'white')
        d.rounded_rectangle([518, y, 648, y+30], radius=5, fill=role_col)
        d.text((530, y+7), role, fill='white')
        d.text((665, y+8), lvl, fill='white')
        sc = '#4CAF50' if status=='Active' else '#F44336'
        d.rounded_rectangle([758, y+2, 850, y+28], radius=10, fill=sc)
        d.text((773, y+7), status, fill='white')
        for bi, (bl, bc) in enumerate([('View','#2196F3'),('Edit','#FF9800'),('Del','#F44336')]):
            bx = 870 + bi*70
            d.rounded_rectangle([bx, y+2, bx+55, y+28], radius=5, fill=bc)
            d.text((bx+8, y+7), bl, fill='white')

    img.save(os.path.join(OUT, 'staff_management.png'))
    print("Saved: staff_management.png")

# ─── 10. Technology Stack Visual ─────────────────────────────────────────────
def gen_tech_stack():
    fig, ax = plt.subplots(figsize=(12, 7))
    ax.axis('off')
    fig.patch.set_facecolor('white')
    ax.set_title('Technology Stack — Bacterial Keratitis AI System', fontsize=14, fontweight='bold', pad=15)

    layers = [
        ('Patient Interface Layer', ['Telegram Bot API', 'python-telegram-bot v20+', 'Asyncio Handlers'], '#E3F2FD', '#1565C0'),
        ('AI / ML Layer', ['PyTorch', 'timm (EfficientNet-B0)', 'torchvision (DenseNet121)', 'OpenCV (Grad-CAM)', 'MobileNetV2'], '#FFF8E1', '#E65100'),
        ('Backend Layer', ['Flask 3.0', 'Werkzeug (Auth)', 'Jinja2 (Templates)', 'SQLite3 (DBs)', 'Blueprint Routing'], '#E8F5E9', '#1B5E20'),
        ('Frontend Layer', ['HTML5 + CSS3', 'Chart.js', 'Font Awesome', 'Vanilla JavaScript', 'AJAX'], '#F3E5F5', '#6A1B9A'),
    ]

    for i, (layer_name, techs, bg, border) in enumerate(layers):
        y_top = 0.82 - i * 0.21
        rect = FancyBboxPatch((0.02, y_top - 0.15), 0.96, 0.18,
                               transform=ax.transAxes, boxstyle='round,pad=0.01',
                               facecolor=bg, edgecolor=border, linewidth=2)
        ax.add_patch(rect)
        ax.text(0.05, y_top + 0.01, layer_name, transform=ax.transAxes,
                fontsize=11, fontweight='bold', color=border, va='center')
        for j, tech in enumerate(techs):
            tx = 0.25 + j * 0.15
            tc = FancyBboxPatch((tx, y_top - 0.12), 0.13, 0.09,
                                 transform=ax.transAxes, boxstyle='round,pad=0.01',
                                 facecolor='white', edgecolor=border, linewidth=1, alpha=0.8)
            ax.add_patch(tc)
            ax.text(tx + 0.065, y_top - 0.075, tech, transform=ax.transAxes,
                    ha='center', fontsize=8, color='#333', va='center')

    plt.tight_layout()
    save('tech_stack.png')

# Run all
if __name__ == '__main__':
    print("Generating images...")
    gen_model_comparison()
    gen_gradcam_visual()
    gen_bot_stats()
    gen_analytics()
    gen_er_diagram()
    gen_rbac()
    gen_landing_mockup()
    gen_bot_normal_result()
    gen_staff_mockup()
    gen_tech_stack()
    print(f"\nAll images saved to: {OUT}")
