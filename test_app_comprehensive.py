import io
import os
import sqlite3
from pathlib import Path
from PIL import Image

from app import app, get_db

def test_full_system():
    app.config["TESTING"] = True
    app.config["WTF_CSRF_ENABLED"] = False
    client = app.test_client()

    print("[1/8] Testing Public Routes...")
    public_routes = ["/", "/about", "/disease-info", "/disease-info/Tomato_Early_Blight", "/contact", "/login", "/admin/login", "/register"]
    for route in public_routes:
        res = client.get(route)
        assert res.status_code == 200, f"Route {route} failed with {res.status_code}"
    print(" -> All public routes returned HTTP 200.")

    print("[2/8] Testing Admin Login...")
    admin_login_res = client.post("/admin/login", data={"username": "admin", "password": "admin123"}, follow_redirects=True)
    assert admin_login_res.status_code == 200
    assert b"Control Center" in admin_login_res.data or b"Analytics" in admin_login_res.data
    
    # Test Admin Subpages
    for admin_route in ["/admin", "/admin/users", "/admin/predictions"]:
        res = client.get(admin_route)
        assert res.status_code == 200, f"Admin route {admin_route} failed with {res.status_code}"
    print(" -> Admin authentication and admin routes verified.")

    # Admin Logout
    client.post("/logout", follow_redirects=True)

    print("[3/8] Testing User Registration...")
    import random
    rand_id = random.randint(1000, 9999)
    test_user = f"tester_{rand_id}"
    test_email = f"tester_{rand_id}@example.com"
    reg_res = client.post("/register", data={
        "name": f"Test User {rand_id}",
        "email": test_email,
        "username": test_user,
        "password": "Password123!"
    }, follow_redirects=True)
    assert reg_res.status_code == 200
    assert b"Registration complete" in reg_res.data
    print(" -> User registration verified.")

    print("[4/8] Testing User Login...")
    user_login_res = client.post("/login", data={"username": test_user, "password": "Password123!"}, follow_redirects=True)
    assert user_login_res.status_code == 200
    assert b"Welcome" in user_login_res.data
    print(" -> User login verified.")

    print("[5/8] Testing User Protected Routes...")
    for user_route in ["/dashboard", "/upload", "/history", "/profile"]:
        res = client.get(user_route)
        assert res.status_code == 200, f"User route {user_route} failed with {res.status_code}"
    print(" -> User protected routes verified.")

    print("[6/8] Testing Image Upload and AI Prediction...")
    # Find a sample leaf image from dataset
    sample_img_path = Path("dataset/Tomato/Tomato_Healthy/0001.jpg")
    if not sample_img_path.is_file():
        # Fallback to any jpg in dataset
        sample_img_path = next(Path("dataset").rglob("*.jpg"))

    with open(sample_img_path, "rb") as f:
        img_bytes = f.read()

    data = {
        "image": (io.BytesIO(img_bytes), "sample_leaf.jpg")
    }
    upload_res = client.post("/upload", data=data, content_type="multipart/form-data", follow_redirects=True)
    assert upload_res.status_code == 200
    assert b"Diagnosed on:" in upload_res.data or b"Diagnosis" in upload_res.data or b"Model Confidence" in upload_res.data
    print(f" -> AI inference succeeded on {sample_img_path.name}!")

    print("[7/8] Verifying Database History...")
    history_res = client.get("/history")
    assert history_res.status_code == 200
    assert b"sample_leaf" in history_res.data or b"Healthy" in history_res.data or b"Blight" in history_res.data
    print(" -> Prediction history successfully stored and rendered.")

    print("[8/8] Testing Contact Message Submission...")
    contact_res = client.post("/contact", data={
        "name": "MCA Reviewer",
        "email": "reviewer@university.edu",
        "message": "Testing the contact messaging pipeline."
    }, follow_redirects=True)
    assert contact_res.status_code == 200
    assert b"Your message has been received" in contact_res.data
    print(" -> Contact form submission verified.")

    print("\n========================================================")
    print(" ALL SYSTEM TESTS PASSED SUCCESSFULLY WITHOUT ERRORS! ")
    print("========================================================")

if __name__ == "__main__":
    test_full_system()
