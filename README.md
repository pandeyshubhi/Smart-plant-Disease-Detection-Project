# Smart Plant Disease Detection Using Deep Learning

A Flask application for tomato and potato leaf disease classification using a MobileNetV2 transfer-learning model, SQLite prediction history, and separate user/admin access.

## Requirements

- Windows 10/11, Python 3.10 or 3.11 (64-bit), and pip.
- Internet access is needed to install dependencies and download MobileNetV2 ImageNet weights the first time the model is trained.
- The project ships without a trained model or sample images. It does not make predictions until you train it with labeled images.

## Install and start

From this project folder in PowerShell or Command Prompt:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python app.py
```

Open [http://127.0.0.1:5000/](http://127.0.0.1:5000/). On Windows, `run.bat` creates the virtual environment if needed, installs dependencies, opens the site, and runs Flask.

### Login Credentials for Demonstration

**1. Administrator Portal (`/admin/login`):**
- **Username:** `admin`
- **Password:** `admin123`
- **Email:** `admin@plant.local`

**2. Farmer / Demo User (`/login`):**
- **Username:** `123456789` (or Email: `jain@gmail.com`)
- **Password:** `123456789`

The database and application tables (`users`, `predictions`, `contact_messages`) are initialized automatically at startup. You can also register new user accounts anytime through `/register`.

For stable sessions across restarts, set a persistent `PLANT_SECRET_KEY` environment variable. `COOKIE_SECURE=true` should only be used when serving the application over HTTPS.

## Universal Dataset and Training (Any Crop / Any Disease)

The system is engineered to automatically discover and train on **ANY plant or crop dataset** (Tomato, Potato, Corn, Apple, Rice, Grape, Pepper, Wheat, Cotton, etc.):

```text
dataset/
  <Plant_Name>/
    <Class_Name_1>/
    <Class_Name_2>/
    ...
```
Or direct class folders:
```text
dataset/
  Tomato_Early_Blight/
  Corn_Common_Rust/
  Apple_Black_Rot/
  Rice_Brown_Spot/
  ...
```

Add at least **2 images per class folder** (50+ recommended for high accuracy). You can optionally include `dataset/Other/Other_Plant` as a rejection class for unknown/unsupported crops.

Train or retrain with:

```powershell
python train.py
```

Optional: `python train.py --epochs 20 --batch-size 32`. The script dynamically detects all folders, computes optimal class weights, applies MobileNetV2 transfer learning, and saves the trained `.keras` model, dynamic `class_names.json`, and calibration prototypes under `model/`.

The inference engine in `predict.py` and `disease_info.py` automatically adapts to whatever crops and classes you train on, providing tailored disease symptoms, causes, treatments, and prevention!

The bundled sample set uses the CC0 `DScomp380/plant_village` dataset on Hugging Face, based on PlantVillage; the supported classes are sampled from its labeled Potato/Tomato folders and the rejection class uses other crop labels. The included split reached 90.35% overall validation accuracy (per-class recall varies); this is an academic demo metric, not a guarantee on phone photos. The runtime also rejects low-confidence/out-of-distribution images rather than presenting a forced disease label.

Image preprocessing is shared in `predict.py`: Pillow converts to RGB, resizes to 224×224, and MobileNetV2 `preprocess_input` scales values for inference. The classifier checks both its explicit unsupported class and similarity to supported-class features; low-confidence or out-of-scope images are returned as unsupported/uncertain instead of a forced disease label.

## Demonstration

1. Start the server and save the generated admin password from its console.
2. Register a user, then sign in and open **Upload**. Before training, verify that the application clearly explains how to add data and train.
3. Add the labeled dataset and run `python train.py`; restart Flask if it had already loaded a model.
4. Upload a JPG/PNG leaf image. Review its result, disease guidance, and the user’s history. History is private to that account; records can be deleted.
5. Visit `/admin/login` and sign in as `admin`. The dashboard includes user/prediction totals, disease charts, recent activity, users, and contact submissions.

## Security and notes

- Passwords are stored as Werkzeug password hashes; sessions use HTTP-only, SameSite cookies and POST forms have CSRF checks.
- Uploads are restricted to JPG/JPEG/PNG, decoded as images, given random stored filenames, and limited to 5 MB.
- The model is a research/demo classifier, not a substitute for expert diagnosis or locally approved agricultural advice. Confidence is the model's softmax score, not a calibrated probability.
- For a public deployment, configure HTTPS, a persistent secret key, secure cookie settings, database backups, and a production WSGI server.
