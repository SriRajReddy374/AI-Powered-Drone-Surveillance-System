import cv2

print("Scanning camera indices 0-4...")
found = False
for i in range(5):
    cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
    if cap.isOpened():
        ret, frame = cap.read()
        status = "OK - readable" if ret else "Opened but no frame"
        print(f"  Camera {i}: {status}")
        found = True
        cap.release()
    else:
        # Try without DSHOW
        cap2 = cv2.VideoCapture(i)
        if cap2.isOpened():
            ret, frame = cap2.read()
            status = "OK (non-DSHOW)" if ret else "Opened but no frame (non-DSHOW)"
            print(f"  Camera {i}: {status}")
            found = True
            cap2.release()
        else:
            print(f"  Camera {i}: NOT FOUND")

if not found:
    print("\nNo cameras found! Check if your camera is connected and not in use by another app.")
else:
    print("\nDone.")
