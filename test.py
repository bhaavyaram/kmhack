# test_cv.py (run this separately)
import cv2
import numpy as np
import matplotlib.pyplot as plt

def debug_extract(image_path):
    img = cv2.imread(image_path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    scale = 800.0 / max(gray.shape)
    gray = cv2.resize(gray, None, fx=scale, fy=scale)

    _, th = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY_INV)
    th = cv2.morphologyEx(th, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (3,3)), iterations=2)

    edges = cv2.Canny(th, 50, 150)
    lines = cv2.HoughLinesP(edges, 1, np.pi/180, 40, minLineLength=40, maxLineGap=10)

    line_img = cv2.cvtColor(th, cv2.COLOR_GRAY2BGR)
    if lines is not None:
        for x1,y1,x2,y2 in lines[:,0]:
            cv2.line(line_img, (x1,y1), (x2,y2), (0,255,0), 2)

    contours, _ = cv2.findContours(th, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contour_img = img.copy()
    contour_img = cv2.resize(contour_img, (line_img.shape[1], line_img.shape[0]))
    cv2.drawContours(contour_img, contours, -1, (255,0,0), 2)

    plt.figure(figsize=(15,5))
    plt.subplot(1,3,1); plt.title("Threshold"); plt.imshow(th, cmap='gray')
    plt.subplot(1,3,2); plt.title("Detected Lines"); plt.imshow(line_img)
    plt.subplot(1,3,3); plt.title("Room Contours"); plt.imshow(contour_img)
    plt.show()

# Test with your image
debug_extract("Cat25_2.jpg")  # put a test image here