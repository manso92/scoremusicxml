from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import QMimeData, QThread, Qt, QSize
from PySide6.QtGui import QAction, QDragEnterEvent, QDropEvent, QImage, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QProgressBar,
    QSizePolicy,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from app.config import AppConfig, save_config
from app.services.image_preprocess import SUPPORTED_INPUT_SUFFIXES
from app.workers.conversion_worker import ConversionWorker


class MainWindow(QMainWindow):
    def __init__(self, config: AppConfig):
        super().__init__()
        self.logger = logging.getLogger(__name__)
        self.config = config
        self.input_path: Path | None = None
        self.output_path: Path | None = None
        self.worker_thread: QThread | None = None
        self.worker: ConversionWorker | None = None
        self._pdf_document = None

        self.setWindowTitle("Score to MusicXML")
        self.resize(1120, 760)
        self.setAcceptDrops(True)
        self._build_ui()
        self._apply_styles()

    def _build_ui(self) -> None:
        central_widget = QWidget(self)
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(28, 28, 28, 28)
        layout.setSpacing(18)

        heading = QLabel("Score to MusicXML")
        heading.setObjectName("Heading")
        subtitle = QLabel(
            "Convierte partituras en imagen o PDF a MusicXML usando preprocesado OpenCV, Audiveris y validacion con music21."
        )
        subtitle.setWordWrap(True)
        subtitle.setObjectName("Subtitle")

        top_bar = QHBoxLayout()
        self.select_button = QPushButton("Seleccionar archivo")
        self.select_button.clicked.connect(self.select_input_file)
        self.configure_button = QPushButton("Configurar Audiveris")
        self.configure_button.clicked.connect(self.select_audiveris_executable)
        self.save_button = QPushButton("Guardar como...")
        self.save_button.clicked.connect(self.select_output_file)
        self.convert_button = QPushButton("Convertir a MusicXML")
        self.convert_button.clicked.connect(self.start_conversion)

        top_bar.addWidget(self.select_button)
        top_bar.addWidget(self.configure_button)
        top_bar.addWidget(self.save_button)
        top_bar.addStretch(1)
        top_bar.addWidget(self.convert_button)

        self.drop_area = QLabel("Arrastra aqui una imagen o PDF de partitura")
        self.drop_area.setObjectName("DropArea")
        self.drop_area.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.drop_area.setMinimumHeight(120)

        content_layout = QHBoxLayout()
        content_layout.setSpacing(18)

        preview_card = QFrame()
        preview_card.setObjectName("Card")
        preview_layout = QVBoxLayout(preview_card)
        preview_title = QLabel("Vista previa")
        preview_title.setObjectName("SectionTitle")
        self.preview_label = QLabel("No hay archivo cargado")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setMinimumSize(640, 440)
        self.preview_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.preview_label.setWordWrap(True)
        preview_layout.addWidget(preview_title)
        preview_layout.addWidget(self.preview_label, 1)

        details_card = QFrame()
        details_card.setObjectName("Card")
        details_layout = QVBoxLayout(details_card)
        details_title = QLabel("Estado")
        details_title.setObjectName("SectionTitle")
        self.input_label = QLabel("Archivo: sin seleccionar")
        self.input_label.setWordWrap(True)
        self.output_label = QLabel("Salida: sin seleccionar")
        self.output_label.setWordWrap(True)
        self.audiveris_label = QLabel(self._audiveris_text())
        self.audiveris_label.setWordWrap(True)
        self.status_label = QLabel("Listo para convertir.")
        self.status_label.setWordWrap(True)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)

        details_layout.addWidget(details_title)
        details_layout.addWidget(self.input_label)
        details_layout.addWidget(self.output_label)
        details_layout.addWidget(self.audiveris_label)
        details_layout.addWidget(self.status_label)
        details_layout.addWidget(self.progress_bar)
        details_layout.addStretch(1)

        content_layout.addWidget(preview_card, 3)
        content_layout.addWidget(details_card, 2)

        layout.addWidget(heading)
        layout.addWidget(subtitle)
        layout.addLayout(top_bar)
        layout.addWidget(self.drop_area)
        layout.addLayout(content_layout)

        self.setCentralWidget(central_widget)
        status_bar = QStatusBar()
        status_bar.showMessage("Esperando un archivo de partitura")
        self.setStatusBar(status_bar)

        about_action = QAction("Acerca de", self)
        about_action.triggered.connect(self.show_about_dialog)
        self.menuBar().addAction(about_action)

    def _apply_styles(self) -> None:
        self.setStyleSheet(
            """
            QMainWindow {
                background: #f4efe6;
            }
            QLabel#Heading {
                color: #1c2a39;
                font-size: 30px;
                font-weight: 700;
            }
            QLabel#Subtitle {
                color: #425466;
                font-size: 14px;
            }
            QLabel#DropArea {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #fff7eb, stop:1 #e5f1f7);
                border: 2px dashed #c97a40;
                border-radius: 18px;
                color: #77411f;
                font-size: 16px;
                padding: 24px;
            }
            QFrame#Card {
                background: rgba(255, 255, 255, 0.88);
                border: 1px solid #d7d2ca;
                border-radius: 22px;
            }
            QLabel#SectionTitle {
                color: #1c2a39;
                font-size: 18px;
                font-weight: 600;
            }
            QPushButton {
                background: #1f5f7a;
                border: none;
                border-radius: 10px;
                color: white;
                padding: 10px 16px;
                font-weight: 600;
            }
            QPushButton:hover {
                background: #2d7897;
            }
            QPushButton:disabled {
                background: #96a1a8;
            }
            QProgressBar {
                border: 1px solid #d7d2ca;
                border-radius: 10px;
                background: #f3f5f7;
                text-align: center;
                min-height: 16px;
            }
            QProgressBar::chunk {
                border-radius: 9px;
                background: #c97a40;
            }
            """
        )

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if self._extract_file_path(event.mimeData()) is not None:
            event.acceptProposedAction()
            return
        event.ignore()

    def dropEvent(self, event: QDropEvent) -> None:
        file_path = self._extract_file_path(event.mimeData())
        if file_path is None:
            event.ignore()
            return

        self.load_input_file(file_path)
        event.acceptProposedAction()

    def _extract_file_path(self, mime_data: QMimeData) -> Path | None:
        if not mime_data.hasUrls():
            return None

        for url in mime_data.urls():
            candidate = Path(url.toLocalFile())
            if candidate.suffix.lower() in SUPPORTED_INPUT_SUFFIXES:
                return candidate
        return None

    def select_input_file(self) -> None:
        start_dir = self.config.last_input_dir or str(Path.home())
        selected, _ = QFileDialog.getOpenFileName(
            self,
            "Selecciona una partitura",
            start_dir,
            "Scores (*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.webp *.pdf)",
        )
        if selected:
            self.load_input_file(Path(selected))

    def load_input_file(self, file_path: Path) -> None:
        self.input_path = file_path
        self.config.last_input_dir = str(file_path.parent)
        save_config(self.config)
        self.input_label.setText(f"Archivo: {file_path}")
        self.status_label.setText("Archivo cargado. Selecciona la salida y ejecuta la conversion.")
        self.statusBar().showMessage(f"Archivo cargado: {file_path.name}")

        self.output_path = file_path.with_suffix(".musicxml")
        self.output_label.setText(f"Salida: {self.output_path}")

        self._update_preview(file_path)

    def select_output_file(self) -> None:
        start_dir = self.config.last_output_dir or str(self.input_path.parent if self.input_path else Path.home())
        selected, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar MusicXML como",
            str(Path(start_dir) / (self.input_path.stem + ".musicxml") if self.input_path else Path(start_dir) / "score.musicxml"),
            "MusicXML (*.musicxml *.xml *.mxl)",
        )
        if selected:
            self.output_path = Path(selected)
            self.config.last_output_dir = str(self.output_path.parent)
            save_config(self.config)
            self.output_label.setText(f"Salida: {self.output_path}")

    def select_audiveris_executable(self) -> None:
        selected, _ = QFileDialog.getOpenFileName(
            self,
            "Selecciona el ejecutable de Audiveris",
            str(Path.home()),
            "Executable (*)",
        )
        if selected:
            self.config.audiveris_path = str(Path(selected))
            save_config(self.config)
            self.audiveris_label.setText(self._audiveris_text())
            self.statusBar().showMessage("Ruta de Audiveris guardada")

    def start_conversion(self) -> None:
        if self.input_path is None:
            self._show_error("Selecciona primero una imagen o PDF de partitura.")
            return

        if not self.config.audiveris_path:
            self._show_error("Configura la ruta del ejecutable de Audiveris antes de convertir.")
            return

        if self.output_path is None:
            self.select_output_file()
            if self.output_path is None:
                return

        self._set_busy(True)
        self.progress_bar.setValue(0)
        self.status_label.setText("Iniciando conversion...")

        self.worker_thread = QThread(self)
        self.worker = ConversionWorker(self.input_path, self.output_path, self.config)
        self.worker.moveToThread(self.worker_thread)
        self.worker_thread.started.connect(self.worker.run)
        self.worker.progress_changed.connect(self.progress_bar.setValue)
        self.worker.status_changed.connect(self._set_status)
        self.worker.finished.connect(self._conversion_finished)
        self.worker.failed.connect(self._conversion_failed)
        self.worker.finished.connect(self.worker_thread.quit)
        self.worker.failed.connect(self.worker_thread.quit)
        self.worker_thread.finished.connect(self._cleanup_worker)
        self.worker_thread.start()

    def _cleanup_worker(self) -> None:
        if self.worker is not None:
            self.worker.deleteLater()
            self.worker = None
        if self.worker_thread is not None:
            self.worker_thread.deleteLater()
            self.worker_thread = None

    def _conversion_finished(self, output_path: str) -> None:
        self._set_busy(False)
        self.progress_bar.setValue(100)
        self.status_label.setText(f"Conversion completada: {output_path}")
        self.statusBar().showMessage("Conversion completada")
        QMessageBox.information(self, "Conversion finalizada", f"MusicXML generado en:\n{output_path}")

    def _conversion_failed(self, error_message: str) -> None:
        self._set_busy(False)
        self.progress_bar.setValue(0)
        self.status_label.setText(error_message)
        self.statusBar().showMessage("Conversion fallida")
        self._show_error(error_message)

    def _set_busy(self, is_busy: bool) -> None:
        self.select_button.setDisabled(is_busy)
        self.save_button.setDisabled(is_busy)
        self.configure_button.setDisabled(is_busy)
        self.convert_button.setDisabled(is_busy)

    def _set_status(self, message: str) -> None:
        self.status_label.setText(message)
        self.statusBar().showMessage(message)

    def _show_error(self, message: str) -> None:
        QMessageBox.critical(self, "Error", message)

    def _audiveris_text(self) -> str:
        return f"Audiveris: {self.config.audiveris_path or 'sin configurar'}"

    def show_about_dialog(self) -> None:
        QMessageBox.information(
            self,
            "Acerca de",
            "Score to MusicXML\n\nPySide6 + OpenCV + Audiveris + music21",
        )

    def _update_preview(self, file_path: Path) -> None:
        if file_path.suffix.lower() == ".pdf":
            pixmap = self._render_pdf_preview(file_path)
            if pixmap is None:
                self.preview_label.setPixmap(QPixmap())
                self.preview_label.setText("Vista previa PDF no disponible en este entorno.\nEl archivo se convertira igualmente.")
                return
            self._set_preview_pixmap(pixmap)
            return

        pixmap = QPixmap(str(file_path))
        if pixmap.isNull():
            self.preview_label.setPixmap(QPixmap())
            self.preview_label.setText("No se pudo cargar la vista previa de la imagen.")
            return
        self._set_preview_pixmap(pixmap)

    def _render_pdf_preview(self, file_path: Path) -> QPixmap | None:
        try:
            from PySide6.QtPdf import QPdfDocument, QPdfDocumentRenderOptions
        except ImportError:
            return None

        document = QPdfDocument(self)
        self._pdf_document = document
        load_error = document.load(str(file_path))
        if load_error != QPdfDocument.Error.None_:
            return None
        if document.status() != QPdfDocument.Status.Ready or document.pageCount() == 0:
            return None

        page_size = document.pagePointSize(0)
        target_size = QSize(max(640, int(page_size.width() * 1.2)), max(480, int(page_size.height() * 1.2)))
        image = document.render(0, target_size, QPdfDocumentRenderOptions())
        if isinstance(image, QImage) and not image.isNull():
            return QPixmap.fromImage(image)
        return None

    def _set_preview_pixmap(self, pixmap: QPixmap) -> None:
        self.preview_label.setText("")
        scaled = pixmap.scaled(
            self.preview_label.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.preview_label.setPixmap(scaled)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self.input_path is not None:
            self._update_preview(self.input_path)
