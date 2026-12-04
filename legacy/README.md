# MineGuard — AI-Based Environmental Compliance Risk System

Thesis-aligned **decision-support** platform for environmental compliance risk in mining (RF, DT, LR + LSTM concept).

**Not a legal finding.**

## Stack

| Layer | Tech |
|-------|------|
| UI | PHP 8, Bootstrap 5, Chart.js, Leaflet |
| Data | MySQL (`database/schema.sql`) |
| ML | Python Flask (`ml-service/`) |

## First-time setup (XAMPP)

1. Start **Apache** and **MySQL**.
2. Visit [http://localhost/mineguard/install.php](http://localhost/mineguard/install.php) and click **Run install**.
3. Sign in at [login.php](http://localhost/mineguard/login.php):
   - **Officer:** `officer@mineguard.local` / `MineGuard123!`
   - **Admin:** `admin@mineguard.local` / `MineGuard123!`

## Machine learning (optional)

```bash
cd ml-service
pip install -r requirements.txt
python train_models.py
python app.py
```

As **Administrator**, open **Model Comparison** → **Sync metrics to DB**. Upload data on **Data Upload** to call `/predict/risk` (uses trained RF when `ml-service/models/rf.joblib` exists).

## Roadmap

See **[IMPROVEMENTS.md](./IMPROVEMENTS.md)** for P0–P3 checklist and progress.

## React prototype

Legacy mockup in `src/` (Vite). Primary app is PHP in the project root.
