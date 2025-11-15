from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
import numpy as np
import cv2
import json
import os
import traceback

app = FastAPI()

# ---------------------------------------
# Path to the REAL web/floorplan.json
# (parent directory because server.py is inside /server)
# ---------------------------------------
WEB_JSON_PATH = os.path.join(os.path.dirname(__file__), "..", "web", "floorplan.json")


# ---------------------------------------
# CV2 WALL EXTRACTOR (simple)
# ---------------------------------------
def extract_floorplan(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # Resize to standard size
    h, w = gray.shape
    scale = 800.0 / max(h, w)
    resized = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)

    # Preprocess
    blurred = cv2.GaussianBlur(resized, (5,5), 0)
    _, th = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3,3))
    th = cv2.morphologyEx(th, cv2.MORPH_CLOSE, kernel, iterations=3)

    # Walls
    edges = cv2.Canny(th, 50, 150)
    lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=50, minLineLength=30, maxLineGap=15)

    # Rooms
    contours, _ = cv2.findContours(th, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    # === AUTO-SCALE: Assume longest wall = 10 meters ===
    longest_px = 0
    if lines is not None:
        for line in lines:
            x1, y1, x2, y2 = line[0]
            length = np.hypot(x2 - x1, y2 - y1)
            longest_px = max(longest_px, length)

    # Fallback: use image width
    if longest_px < 100:
        longest_px = resized.shape[1]

    px_per_meter = longest_px / 10.0  # 10 meters = longest wall

    # === Extract in METERS ===
    walls_m = []
    if lines is not None:
        for line in lines:
            x1, y1, x2, y2 = line[0]
            walls_m.append({
                "from": [round(x1 / px_per_meter, 2), round(y1 / px_per_meter, 2)],
                "to": [round(x2 / px_per_meter, 2), round(y2 / px_per_meter, 2)]
            })

    rooms = []
    min_area = 1000
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < min_area: continue
        x, y, w, h = cv2.boundingRect(cnt)
        if w / h < 0.3 or w / h > 3.3: continue  # skip corridors

        rooms.append({
            "width": round(w / px_per_meter, 2),
            "depth": round(h / px_per_meter, 2),
            "position": [round(x / px_per_meter, 2), round(y / px_per_meter, 2)]
        })

    return {"walls": walls_m, "rooms": rooms}

# ---------------------------------------
# POST /extract → creates new floorplan.json
# ---------------------------------------
@app.post("/extract")
async def extract(file: UploadFile = File(...)):
    try:
        print("Writing to:", WEB_JSON_PATH)
        print("Exists?", os.path.exists(os.path.dirname(WEB_JSON_PATH)))
        content = await file.read()
        nparr = np.frombuffer(content, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if image is None:
            raise HTTPException(status_code=400, detail="Invalid image file")

        result = extract_floorplan(image)

        # Ensure target JSON directory exists
        json_dir = os.path.dirname(WEB_JSON_PATH)
        if not os.path.isdir(json_dir):
            os.makedirs(json_dir, exist_ok=True)

        # Save JSON to /web/floorplan.json
        with open(WEB_JSON_PATH, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)

        print("Saved:", WEB_JSON_PATH)

        return JSONResponse(result)
    except HTTPException:
        # re-raise HTTP errors so FastAPI returns proper status
        raise
    except Exception as e:
        # Log traceback for debugging and return 500 with message
        tb = traceback.format_exc()
        print("Exception in /extract:", e)
        print(tb)
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------
# Serve Static Web Folder
# ---------------------------------------
WEB_DIR = os.path.join(os.path.dirname(__file__), "..", "web")

# Ensure the `web` directory exists before mounting / writing files
WEB_DIR = os.path.abspath(WEB_DIR)
if not os.path.isdir(WEB_DIR):
    try:
        os.makedirs(WEB_DIR, exist_ok=True)
        print("Created missing web directory:", WEB_DIR)
    except Exception:
        print("Warning: could not create web directory:", WEB_DIR)

app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7000)
