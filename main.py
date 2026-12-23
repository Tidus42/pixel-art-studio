
import sys
import math
from pathlib import Path
from PIL import Image
from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import (
    QPixmap, QImage, QPainter, QColor, QPen
)
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton,
    QFileDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QSlider, QComboBox, QMessageBox, QGroupBox, QScrollArea,
    QSpinBox, QColorDialog, QInputDialog
)

APP_STYLE = """
QMainWindow, QWidget {
    background: #171923;
    color: #edf0f7;
    font-family: Segoe UI;
}
QLabel { color: #edf0f7; }
QPushButton {
    background: #6c63ff;
    color: white;
    border: 0;
    border-radius: 7px;
    padding: 9px 14px;
    font-weight: 600;
}
QPushButton:hover { background: #817aff; }
QPushButton:disabled {
    background: #414454;
    color: #9da2b4;
}
QComboBox, QSpinBox {
    background: #252a38;
    padding: 6px;
    border: 1px solid #3b4153;
    border-radius: 5px;
}
QGroupBox {
    border: 1px solid #363c4d;
    border-radius: 9px;
    margin-top: 12px;
    padding: 10px;
    font-weight: 600;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 5px;
}
QScrollArea { border: none; }
"""


def pil_to_pixmap(image):
    image = image.convert("RGBA")
    data = image.tobytes("raw", "RGBA")
    qimage = QImage(
        data, image.width, image.height,
        QImage.Format_RGBA8888
    )
    return QPixmap.fromImage(qimage.copy())


class PixelCanvas(QWidget):
    TILE_SIZE = 50

    def __init__(self):
        super().__init__()
        self.cells = []
        self.image_width = 0
        self.image_height = 0
        self.grid_width = 50
        self.grid_height = 50
        self.zoom = 12
        self.current_color = QColor("#ff4040")
        self.show_grid = True
        self.setMouseTracking(True)
        self.setMinimumSize(400, 400)

    def set_image(self, image):
        self.image_width = image.width
        self.image_height = image.height
        self.grid_width = math.ceil(image.width / self.TILE_SIZE) * self.TILE_SIZE
        self.grid_height = math.ceil(image.height / self.TILE_SIZE) * self.TILE_SIZE

        self.cells = []
        for y in range(self.grid_height):
            row = []
            for x in range(self.grid_width):
                if x < image.width and y < image.height:
                    row.append(QColor(*image.getpixel((x, y))))
                else:
                    row.append(None)
            self.cells.append(row)

        self.update_size()
        self.update()

    def update_size(self):
        self.setFixedSize(
            max(1, self.grid_width * self.zoom),
            max(1, self.grid_height * self.zoom)
        )

    def set_zoom(self, value):
        self.zoom = value
        self.update_size()
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, False)

        painter.fillRect(self.rect(), QColor("#202534"))

        if not self.cells:
            painter.setPen(QColor("#aab1c5"))
            painter.drawText(
                self.rect(), Qt.AlignCenter,
                "Importez une image pour commencer"
            )
            return

        z = self.zoom

        for y, row in enumerate(self.cells):
            for x, color in enumerate(row):
                rect_x = x * z
                rect_y = y * z

                if color is not None:
                    painter.fillRect(
                        rect_x, rect_y, z, z, color
                    )
                else:
                    painter.fillRect(
                        rect_x, rect_y, z, z,
                        QColor("#303747")
                    )

                if self.show_grid and z >= 5:
                    if x % self.TILE_SIZE == 0:
                        painter.setPen(QPen(QColor("#778099"), 1))
                        painter.drawLine(
                            rect_x, rect_y,
                            rect_x, rect_y + z
                        )
                    if y % self.TILE_SIZE == 0:
                        painter.drawLine(
                            rect_x, rect_y,
                            rect_x + z, rect_y
                        )

                    painter.setPen(QPen(QColor(70, 78, 96, 100), 1))
                    painter.drawRect(rect_x, rect_y, z, z)

        # Contours des tuiles de 50 x 50
        painter.setPen(QPen(QColor("#ffcc66"), 2))
        for x in range(0, self.grid_width + 1, self.TILE_SIZE):
            painter.drawLine(
                x * z, 0, x * z, self.grid_height * z
            )
        for y in range(0, self.grid_height + 1, self.TILE_SIZE):
            painter.drawLine(
                0, y * z, self.grid_width * z, y * z
            )

    def mousePressEvent(self, event):
        self.paint_cell(event.position().toPoint(), event.button())

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton:
            self.paint_cell(event.position().toPoint(), Qt.LeftButton)

    def paint_cell(self, pos, button):
        if not self.cells:
            return

        x = pos.x() // self.zoom
        y = pos.y() // self.zoom

        if (
            x < 0 or y < 0
            or x >= self.grid_width
            or y >= self.grid_height
        ):
            return

        if button == Qt.RightButton:
            self.cells[y][x] = None
        elif button == Qt.LeftButton:
            self.cells[y][x] = QColor(self.current_color)

        self.update(
            x * self.zoom, y * self.zoom,
            self.zoom, self.zoom
        )

    def export_image(self):
        if not self.cells:
            return None

        image = Image.new(
            "RGBA",
            (self.grid_width, self.grid_height),
            (0, 0, 0, 0)
        )

        for y, row in enumerate(self.cells):
            for x, color in enumerate(row):
                if color is not None:
                    image.putpixel(
                        (x, y),
                        (
                            color.red(),
                            color.green(),
                            color.blue(),
                            color.alpha()
                        )
                    )

        return image


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Pixel Art Studio 2.0")
        self.resize(1350, 850)

        self.source = None
        self.source_path = None
        self.result = None
        self.current_color = QColor("#ff4040")

        root = QWidget()
        self.setCentralWidget(root)
        main_layout = QVBoxLayout(root)
        main_layout.setContentsMargins(18, 14, 18, 14)

        header = QHBoxLayout()

        title_box = QVBoxLayout()
        title = QLabel("PIXEL ART STUDIO")
        title.setStyleSheet(
            "font-size:25px;font-weight:800;"
            "letter-spacing:2px;color:white;"
        )
        subtitle = QLabel(
            "Votre atelier de création pixel art"
        )
        subtitle.setStyleSheet("color:#aab1c5;")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch()

        self.open_btn = QPushButton("＋ Importer une image")
        self.open_btn.clicked.connect(self.open_image)
        header.addWidget(self.open_btn)

        main_layout.addLayout(header)

        body = QHBoxLayout()

        # Zone de travail
        editor_box = QVBoxLayout()
        editor_box.addWidget(QLabel("ZONE DE CRÉATION"))

        self.canvas = PixelCanvas()

        self.scroll = QScrollArea()
        self.scroll.setWidget(self.canvas)
        self.scroll.setWidgetResizable(False)
        editor_box.addWidget(self.scroll, 1)

        # Barre de zoom
        zoom_row = QHBoxLayout()
        zoom_row.addWidget(QLabel("Zoom"))

        self.zoom_slider = QSlider(Qt.Horizontal)
        self.zoom_slider.setRange(3, 24)
        self.zoom_slider.setValue(12)
        self.zoom_slider.valueChanged.connect(
            self.canvas.set_zoom
        )
        zoom_row.addWidget(self.zoom_slider, 1)

        self.zoom_label = QLabel("12 px")
        zoom_row.addWidget(self.zoom_label)
        self.zoom_slider.valueChanged.connect(
            lambda v: self.zoom_label.setText(f"{v} px")
        )
        editor_box.addLayout(zoom_row)

        body.addLayout(editor_box, 4)

        # Panneau de réglages
        side = QVBoxLayout()

        resolution_group = QGroupBox("Dimensions du pixel art")
        resolution_form = QFormLayout(resolution_group)

        self.resolution_combo = QComboBox()
        self.resolution_combo.addItems([
            "50 cases", "100 cases",
            "150 cases", "200 cases", "Personnalisée"
        ])
        self.resolution_combo.currentIndexChanged.connect(
            self.custom_resolution_visibility
        )
        self.resolution_combo.currentIndexChanged.connect(
            self.convert_if_ready
        )
        self.custom_spin.valueChanged.connect(
            self.convert_if_ready
        )
        resolution_form.addRow(
            "Résolution maximale", self.resolution_combo
        )

        self.custom_spin = QSpinBox()
        self.custom_spin.setRange(50, 1000)
        self.custom_spin.setSingleStep(50)
        self.custom_spin.setValue(250)
        self.custom_spin.setSuffix(" cases")
        self.custom_spin.setVisible(False)
        resolution_form.addRow(
            "Résolution personnalisée", self.custom_spin
        )

        side.addWidget(resolution_group)

        color_group = QGroupBox("Couleurs")
        color_layout = QVBoxLayout(color_group)

        self.colors_slider = QSlider(Qt.Horizontal)
        self.colors_slider.setRange(4, 256)
        self.colors_slider.setValue(32)

        self.colors_label = QLabel("32 couleurs")
        self.colors_slider.valueChanged.connect(
            lambda v: self.colors_label.setText(
                f"{v} couleurs"
            )
        )

        color_layout.addWidget(self.colors_label)
        color_layout.addWidget(self.colors_slider)
        side.addWidget(color_group)

        self.convert_btn = QPushButton("⚡ Convertir l'image")
        self.convert_btn.clicked.connect(self.convert_image)
        self.convert_btn.setEnabled(False)
        side.addWidget(self.convert_btn)

        # Outils de dessin
        tools_group = QGroupBox("Outils de dessin")
        tools_layout = QVBoxLayout(tools_group)

        self.color_btn = QPushButton("Choisir une couleur")
        self.color_btn.clicked.connect(self.choose_color)
        tools_layout.addWidget(self.color_btn)

        self.color_preview = QLabel(" ")
        self.color_preview.setFixedHeight(28)
        self.color_preview.setStyleSheet(
            "background:#ff4040;border-radius:5px;"
        )
        tools_layout.addWidget(self.color_preview)

        self.erase_btn = QPushButton(
            "Gomme : clic droit sur une case"
        )
        self.erase_btn.setEnabled(False)
        tools_layout.addWidget(self.erase_btn)

        side.addWidget(tools_group)

        # Export
        export_group = QGroupBox("Exporter")
        export_layout = QVBoxLayout(export_group)

        self.format_combo = QComboBox()
        self.format_combo.addItems(["PNG", "JPG", "BMP"])
        export_layout.addWidget(self.format_combo)

        self.export_btn = QPushButton("↓ Enregistrer le dessin")
        self.export_btn.clicked.connect(self.export_image)
        self.export_btn.setEnabled(False)
        export_layout.addWidget(self.export_btn)

        side.addWidget(export_group)

        side.addStretch()
        body.addLayout(side, 1)

        main_layout.addLayout(body, 1)

        self.statusBar().showMessage(
            "Prêt — importez une image pour commencer."
        )

    def custom_resolution_visibility(self, index):
        self.custom_spin.setVisible(index == 4)

    def get_resolution(self):
        index = self.resolution_combo.currentIndex()

        if index == 4:
            return self.custom_spin.value()

        return [50, 100, 150, 200][index]

    def convert_if_ready(self, *_):
        if self.source is not None:
            self.convert_image()

    def open_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Choisir une image",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp *.webp)"
        )

        if not path:
            return

        try:
            self.source = Image.open(path).convert("RGB")
            self.source_path = Path(path)
            self.convert_btn.setEnabled(True)
            self.convert_image()

            self.statusBar().showMessage(
                f"Image chargée : {self.source_path.name}"
            )

        except Exception as exc:
            QMessageBox.critical(
                self, "Erreur d'ouverture", str(exc)
            )

    def convert_image(self):
        if self.source is None:
            return

        try:
            maximum = self.get_resolution()
            colors = self.colors_slider.value()

            # Conservation des proportions :
            # le plus grand côté correspond à la résolution choisie.
            ratio = maximum / max(
                self.source.width, self.source.height
            )

            width = max(
                1, round(self.source.width * ratio)
            )
            height = max(
                1, round(self.source.height * ratio)
            )

            small = self.source.resize(
                (width, height),
                Image.Resampling.LANCZOS
            )

            small = small.quantize(
                colors=colors,
                method=Image.Quantize.MEDIANCUT
            ).convert("RGB")

            self.result = small
            self.canvas.set_image(small)

            self.export_btn.setEnabled(True)
            self.erase_btn.setEnabled(True)

            tiles_x = math.ceil(width / 50)
            tiles_y = math.ceil(height / 50)

            self.statusBar().showMessage(
                f"Pixel art : {width} × {height} cases | "
                f"{tiles_x * tiles_y} tuiles de 50 × 50"
            )

        except Exception as exc:
            QMessageBox.critical(
                self, "Erreur de conversion", str(exc)
            )

    def choose_color(self):
        color = QColorDialog.getColor(
            self.current_color, self,
            "Choisir une couleur"
        )

        if color.isValid():
            self.current_color = color
            self.canvas.current_color = color

            self.color_preview.setStyleSheet(
                f"background:{color.name()};"
                "border-radius:5px;"
            )

    def export_image(self):
        image = self.canvas.export_image()

        if image is None:
            return

        fmt = self.format_combo.currentText()

        default_name = (
            self.source_path.stem
            if self.source_path else "pixel-art"
        ) + f"_pixel_art.{fmt.lower()}"

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Enregistrer le pixel art",
            default_name,
            f"{fmt} (*.{fmt.lower()})"
        )

        if not path:
            return

        try:
            if fmt == "JPG":
                background = Image.new(
                    "RGB", image.size, "white"
                )
                background.paste(
                    image, mask=image.getchannel("A")
                )
                image = background

            image.save(
                path,
                format={
                    "JPG": "JPEG",
                    "PNG": "PNG",
                    "BMP": "BMP"
                }[fmt]
            )

            QMessageBox.information(
                self,
                "Export terminé",
                "Votre dessin a été enregistré."
            )

            self.statusBar().showMessage(
                f"Image enregistrée : {path}"
            )

        except Exception as exc:
            QMessageBox.critical(
                self, "Erreur d'exportation", str(exc)
            )


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(APP_STYLE)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
