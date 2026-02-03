# ReForGenAI 60% Demo (UI + ML)

This folder contains the **60% completion demo** of ReForGenAI. It focuses on the **UI + ML prediction pipeline** and removes real-time map handling so it can be run locally with dummy inputs.

## What this folder contains
- `app.py`: Flask app that **trains a lightweight demo model** from `../model/trees.csv`, loads it, and predicts tree recommendations.
- `templates/index.html`: Simple UI to enter dummy inputs and view predictions.
- `requirements.txt`: Minimal dependencies to run the demo.
- `dummy_input.json`: Example input values you can use for testing.
- `artifacts/`: Auto-generated folder that stores the demo model and scaler after the first run.

## How to run
1. From the repository root, move into this folder:
   ```bash
   cd sixty_percent_demo
   ```

2. Create a virtual environment (optional but recommended):
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

3. Install requirements:
   ```bash
   pip install -r requirements.txt
   ```

4. Run the app:
   ```bash
   python app.py
   ```

5. Open your browser at:
   ```
   http://localhost:5002
   ```

## Notes
- The demo **trains and saves a lightweight model** the first time you run it, then reuses it from `artifacts/`.
- Dummy inputs are pre-filled in the UI to make testing simple.
- This is intended as the **"60% completion" milestone**: UI + ML inference only.
