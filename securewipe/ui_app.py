# ui/ui_app.py
import sys, os
from PySide6.QtWidgets import QApplication, QMainWindow, QListWidget, QPushButton, QComboBox, QProgressBar, QLabel, QVBoxLayout, QWidget, QMessageBox, QFileDialog
from PySide6.QtCore import QThread, Signal, QObject
import secure_wipe_core
import datetime
from certificate import create_certificate_files
from verify import sample_and_hash

class Worker(QObject):
    progress = Signal(int)
    finished = Signal(dict)
    def __init__(self, devnode, method, samples, sample_size):
        super().__init__()
        self.devnode = devnode
        self.method = method
        self.samples = samples
        self.sample_size = sample_size

    def run(self):
        if self.method == "overwrite":
            def cb(p): self.progress.emit(p)
            rc = secure_wipe_core.start_overwrite(self.devnode, 4096, cb)
            verification = (rc == 0)
            # perform sector sampling verification
            try:
                hashes = sample_and_hash(self.devnode, sample_count=self.samples, sample_size=self.sample_size)
            except Exception as e:
                hashes = [{"error": str(e)}]
            report = {"device": self.devnode, "method":"overwrite", "start": datetime.datetime.utcnow().isoformat()+"Z", "end": datetime.datetime.utcnow().isoformat()+"Z", "verification": verification, "samples": hashes}
            self.finished.emit(report)
        elif self.method == "ata_secure_erase":
            def cb(p): self.progress.emit(p)
            rc = secure_wipe_core.ata_secure_erase_hdparm(self.devnode, cb)
            verification = (rc == 0)
            # sample after erase
            try:
                hashes = sample_and_hash(self.devnode, sample_count=self.samples, sample_size=self.sample_size)
            except Exception as e:
                hashes = [{"error": str(e)}]
            report = {"device": self.devnode, "method":"ata_secure_erase", "start": datetime.datetime.utcnow().isoformat()+"Z", "end": datetime.datetime.utcnow().isoformat()+"Z", "verification": verification, "samples": hashes}
            self.finished.emit(report)
        elif self.method == "nvme_sanitize":
            def cb(p): self.progress.emit(p)
            rc = secure_wipe_core.nvme_sanitize_cli(self.devnode, cb)
            verification = (rc == 0)
            try:
                hashes = sample_and_hash(self.devnode, sample_count=self.samples, sample_size=self.sample_size)
            except Exception as e:
                hashes = [{"error": str(e)}]
            report = {"device": self.devnode, "method":"nvme_sanitize", "start": datetime.datetime.utcnow().isoformat()+"Z", "end": datetime.datetime.utcnow().isoformat()+"Z", "verification": verification, "samples": hashes}
            self.finished.emit(report)
        else:
            self.finished.emit({"device":self.devnode, "method":"unknown", "verification":False})

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Secure Wipe VM POC")
        self.list = QListWidget()
        self.scan_btn = QPushButton("Scan")
        self.method_combo = QComboBox()
        self.method_combo.addItems(["overwrite", "ata_secure_erase", "nvme_sanitize"])
        self.wipe_btn = QPushButton("Start Wipe")
        self.progress = QProgressBar()
        self.samples_label = QLabel("Samples:")
        self.samples_combo = QComboBox()
        self.samples_combo.addItems([str(x) for x in (1,3,5,10)])
        self.sample_size_label = QLabel("Sample size (bytes):")
        self.sample_size_combo = QComboBox()
        self.sample_size_combo.addItems([str(x) for x in (512,4096,16384)])
        layout = QVBoxLayout()
        layout.addWidget(self.list)
        layout.addWidget(self.scan_btn)
        layout.addWidget(QLabel("Method"))
        layout.addWidget(self.method_combo)
        layout.addWidget(self.samples_label)
        layout.addWidget(self.samples_combo)
        layout.addWidget(self.sample_size_label)
        layout.addWidget(self.sample_size_combo)
        layout.addWidget(self.wipe_btn)
        layout.addWidget(self.progress)
        w = QWidget()
        w.setLayout(layout)
        self.setCentralWidget(w)
        self.scan_btn.clicked.connect(self.scan)
        self.wipe_btn.clicked.connect(self.start_wipe)
        self.thread = None
        self.worker = None

    def scan(self):
        self.list.clear()
        devices = secure_wipe_core.scan_devices()
        for d in devices:
            text = f"{d['devnode']} | {d['model'] or 'unknown'} | {d['serial'] or 'unknown'} | {d['size_bytes']}"
            self.list.addItem(text)

    def start_wipe(self):
        item = self.list.currentItem()
        if not item:
            QMessageBox.warning(self, "Select", "Select a device first")
            return
        devnode = item.text().split("|")[0].strip()
        method = self.method_combo.currentText()
        samples = int(self.samples_combo.currentText())
        sample_size = int(self.sample_size_combo.currentText())
        ok = QMessageBox.question(self, "Confirm", f"You are about to {method} on {devnode}. This is irreversible. Continue?")
        if ok != QMessageBox.StandardButton.Yes: return
        self.worker = Worker(devnode, method, samples, sample_size)
        self.thread = QThread()
        self.worker.moveToThread(self.thread)
        self.worker.progress.connect(self.progress.setValue)
        self.worker.finished.connect(self.on_finished)
        self.thread.started.connect(self.worker.run)
        self.thread.start()

    def on_finished(self, report):
        if self.thread:
            self.thread.quit()
            self.thread.wait()
        pk_path, _ = QFileDialog.getOpenFileName(self, "Select private key (PEM)", filter="PEM files (*.pem);;All files (*)")
        if not pk_path:
            QMessageBox.information(self, "No Key", "No key selected - will not sign. Report will be printed to console.")
            print(report)
            return
        with open(pk_path, "rb") as f:
            pk = f.read()
        jsonp, pdfp = create_certificate_files(report, pk)
        QMessageBox.information(self, "Done", f"Saved: {jsonp} and {pdfp}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec())
