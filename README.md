# PDF Generation Stress Tester

Automation tool for stress testing the Children's Health PDF Preview generation.

This script simulates multiple preview openings in parallel to reproduce heavy PDF generation scenarios and detect performance degradation.

---

## 🎯 Purpose

Developer testing requirement:

> Imitate several preview generating. Open the same entry in multiple tabs to simulate PDF generation each time.

The tool helps QA and developers verify:

- Preview performance under load
- PDF generation stability
- Response timing during concurrent preview requests

---

## ⚙️ What the script does

The automation:

1. Opens the same preview URL in multiple browser tabs
2. Simulates concurrent preview requests
3. Runs multiple waves of preview openings
4. Measures load time and success rate
5. Generates performance reports

---

## 📁 Project Structure

pdf-stress-tester/
│
├── stress_tester.py
├── config.yaml
├── artifacts/
└── README.md


---

## 🚀 Installation

Install Python 3.11+

Create virtual environment:

python -m venv .venv
source .venv/Scripts/activate


Install dependencies:

python -m pip install playwright pyyaml
python -m playwright install


---

## 🔐 Configuration

Edit `config.yaml`:

base_url: PREVIEW_URL
concurrency: 3
waves: 3
headless: false


Parameters:

- **base_url** – Contentful preview URL
- **concurrency** – number of parallel tabs
- **waves** – number of test iterations
- **headless** – browser visible or not

---

## ▶️ Run Stress Test

python stress_tester.py


Browser will open multiple preview tabs automatically.

---

## 📊 Output

Reports are generated in:

artifacts/


Example result:

{
"wave": 1,
"tab": 2,
"duration_ms": 18321,
"ok": true
}


---

## 🧪 Typical Use Cases

- Reproducing PDF generation delays
- Detecting preview degradation
- Testing concurrent preview requests
- Validating backend performance under load

---