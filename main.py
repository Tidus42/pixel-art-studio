import sys
from pathlib import Path
from PIL import Image, ImageEnhance
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap, QImage
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton, QFileDialog,
    QVBoxLayout, QHBoxLayout, QFormLayout, QSlider, QComboBox, QMessageBox,
    QGroupBox, QScrollArea
)

APP_STYLE = """
QMainWindow, QWidget { background: #171923; color: #edf0f7; font-family: Segoe UI; }
QLabel { color: #edf0f7; }
QPushButton { background: #6c63ff; color: white; border: 0; border-radius: 7px; padding: 9px 14px; font-weight: 600; }
QPushButton:hover { background: #817aff; }
QPushButton:disabled { background: #414454; color: #9da2b4; }
QComboBox, QSlider { background: #252a38; padding: 6px; border: 1px solid #3b4153; border-radius: 5px; }
QGroupBox { border: 1px solid #363c4d; border-radius: 9px; margin-top: 12px; padding: 10px; font-weight: 600; }
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }
"""

def pil_to_pixmap(image):
    image = image.convert("RGBA")
    data = image.tobytes("raw", "RGBA")
    qimg = QImage(data, image.width, image.height, QImage.Format_RGBA8888)
    return QPixmap.fromImage(qimg.copy())

class Preview(QLabel):
    def __init__(self, placeholder):
        super().__init__(placeholder)
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumSize(320, 300)
        self.setStyleSheet("background:#202534;border:1px dashed #50586d;border-radius:10px;padding:8px;")
        self.setWordWrap(True)
        self.original_pixmap = None

    def show_image(self, image):
        self.original_pixmap = pil_to_pixmap(image)
        self._fit()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._fit()

    def _fit(self):
        if self.original_pixmap:
            margins = self.contentsMargins()

            available_width = max(
                1, self.width() - margins.left() - margins.right()
            )

            available_height = max(
                1, self.height() - margins.top() - margins.bottom()
            )

            self.setPixmap(self.original_pixmap.scaled(
                available_width,
                available_height,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            ))

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pixel Art Studio")
        self.resize(1180, 760)
        self.source = None
        self.result = None

        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(14)

        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel("PIXEL ART STUDIO")
        title.setStyleSheet("font-size:24px;font-weight:800;letter-spacing:2px;color:#ffffff;")
        subtitle = QLabel("Transformez vos images en créations pixelisées")
        subtitle.setStyleSheet("color:#aab1c5;font-size:12px;")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch()
        self.open_btn = QPushButton("＋  Importer une image")
        self.open_btn.clicked.connect(self.open_image)
        header.addWidget(self.open_btn)
        layout.addLayout(header)

        body = QHBoxLayout()
        body.setSpacing(16)
        previews = QHBoxLayout()
        previews.setSpacing(12)
        left_box = QVBoxLayout()
        left_box.addWidget(QLabel("IMAGE ORIGINALE"))
        self.original_preview = Preview("Importez une image pour commencer")
        left_box.addWidget(self.original_preview, 1)
        right_box = QVBoxLayout()
        right_box.addWidget(QLabel("APERÇU PIXEL ART"))
        self.result_preview = Preview("Votre résultat apparaîtra ici")
        right_box.addWidget(self.result_preview, 1)
        previews.addLayout(left_box, 1)
        previews.addLayout(right_box, 1)
        body.addLayout(previews, 4)

        side = QVBoxLayout()
        settings = QGroupBox("Réglages de conversion")
        form = QFormLayout(settings)
        self.pixel_slider = QSlider(Qt.Horizontal)
        self.pixel_slider.setRange(2, 64)
        self.pixel_slider.setValue(16)
        self.pixel_value = QLabel("16 px")
        pixel_row = QHBoxLayout()
        pixel_row.addWidget(self.pixel_slider, 1)
        pixel_row.addWidget(self.pixel_value)
        pixel_wrap = QWidget()
        pixel_wrap.setLayout(pixel_row)
        form.addRow("Taille des pixels", pixel_wrap)

        self.colors_slider = QSlider(Qt.Horizontal)
        self.colors_slider.setRange(4, 256)
        self.colors_slider.setValue(32)
        self.colors_value = QLabel("32")
        colors_row = QHBoxLayout()
        colors_row.addWidget(self.colors_slider, 1)
        colors_row.addWidget(self.colors_value)
        colors_wrap = QWidget()
        colors_wrap.setLayout(colors_row)
        form.addRow("Nombre de couleurs", colors_wrap)

        self.style_combo = QComboBox()
        self.style_combo.addItems(["Classique", "Rétro 8-bit", "16-bit", "Game Boy", "Minecraft"])
        form.addRow("Style", self.style_combo)
        side.addWidget(settings)

        self.convert_btn = QPushButton("⚡  Générer le pixel art")
        self.convert_btn.setEnabled(False)
        self.convert_btn.clicked.connect(self.convert_image)
        side.addWidget(self.convert_btn)

        export_group = QGroupBox("Exporter le résultat")
        export_layout = QVBoxLayout(export_group)
        self.format_combo = QComboBox()
        self.format_combo.addItems(["PNG", "JPG", "BMP"])
        export_layout.addWidget(self.format_combo)
        self.export_btn = QPushButton("↓  Enregistrer l'image")
        self.export_btn.setEnabled(False)
        self.export_btn.clicked.connect(self.export_image)
        export_layout.addWidget(self.export_btn)
        side.addWidget(export_group)
        side.addStretch()
        body.addLayout(side, 1)
        layout.addLayout(body, 1)

        self.pixel_slider.valueChanged.connect(lambda v: self.pixel_value.setText(f"{v} px"))
        self.colors_slider.valueChanged.connect(lambda v: self.colors_value.setText(str(v)))
        self.pixel_slider.valueChanged.connect(self.convert_if_ready)
        self.colors_slider.valueChanged.connect(self.convert_if_ready)
        self.style_combo.currentIndexChanged.connect(self.convert_if_ready)

        self.statusBar().showMessage("Prêt — importez une image pour commencer.")

    def open_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Choisir une image", "",
            "Images (*.png *.jpg *.jpeg *.bmp *.webp)"
        )
        if not path:
            return
        try:
            self.source = Image.open(path).convert("RGB")
            self.source_path = Path(path)
            self.original_preview.show_image(self.source)
            self.convert_btn.setEnabled(True)
            self.convert_image()
            self.statusBar().showMessage(f"Image chargée : {self.source_path.name}")
        except Exception as exc:
            QMessageBox.critical(self, "Erreur d'ouverture", str(exc))

    def convert_if_ready(self, *_):
        if self.source is not None:
            self.convert_image()

    def convert_image(self):
        if self.source is None:
            return
        try:
            pixel = self.pixel_slider.value()
            colors = self.colors_slider.value()
            style = self.style_combo.currentText()

            # Downsample then upscale with nearest-neighbor to create crisp square pixels.
            small_w = max(1, self.source.width // pixel)
            small_h = max(1, self.source.height // pixel)
            small = self.source.resize((small_w, small_h), Image.Resampling.BOX)

            if style == "Game Boy":
                palette = [(15, 56, 15), (48, 98, 48), (139, 172, 15), (155, 188, 15)]
                small = small.quantize(colors=4).convert("RGB")
                # Map luminance to a four-tone green palette.
                gray = small.convert("L")
                lut = [palette[min(3, value * 4 // 256)] for value in range(256)]
                small = gray.point(lambda x: x).convert("RGB")
                small = Image.eval(gray, lambda x: x).convert("RGB")
                px = small.load()
                for y in range(small.height):
                    for x in range(small.width):
                        px[x, y] = palette[min(3, gray.getpixel((x, y)) * 4 // 256)]
            else:
                if style == "Rétro 8-bit":
                    colors = min(colors, 16)
                elif style == "16-bit":
                    colors = min(colors, 64)
                elif style == "Minecraft":
                    colors = min(colors, 24)
                small = small.quantize(colors=colors, method=Image.Quantize.MEDIANCUT).convert("RGB")

            self.result = small.resize(self.source.size, Image.Resampling.NEAREST)
            self.result_preview.show_image(self.result)
            self.export_btn.setEnabled(True)
            self.statusBar().showMessage(f"Conversion terminée — {self.result.width} × {self.result.height} px")
        except Exception as exc:
            QMessageBox.critical(self, "Erreur de conversion", str(exc))

    def export_image(self):
        if self.result is None:
            return
        fmt = self.format_combo.currentText()
        default_name = (self.source_path.stem if hasattr(self, "source_path") else "pixel-art") + f"_pixel_art.{fmt.lower()}"
        path, _ = QFileDialog.getSaveFileName(
            self, "Enregistrer le pixel art", default_name,
            f"{fmt} (*.{fmt.lower()})"
        )
        if not path:
            return
        try:
            image = self.result
            if fmt == "JPG":
                image = image.convert("RGB")
            image.save(path, format={"JPG": "JPEG", "PNG": "PNG", "BMP": "BMP"}[fmt])
            self.statusBar().showMessage(f"Image enregistrée : {path}")
            QMessageBox.information(self, "Export terminé", "Votre pixel art a été enregistré.")
        except Exception as exc:
            QMessageBox.critical(self, "Erreur d'exportation", str(exc))

def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(APP_STYLE)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
