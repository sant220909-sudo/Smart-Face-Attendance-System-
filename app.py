n aimport os
import sys
import threading
import time
import datetime as dt
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image
from tkinter import Tk, StringVar, ttk, filedialog, messagebox
import csv
from openpyxl import Workbook

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
ROSTER_DIR = os.path.join(DATA_DIR, 'rosters')
FACES_DIR = os.path.join(DATA_DIR, 'faces')
MODELS_DIR = os.path.join(BASE_DIR, 'models')
ATTENDANCE_DIR = os.path.join(BASE_DIR, 'attendance')

for d in [DATA_DIR, ROSTER_DIR, FACES_DIR, MODELS_DIR, ATTENDANCE_DIR]:
	os.makedirs(d, exist_ok=True)

# Haar cascade (from cv2 package data)
CASCADE_PATH = os.path.join(cv2.data.haarcascades, 'haarcascade_frontalface_default.xml')
FACE_CASCADE = cv2.CascadeClassifier(CASCADE_PATH)

# LBPH face recognizer
try:
	recognizer = cv2.face.LBPHFaceRecognizer_create()
except Exception:
	messagebox.showerror('Error', 'OpenCV-contrib is required. Please install opencv-contrib-python instead of opencv-python')
	sys.exit(1)


@dataclass
class Student:
	roll: int
	name: str
	present: bool = False
	timestamp: Optional[str] = None


class AttendanceApp:
	def __init__(self, root: Tk) -> None:
		self.root = root
		self.root.title('Automated Attendance (Offline)')
		self.root.geometry('1000x640')

		self.class_name_var = StringVar()
		self.status_var = StringVar(value='Ready')

		self.students: Dict[int, Student] = {}
		self.video_capture: Optional[cv2.VideoCapture] = None
		self.running = False
		self.camera_thread: Optional[threading.Thread] = None
		self.model_loaded_for: Optional[str] = None

		self._build_ui()

	def _build_ui(self) -> None:
		# Top controls
		top = ttk.Frame(self.root)
		top.pack(fill='x', padx=8, pady=8)

		ttk.Label(top, text='Class:').pack(side='left')
		self.class_entry = ttk.Combobox(top, textvariable=self.class_name_var)
		self._refresh_class_list()
		self.class_entry.pack(side='left', padx=6)

		ttk.Button(top, text='Load Roster', command=self.load_roster).pack(side='left', padx=4)
		ttk.Button(top, text='Import Roster CSV', command=self.import_roster_csv).pack(side='left', padx=4)
		ttk.Button(top, text='Enroll Faces', command=self.enroll_faces).pack(side='left', padx=4)
		ttk.Button(top, text='Train', command=self.train_model).pack(side='left', padx=4)
		ttk.Button(top, text='Start Attendance', command=self.start_attendance).pack(side='left', padx=4)
		ttk.Button(top, text='Stop', command=self.stop_attendance).pack(side='left', padx=4)
		ttk.Button(top, text='Save to Excel', command=self.save_to_excel).pack(side='left', padx=4)

		# Students table
		self.tree = ttk.Treeview(self.root, columns=('Roll', 'Name', 'Present', 'Time'), show='headings', height=18)
		self.tree.heading('Roll', text='Roll')
		self.tree.heading('Name', text='Name')
		self.tree.heading('Present', text='Present')
		self.tree.heading('Time', text='Time')
		self.tree.column('Roll', width=80, anchor='center')
		self.tree.column('Name', width=320)
		self.tree.column('Present', width=100, anchor='center')
		self.tree.column('Time', width=180, anchor='center')
		self.tree.pack(fill='both', expand=True, padx=8, pady=8)
		self.tree.bind('<Double-1>', self._toggle_present_on_row)

		# Status bar
		status = ttk.Frame(self.root)
		status.pack(fill='x', padx=8, pady=4)
		ttk.Label(status, textvariable=self.status_var).pack(side='left')

	def _refresh_class_list(self) -> None:
		csvs = [f[:-4] for f in os.listdir(ROSTER_DIR) if f.lower().endswith('.csv')]
		self.class_entry['values'] = sorted(csvs)

	def import_roster_csv(self) -> None:
		path = filedialog.askopenfilename(title='Select roster CSV', filetypes=[('CSV', '*.csv')])
		if not path:
			return
		base = os.path.basename(path)
		dst = os.path.join(ROSTER_DIR, base)
		try:
			with open(path, 'r', newline='', encoding='utf-8') as src, open(dst, 'w', newline='', encoding='utf-8') as dstf:
				dstf.write(src.read())
			self._refresh_class_list()
			self.status_var.set(f'Imported roster {base}')
		except Exception as e:
			messagebox.showerror('Error', f'Failed to import CSV: {e}')

	def load_roster(self) -> None:
		class_name = self.class_name_var.get().strip()
		if not class_name:
			messagebox.showwarning('Select Class', 'Please select or type a class name, then click Load Roster.')
			return
		path = os.path.join(ROSTER_DIR, f'{class_name}.csv')
		if not os.path.exists(path):
			messagebox.showwarning('Missing Roster', f'Roster not found at {path}. Import or create it first.')
			return
		self.students.clear()
		with open(path, 'r', newline='', encoding='utf-8') as f:
			reader = csv.DictReader(f)
			for row in reader:
				if 'Roll' not in row or 'Name' not in row:
					continue
				try:
					roll = int(row['Roll'])
				except Exception:
					continue
				name = str(row['Name'])
				self.students[roll] = Student(roll=roll, name=name)
		self._reload_tree()
		self.status_var.set(f'Loaded roster for {class_name} ({len(self.students)} students)')

	def _reload_tree(self) -> None:
		for i in self.tree.get_children():
			self.tree.delete(i)
		for roll in sorted(self.students.keys()):
			st = self.students[roll]
			self.tree.insert('', 'end', iid=str(roll), values=(st.roll, st.name, 'Yes' if st.present else 'No', st.timestamp or ''))

	def _toggle_present_on_row(self, event=None) -> None:
		item = self.tree.identify_row(event.y) if event else None
		if not item:
			return
		roll = int(item)
		st = self.students.get(roll)
		if not st:
			return
		st.present = not st.present
		if st.present and not st.timestamp:
			st.timestamp = dt.datetime.now().strftime('%H:%M:%S')
		elif not st.present:
			st.timestamp = None
		self._reload_tree()

	def enroll_faces(self) -> None:
		class_name = self.class_name_var.get().strip()
		if not class_name:
			messagebox.showwarning('Select Class', 'Please select or type a class name first.')
			return
		if not self.students:
			messagebox.showwarning('Load Roster', 'Load the roster before enrolling.')
			return
		roll_input = self._ask_simple('Enter Roll Number to enroll:')
		if roll_input is None:
			return
		try:
			roll = int(roll_input)
		except ValueError:
			messagebox.showerror('Invalid', 'Roll must be a number.')
			return
		student = self.students.get(roll)
		if not student:
			messagebox.showerror('Not Found', f'Roll {roll} not in roster.')
			return

		capture_dir = os.path.join(FACES_DIR, class_name, str(roll))
		os.makedirs(capture_dir, exist_ok=True)
		self._capture_images(capture_dir, student)

	def _capture_images(self, save_dir: str, student: Student, num_images: int = 25) -> None:
		cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
		if not cap.isOpened():
			messagebox.showerror('Camera Error', 'Cannot access camera.')
			return
		count = 0
		self.status_var.set(f'Capturing {student.name} (Roll {student.roll}) - look at the camera')
		while count < num_images:
			ret, frame = cap.read()
			if not ret:
				continue
			gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
			faces = FACE_CASCADE.detectMultiScale(gray, scaleFactor=1.2, minNeighbors=5, minSize=(80, 80))
			for (x, y, w, h) in faces:
				face_img = gray[y:y+h, x:x+w]
				face_img = cv2.resize(face_img, (200, 200))
				file_path = os.path.join(save_dir, f'{int(time.time()*1000)}.png')
				cv2.imwrite(file_path, face_img)
				count += 1
				cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
				break
			cv2.putText(frame, f'Captured: {count}/{num_images}', (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 200, 0), 2)
			cv2.imshow('Enrollment - Press Q to cancel', frame)
			if cv2.waitKey(1) & 0xFF == ord('q'):
				break
		cap.release()
		cv2.destroyAllWindows()
		self.status_var.set(f'Captured {count} images for {student.name}')

	def train_model(self) -> None:
		class_name = self.class_name_var.get().strip()
		if not class_name:
			messagebox.showwarning('Select Class', 'Please select or type a class name first.')
			return
		faces_base = os.path.join(FACES_DIR, class_name)
		if not os.path.exists(faces_base):
			messagebox.showwarning('No Faces', 'No enrolled faces found for this class.')
			return
		images: List[np.ndarray] = []
		labels: List[int] = []
		for roll_dir in os.listdir(faces_base):
			roll_path = os.path.join(faces_base, roll_dir)
			if not os.path.isdir(roll_path):
				continue
			try:
				label = int(roll_dir)
			except ValueError:
				continue
			for fname in os.listdir(roll_path):
				if not fname.lower().endswith(('.png', '.jpg', '.jpeg')):
					continue
				img_path = os.path.join(roll_path, fname)
				img = Image.open(img_path).convert('L')
				img_np = np.array(img, dtype='uint8')
				images.append(img_np)
				labels.append(label)
		if not images:
			messagebox.showwarning('No Data', 'No images found to train.')
			return
		recognizer.train(images, np.array(labels))
		model_path = os.path.join(MODELS_DIR, f'{class_name}_lbph.yml')
		recognizer.save(model_path)
		self.model_loaded_for = class_name
		self.status_var.set(f'Trained model saved: {model_path}')

	def _ensure_model_loaded(self, class_name: str) -> bool:
		model_path = os.path.join(MODELS_DIR, f'{class_name}_lbph.yml')
		if not os.path.exists(model_path):
			messagebox.showwarning('Train First', 'Please train the model for this class.')
			return False
		if self.model_loaded_for != class_name:
			recognizer.read(model_path)
			self.model_loaded_for = class_name
		return True

	def start_attendance(self) -> None:
		class_name = self.class_name_var.get().strip()
		if not class_name:
			messagebox.showwarning('Select Class', 'Please select or type a class name first.')
			return
		if not self.students:
			messagebox.showwarning('Load Roster', 'Load the roster before starting attendance.')
			return
		if not self._ensure_model_loaded(class_name):
			return
		if self.running:
			return
		self.running = True
		self.video_capture = cv2.VideoCapture(0, cv2.CAP_DSHOW)
		if not self.video_capture.isOpened():
			self.running = False
			messagebox.showerror('Camera Error', 'Cannot access camera.')
			return
		self.camera_thread = threading.Thread(target=self._camera_loop, daemon=True)
		self.camera_thread.start()
		self.status_var.set('Attendance started - press Stop to end')

	def stop_attendance(self) -> None:
		self.running = False
		if self.video_capture is not None:
			self.video_capture.release()
			self.video_capture = None
		cv2.destroyAllWindows()
		self.status_var.set('Stopped')

	def _camera_loop(self) -> None:
		while self.running and self.video_capture:
			ret, frame = self.video_capture.read()
			if not ret:
				continue
			gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
			faces = FACE_CASCADE.detectMultiScale(gray, scaleFactor=1.2, minNeighbors=5, minSize=(100, 100))
			for (x, y, w, h) in faces:
				face_img = gray[y:y+h, x:x+w]
				face_img = cv2.resize(face_img, (200, 200))
				label, confidence = recognizer.predict(face_img)
				text = 'Unknown'
				color = (0, 0, 255)
				if label in self.students and confidence < 80:
					st = self.students[label]
					text = f'{st.name} ({label})'
					color = (0, 255, 0)
					if not st.present:
						st.present = True
						st.timestamp = dt.datetime.now().strftime('%H:%M:%S')
						self.root.after(0, self._reload_tree)
				cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
				cv2.putText(frame, f'{text}', (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
				cv2.putText(frame, f'Conf:{confidence:.1f}', (x, y+h+20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
			cv2.imshow('Attendance - Press Q to stop', frame)
			if cv2.waitKey(1) & 0xFF == ord('q'):
				self.root.after(0, self.stop_attendance)
				break
		cv2.destroyAllWindows()

	def save_to_excel(self) -> None:
		class_name = self.class_name_var.get().strip()
		if not class_name:
			messagebox.showwarning('Select Class', 'Please select or type a class name first.')
			return
		if not self.students:
			messagebox.showwarning('Load Roster', 'Load the roster before saving.')
			return
		date_str = dt.date.today().isoformat()
		out_path = os.path.join(ATTENDANCE_DIR, f'{date_str}_{class_name}.xlsx')
		wb = Workbook()
		ws = wb.active
		ws.title = 'Attendance'
		ws.append(['Roll', 'Name', 'Present', 'Time'])
		for roll in sorted(self.students.keys()):
			st = self.students[roll]
			ws.append([st.roll, st.name, 'Yes' if st.present else 'No', st.timestamp or ''])
		wb.save(out_path)
		self.status_var.set(f'Attendance saved: {out_path}')
		messagebox.showinfo('Saved', f'Saved to {out_path}')

	def _ask_simple(self, prompt: str) -> Optional[str]:
		from tkinter.simpledialog import askstring
		return askstring('Input', prompt)


def main() -> None:
	root = Tk()
	style = ttk.Style(root)
	try:
		style.theme_use('clam')
	except Exception:
		pass
	app = AttendanceApp(root)
	root.mainloop()


if __name__ == '__main__':
	main() 