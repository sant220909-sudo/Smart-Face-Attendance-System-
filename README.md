## Automated Attendance System (Offline, OpenCV + Excel)

### Features
- Face recognition (offline) using OpenCV LBPH
- Attendance saved to Excel with Roll, Name, Timestamp
- Class-wise rosters from CSV
- Manual tick/untick in the UI before saving

### Requirements
- Python 3.10+
- Windows webcam (built-in or USB)

Install dependencies:
```bash
pip install -r requirements.txt
```

### Project Structure
```
.
├─ app.py                      # Main GUI app
├─ requirements.txt
├─ README.md
├─ data/
│  ├─ rosters/                 # CSVs per class e.g. ClassA.csv
│  └─ faces/                   # Captured face images per class/roll
├─ models/                     # Trained LBPH models per class
└─ attendance/                 # Saved Excel attendance files
```

### Prepare Roster
Create a CSV at `data/rosters/ClassA.csv` with headers:
```
Roll,Name
1,Alice
2,Bob
```

### Enroll Faces
1. Run the app: `python app.py`
2. Select class, load roster
3. Click "Enroll Faces". For each student, enter Roll, the camera opens, capture ~20 images.

### Train Model
After enrollment, click "Train" to build the LBPH model for the class.

### Take Attendance
- Click "Start Attendance" to recognize faces live
- Detected students are auto-marked with timestamp
- Manually tick/untick as needed
- Click "Save to Excel" to write `attendance/YYYY-MM-DD_ClassA.xlsx`

### Offline Notes
- Works fully offline; no internet required
- Uses Haar cascade for detection and LBPH for recognition

### Tips
- Ensure good lighting
- Capture at least 20-30 images per student
- Re-train after adding new students 