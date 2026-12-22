import os
import cv2 # type: ignore
import numpy as np # type: ignore

REF_DIR = "reference_images"

def check_image_quality(img):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blur_score = cv2.Laplacian(gray, cv2.CV_64F).var()
    brightness = np.mean(gray)
    return float(blur_score), float(brightness)

def compute_histogram(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    hist = cv2.calcHist([hsv], [0, 1], None, [50, 60], [0, 180, 0, 256])
    cv2.normalize(hist, hist)
    return hist

def compare_with_reference(image_bytes):
    nparr = np.frombuffer(image_bytes, np.uint8)
    uploaded = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if uploaded is None:
        return {"status": "retake", "reason": "Invalid image file."}

    blur_score, brightness = check_image_quality(uploaded)
    if blur_score < 40 or brightness < 45:
        return {
            "status": "retake",
            "reason": f"Image quality too low (blur: {blur_score:.1f}, brightness: {brightness:.1f}). Please retake with better lighting.",
            "blur": round(blur_score, 1),
            "brightness": round(brightness, 1),
        }

    uploaded_hist = compute_histogram(uploaded)
    best_match = {"category": "benign", "file": None, "score": -1.0}

    for category in ["benign", "opmd", "suspicious"]:
        folder = os.path.join(REF_DIR, category)
        if not os.path.exists(folder):
            continue
        for fname in os.listdir(folder):
            if not fname.lower().endswith((".jpg", ".jpeg", ".png")):
                continue
            ref_path = os.path.join(folder, fname)
            ref_img = cv2.imread(ref_path)
            if ref_img is None:
                continue
            ref_hist = compute_histogram(ref_img)
            score = float(cv2.compareHist(uploaded_hist, ref_hist, cv2.HISTCMP_CORREL))
            if score > best_match["score"]:
                best_match = {
                    "category": category,
                    "file": f"/reference/{category}/{fname}",
                    "score": round(score, 3),
                }

    triage = "refer" if best_match["category"] in ["opmd", "suspicious"] else "not_suspicious"
    return {
        "status": triage,
        "matched_category": best_match["category"],
        "matched_image_url": best_match["file"],
        "similarity_score": best_match["score"],
        "blur": round(blur_score, 1),
        "brightness": round(brightness, 1),
    }