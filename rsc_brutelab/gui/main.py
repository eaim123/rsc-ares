"""
RSC Ares GUI.

Dynamic graphical interface for configuring controlled
authentication laboratory tests.

This stage prepares and validates configurations only.
No authentication attempts are performed yet.
"""

from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

from PySide6.QtCore import QObject, QThread, Qt, Signal, Slot
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QProgressBar,
    QScrollArea,
    QSpinBox,
    QDoubleSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from rsc_brutelab.core.credentials import (
    build_values,
    credential_count,
)
from rsc_brutelab.core.result import (
    AuthenticationResult,
    AuthenticationStatus,
)

from rsc_brutelab.engines.registry import (
    get_engine,
)

from rsc_brutelab.core.services import (
    SERVICES,
    ServiceDefinition,
    get_service,
)
from rsc_brutelab.version import __version__


import ipaddress


def ensure_private_target(host: str) -> None:
    """Permite solo IPs privadas, loopback, link-local o localhost."""
    h = host.strip().lower()
    if h == "localhost":
        return
    try:
        ip = ipaddress.ip_address(h)
    except ValueError:
        raise ValueError(
            "Solo se permiten IPs privadas o 'localhost'. "
            "Escriba una IP privada, por ejemplo 192.168.x.x."
        )
    if not (ip.is_private or ip.is_loopback or ip.is_link_local):
        raise ValueError(
            f"La IP {h} es pública y no está permitida. "
            "RSC Ares solo prueba objetivos privados de laboratorio."
        )


class SimulationWorker(QObject):

    result_ready = Signal(object)
    finished = Signal()
    status_changed = Signal(str)

    def __init__(
        self,
        service: str,
        host: str,
        port: int,
        users: list[str],
        passwords: list[str],
        delay: float,
        timeout: float,
        stop_on_success: bool,
    ) -> None:
        super().__init__()

        self.service = service
        self.host = host
        ensure_private_target(host)
        self.port = port
        self.users = users
        self.passwords = passwords
        self.delay = delay
        self.timeout = timeout
        self.stop_on_success = stop_on_success

        self._stop_requested = False
        self._paused = False
        self._condition = threading.Condition()

    @Slot()
    def run(self) -> None:

        self.status_changed.emit(
            "Simulación iniciada."
        )

        try:

            attempt = 0

            for username in self.users:

                for password in self.passwords:

                    with self._condition:

                        while (
                            self._paused
                            and not self._stop_requested
                        ):
                            self._condition.wait()

                        if self._stop_requested:
                            self.status_changed.emit(
                                "Simulación detenida."
                            )
                            return

                    attempt += 1

                    if self.service in ("ssh", "telnet", "ftp"):

                        engine = get_engine(
                            self.service
                        )

                        result = engine.authenticate(
                            host=self.host,
                            port=self.port,
                            username=username,
                            password=password,
                            timeout=self.timeout,
                        )

                    else:

                        result = AuthenticationResult(
                            service=self.service,
                            host=self.host,
                            port=self.port,
                            username=username,
                            password=password,
                            status=AuthenticationStatus.ERROR,
                            message="Motor no implementado para este servicio.",
                        )

                    self.result_ready.emit(
                        result
                    )

                    if (
                        result.status == AuthenticationStatus.VALID
                        and self.stop_on_success
                    ):
                        self.status_changed.emit(
                            "Simulación detenida al encontrar "
                            "una credencial válida simulada."
                        )
                        return

                    if self.delay > 0:
                        time.sleep(
                            self.delay
                        )

        finally:
            self.finished.emit()

    def pause(self) -> None:

        with self._condition:
            self._paused = True

    def resume(self) -> None:

        with self._condition:
            self._paused = False
            self._condition.notify_all()

    def stop(self) -> None:

        with self._condition:
            self._stop_requested = True
            self._paused = False
            self._condition.notify_all()


class BruteLabWindow(QMainWindow):

    def __init__(self) -> None:
        super().__init__()

        self.worker_thread = None
        self.worker = None

        self.setWindowTitle(
            f"RSC Ares {__version__}"
        )

        self.logo_path = (
            Path(__file__).resolve().parents[1]
            / "assets"
            / "rsc-ares.png"
        )

        if self.logo_path.exists():
            self.setWindowIcon(
                QIcon(str(self.logo_path))
            )

        self.resize(
            1180,
            780,
        )

        self.setMinimumSize(
            850,
            600,
        )

        self.service_option_widgets: dict[
            str,
            QWidget,
        ] = {}

        self._build_ui()
        self._apply_styles()
        self._load_services()

    # =========================================================
    # UI
    # =========================================================

    def _build_ui(self) -> None:

        central = QWidget()

        self.setCentralWidget(
            central
        )

        outer_layout = QVBoxLayout(
            central
        )

        outer_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        outer_layout.setSpacing(
            0
        )

        self.scroll_area = QScrollArea()

        self.scroll_area.setWidgetResizable(
            True
        )

        self.scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        self.scroll_area.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        self.scroll_area.setFrameShape(
            QFrame.Shape.NoFrame
        )

        scroll_content = QWidget()

        scroll_content.setObjectName(
            "scrollContent"
        )

        self.scroll_area.setWidget(
            scroll_content
        )

        outer_layout.addWidget(
            self.scroll_area,
            1,
        )

        root = QVBoxLayout(
            scroll_content
        )

        root.setContentsMargins(
            24,
            20,
            24,
            24,
        )

        root.setSpacing(
            16
        )

        # -----------------------------------------------------
        # HEADER
        # -----------------------------------------------------


        # RSC Ares - Header artwork
        ares_logo = QLabel()
        ares_logo.setObjectName("aresLogo")
        ares_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)

        pixmap = QPixmap(str(self.logo_path))

        if not pixmap.isNull():
            ares_logo.setPixmap(
                pixmap.scaled(
                    320,
                    165,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
            )


        title = QLabel(
            "RSC Ares"
        )

        title.setObjectName(
            "mainTitle"
        )

        subtitle = QLabel(
            "Multi-Protocol Brute Force Laboratory"
        )

        subtitle.setObjectName(
            "subtitle"
        )

        warning = QLabel(
            "Uso exclusivo en sistemas propios, "
            "laboratorios y objetivos autorizados."
        )

        warning.setObjectName(
            "warningLabel"
        )

        header_layout = QHBoxLayout()
        header_layout.setSpacing(20)

        header_text = QVBoxLayout()
        header_text.setSpacing(6)

        header_text.addStretch()
        header_text.addWidget(title)
        header_text.addWidget(subtitle)
        header_text.addStretch()

        header_layout.addLayout(header_text, 1)

        header_layout.addWidget(
            ares_logo,
            0,
            Qt.AlignmentFlag.AlignVCenter
        )

        header_layout.addStretch(1)

        root.addLayout(header_layout)

        warning.hide()

        # -----------------------------------------------------
        # MAIN GRID
        # -----------------------------------------------------

        grid = QGridLayout()

        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 3)


        grid.setHorizontalSpacing(
            16
        )

        grid.setVerticalSpacing(
            16
        )

        root.addLayout(
            grid
        )

        # -----------------------------------------------------
        # SERVICE
        # -----------------------------------------------------

        service_box = QGroupBox(
            "Servicio"
        )

        service_layout = QFormLayout(
            service_box
        )

        self.service_combo = QComboBox()

        self.service_combo.currentIndexChanged.connect(
            self._service_changed
        )

        self.service_description = QLabel()

        self.service_description.setWordWrap(
            True
        )

        self.service_description.setObjectName(
            "mutedLabel"
        )

        service_layout.addRow(
            "Protocolo:",
            self.service_combo,
        )

        service_layout.addRow(
            "Descripción:",
            self.service_description,
        )

        grid.addWidget(
            service_box,
            0,
            0,
        )

        # -----------------------------------------------------
        # TARGET
        # -----------------------------------------------------

        target_box = QGroupBox(
            "Objetivo"
        )

        target_layout = QFormLayout(
            target_box
        )

        self.host_edit = QLineEdit(
            "127.0.0.1"
        )

        self.host_edit.setPlaceholderText(
            "IP o nombre del objetivo"
        )

        self.port_spin = QSpinBox()

        self.port_spin.setRange(
            1,
            65535,
        )

        target_layout.addRow(
            "Host:",
            self.host_edit,
        )

        target_layout.addRow(
            "Puerto:",
            self.port_spin,
        )

        grid.addWidget(
            target_box,
            0,
            1,
        )

        # -----------------------------------------------------
        # CREDENTIALS
        # -----------------------------------------------------

        credentials_box = QGroupBox(
            "Credenciales"
        )

        credentials_layout = QGridLayout(
            credentials_box
        )

        self.user_edit = QLineEdit()

        self.user_edit.setPlaceholderText(
            "Usuario individual opcional"
        )

        self.user_edit.textChanged.connect(
            self._refresh_estimate
        )

        self.users_file_edit = QLineEdit()

        self.users_file_edit.setReadOnly(
            True
        )

        self.users_button = QPushButton(
            "Seleccionar..."
        )

        self.users_button.clicked.connect(
            self._select_users_file
        )

        self.service_combo.currentIndexChanged.connect(
            self._update_user_fields
        )

        self.password_edit = QLineEdit()

        self.password_edit.setPlaceholderText(
            "Contraseña individual opcional"
        )

        self.password_edit.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        self.password_edit.textChanged.connect(
            self._refresh_estimate
        )

        self.passwords_file_edit = QLineEdit()

        self.passwords_file_edit.setReadOnly(
            True
        )

        self.passwords_button = QPushButton(
            "Seleccionar..."
        )

        self.passwords_button.clicked.connect(
            self._select_passwords_file
        )

        credentials_layout.addWidget(
            QLabel("Usuario manual:"),
            0,
            0,
        )

        credentials_layout.addWidget(
            self.user_edit,
            0,
            1,
            1,
            2,
        )

        credentials_layout.addWidget(
            QLabel("Lista de usuarios:"),
            1,
            0,
        )

        credentials_layout.addWidget(
            self.users_file_edit,
            1,
            1,
        )

        credentials_layout.addWidget(
            self.users_button,
            1,
            2,
        )

        credentials_layout.addWidget(
            QLabel("Contraseña manual:"),
            2,
            0,
        )

        credentials_layout.addWidget(
            self.password_edit,
            2,
            1,
            1,
            2,
        )

        credentials_layout.addWidget(
            QLabel("Lista de contraseñas:"),
            3,
            0,
        )

        credentials_layout.addWidget(
            self.passwords_file_edit,
            3,
            1,
        )

        credentials_layout.addWidget(
            self.passwords_button,
            3,
            2,
        )

        grid.addWidget(
            credentials_box,
            1,
            0,
            1,
            2,
        )

        # -----------------------------------------------------
        # SERVICE OPTIONS
        # -----------------------------------------------------

        self.options_box = QGroupBox(
            "Opciones específicas del servicio"
        )
        self.options_box.hide()

        self.options_layout = QFormLayout(
            self.options_box
        )

        grid.addWidget(
            self.options_box,
            2,
            0,
        )

        # -----------------------------------------------------
        # EXECUTION
        # -----------------------------------------------------

        execution_box = QGroupBox(
            "Ejecución"
        )

        execution_box.hide()

        execution_box.hide()

        execution_layout = QFormLayout(
            execution_box
        )

        self.timeout_spin = QDoubleSpinBox()

        self.timeout_spin.setRange(
            0.1,
            120.0,
        )

        self.timeout_spin.setDecimals(
            1
        )

        self.timeout_spin.setSingleStep(
            0.5
        )

        self.timeout_spin.setValue(
            2.0
        )

        self.timeout_spin.setSuffix(
            " s"
        )

        self.delay_spin = QDoubleSpinBox()

        self.delay_spin.setRange(
            0.0,
            60.0,
        )

        self.delay_spin.setDecimals(
            2
        )

        self.delay_spin.setSingleStep(
            0.1
        )

        self.delay_spin.setValue(
            0.0
        )

        self.delay_spin.setSuffix(
            " s"
        )

        self.workers_spin = QSpinBox()

        self.workers_spin.setRange(
            1,
            10,
        )

        self.workers_spin.setValue(
            1
        )

        self.stop_success_check = QCheckBox(
            "Detener al encontrar una credencial válida"
        )

        self.stop_success_check.setChecked(
            True
        )

        execution_layout.addRow(
            "Timeout:",
            self.timeout_spin,
        )

        execution_layout.addRow(
            "Pausa:",
            self.delay_spin,
        )

        execution_layout.addRow(
            "",
            self.stop_success_check,
        )

        grid.addWidget(
            execution_box,
            2,
            1,
        )

        # -----------------------------------------------------
        # ESTIMATE
        # -----------------------------------------------------

        estimate_box = QGroupBox(
            "Estimación"
        )

        estimate_layout = QHBoxLayout(
            estimate_box
        )

        self.users_count_label = QLabel(
            "Usuarios: 0"
        )

        self.passwords_count_label = QLabel(
            "Contraseñas: 0"
        )

        self.combinations_label = QLabel(
            "Combinaciones: 0"
        )

        self.combinations_label.setObjectName(
            "combinationLabel"
        )

        estimate_layout.addWidget(
            self.users_count_label
        )

        estimate_layout.addWidget(
            self._separator()
        )

        estimate_layout.addWidget(
            self.passwords_count_label
        )

        estimate_layout.addWidget(
            self._separator()
        )

        estimate_layout.addWidget(
            self.combinations_label
        )

        estimate_layout.addStretch()

        root.addWidget(
            estimate_box
        )

        # -----------------------------------------------------
        # PROGRESS
        # -----------------------------------------------------

        progress_box = QGroupBox(
            "Progreso"
        )

        progress_layout = QVBoxLayout(
            progress_box
        )

        progress_info = QHBoxLayout()

        self.progress_count_label = QLabel(
            "Progreso: 0 / 0"
        )

        self.progress_percent_label = QLabel(
            "0%"
        )

        progress_info.addWidget(
            self.progress_count_label
        )

        progress_info.addStretch()

        progress_info.addWidget(
            self.progress_percent_label
        )

        self.progress_bar = QProgressBar()

        self.progress_bar.setRange(
            0,
            100,
        )

        self.progress_bar.setValue(
            0
        )

        self.progress_bar.setTextVisible(
            False
        )

        self.progress_total = 0

        progress_layout.addLayout(
            progress_info
        )

        progress_layout.addWidget(
            self.progress_bar
        )

        root.addWidget(
            progress_box
        )

        # -----------------------------------------------------
        # ACTIONS
        # -----------------------------------------------------

        actions = QHBoxLayout()

        self.validate_button = QPushButton(
            "Validar configuración"
        )

        self.validate_button.setObjectName(
            "primaryButton"
        )

        self.validate_button.clicked.connect(
            self._validate_configuration
        )

        self.start_button = QPushButton(
            "Iniciar prueba"
        )

        self.start_button.setEnabled(
            False
        )

        self.start_button.clicked.connect(
            self._start_test
        )

        self.pause_button = QPushButton(
            "Pausar"
        )

        self.pause_button.setEnabled(
            False
        )

        self.pause_button.clicked.connect(
            self._toggle_pause
        )

        self.stop_button = QPushButton(
            "Detener"
        )

        self.stop_button.setEnabled(
            False
        )

        self.stop_button.clicked.connect(
            self._stop_test
        )

        actions.addWidget(
            self.validate_button
        )

        actions.addWidget(
            self.start_button
        )

        actions.addWidget(
            self.pause_button
        )
        actions.addWidget(
            self.stop_button
        )

        self.clear_button = QPushButton("Limpiar")

        self.clear_button.clicked.connect(self._clear_results)

        actions.addWidget(self.clear_button)

        actions.addStretch()

        root.addLayout(
            actions
        )

        # -----------------------------------------------------
        # RESULTS
        # -----------------------------------------------------

        results_box = QGroupBox(
            "Resultados"
        )

        results_layout = QVBoxLayout(
            results_box
        )

        counters_layout = QHBoxLayout()

        self.attempts_label = QLabel(
            "Intentos: 0"
        )

        self.valid_label = QLabel(
            "Válidas: 0"
        )

        self.invalid_label = QLabel(
            "Inválidas: 0"
        )

        self.errors_label = QLabel(
            "Errores: 0"
        )

        self.result_attempts = 0
        self.result_valid = 0
        self.result_invalid = 0
        self.result_errors = 0

        counters_layout.addWidget(
            self.attempts_label
        )

        counters_layout.addWidget(
            self._separator()
        )

        counters_layout.addWidget(
            self.valid_label
        )

        counters_layout.addWidget(
            self._separator()
        )

        counters_layout.addWidget(
            self.invalid_label
        )

        counters_layout.addWidget(
            self._separator()
        )

        counters_layout.addWidget(
            self.errors_label
        )

        counters_layout.addStretch()

        results_layout.addLayout(
            counters_layout
        )

        self.results_table = QTableWidget(
            0,
            4,
        )

        self.results_table.setHorizontalHeaderLabels(
            [
                "Usuario",
                "Contraseña",
                "Estado",
                "Detalle",
            ]
        )

        self.results_table.hide()
        self.results_table.setAlternatingRowColors(
            True
        )

        self.results_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        self.results_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        self.results_table.horizontalHeader().setStretchLastSection(
            True
        )

        results_layout.addWidget(
            self.results_table
        )

        valid_title = QLabel(
            "Credenciales válidas encontradas"
        )

        valid_title.setObjectName(
            "validCredentialsTitle"
        )

        results_layout.addWidget(
            valid_title
        )

        self.valid_credentials_table = QTableWidget(
            0,
            3,
        )
        self.valid_credentials_table.setVisible(self.valid_credentials_table.rowCount() > 0)

        self.valid_credentials_table.setHorizontalHeaderLabels(
            [
                "Usuario",
                "Contraseña",
                "Servicio",
            ]
        )

        self.valid_credentials_table.setAlternatingRowColors(
            True
        )

        self.valid_credentials_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        self.valid_credentials_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        self.valid_credentials_table.horizontalHeader().setStretchLastSection(
            True
        )

        results_layout.addWidget(
            self.valid_credentials_table
        )

        root.addWidget(
            results_box,
            1,
        )

        # -----------------------------------------------------
        # FOOTER AL FINAL DEL SCROLL
        # -----------------------------------------------------

        footer = QFrame()

        footer.setObjectName(
            "footer"
        )

        footer_layout = QVBoxLayout(
            footer
        )

        footer_layout.setContentsMargins(
            20,
            16,
            20,
            16,
        )

        footer_layout.setSpacing(
            2
        )

        footer_title = QLabel(
            "RSC Ares"
        )

        footer_title.setObjectName(
            "footerTitle"
        )

        footer_title.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        footer_developer = QLabel(
            "Desarrollado por Eddy Infante M"
        )

        footer_developer.setObjectName(
            "footerText"
        )

        footer_developer.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        footer_rsc = QLabel(
            "© 2026 RSC • Routing • Switching • Cyber"
        )

        footer_rsc.setObjectName(
            "footerText"
        )

        footer_rsc.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        footer_notice = QLabel(
            "Herramienta educativa para entornos "
            "controlados y autorizados."
        )

        footer_notice.setObjectName(
            "footerNotice"
        )

        footer_notice.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        footer_layout.addWidget(
            footer_title
        )

        footer_layout.addWidget(
            footer_developer
        )

        footer_layout.addWidget(
            footer_rsc
        )

        footer_layout.addWidget(
            footer_notice
        )

        central = self.centralWidget()

        container = QWidget()
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(0)

        central = self.takeCentralWidget()

        container_layout.addWidget(central, 1)
        container_layout.addWidget(footer, 0)

        self.setCentralWidget(container)

        # -----------------------------------------------------
        # STATUS
        # -----------------------------------------------------

        self.statusBar().showMessage(
            "Listo - ningún motor de autenticación activo."
        )

    # =========================================================
    # HELPERS
    # =========================================================

    @staticmethod
    def _separator() -> QFrame:

        separator = QFrame()

        separator.setFrameShape(
            QFrame.Shape.VLine
        )

        separator.setFrameShadow(
            QFrame.Shadow.Sunken
        )

        return separator

    def _load_services(self) -> None:

        self.service_combo.blockSignals(
            True
        )

        self.service_combo.clear()

        for key, service in SERVICES.items():

            if key not in ("ssh", "telnet", "ftp"):
                continue

            self.service_combo.addItem(
                service.name,
                key,
            )

        self.service_combo.blockSignals(
            False
        )

        if self.service_combo.count():

            self.service_combo.setCurrentIndex(
                0
            )

            self._service_changed(
                0
            )

    def _current_service(
        self,
    ) -> ServiceDefinition:

        key = self.service_combo.currentData()

        return get_service(
            key
        )

    # =========================================================
    # SERVICE DYNAMIC OPTIONS
    # =========================================================

    def _service_changed(
        self,
        _index: int,
    ) -> None:

        if self.service_combo.count() == 0:
            return

        service = self._current_service()

        self.port_spin.setValue(
            service.default_port
        )

        self.service_description.setText(
            service.description
        )

        self._clear_service_options()

        for key, value in service.options.items():

            if key == "timeout":

                self.timeout_spin.setValue(
                    float(value)
                )

                continue

            widget = self._create_option_widget(
                key,
                value,
            )

            self.service_option_widgets[
                key
            ] = widget

            self.options_layout.addRow(
                self._option_label(
                    key
                ),
                widget,
            )

        self.statusBar().showMessage(
            f"Servicio seleccionado: "
            f"{service.name}"
        )

    def _clear_service_options(
        self,
    ) -> None:

        while self.options_layout.rowCount():

            self.options_layout.removeRow(
                0
            )

        self.service_option_widgets.clear()

    def _create_option_widget(
        self,
        key: str,
        value: object,
    ) -> QWidget:

        if isinstance(
            value,
            bool,
        ):

            widget = QCheckBox()

            widget.setChecked(
                value
            )

            return widget

        if key == "method":

            widget = QComboBox()

            widget.addItems(
                [
                    "POST",
                    "GET",
                ]
            )

            index = widget.findText(
                str(value)
            )

            if index >= 0:
                widget.setCurrentIndex(
                    index
                )

            return widget

        if key == "scheme":

            widget = QComboBox()

            if str(value).lower() == "ldap":

                widget.addItems(
                    [
                        "ldap",
                        "ldaps",
                    ]
                )

            else:

                widget.addItems(
                    [
                        "http",
                        "https",
                    ]
                )

            index = widget.findText(
                str(value)
            )

            if index >= 0:
                widget.setCurrentIndex(
                    index
                )

            return widget

        widget = QLineEdit(
            str(value)
        )

        return widget

    @staticmethod
    def _option_label(
        key: str,
    ) -> str:

        labels = {
            "scheme": "Esquema:",
            "path": "Ruta:",
            "method": "Método:",
            "username_field": "Campo usuario:",
            "password_field": "Campo contraseña:",
            "passive": "Modo pasivo:",
            "database": "Base de datos:",
            "dn_template": "Plantilla DN:",
        }

        return labels.get(
            key,
            f"{key}:",
        )

    # =========================================================
    # FILES
    # =========================================================

    def _select_users_file(
        self,
    ) -> None:

        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar lista de usuarios",
            str(
                Path.home()
            ),
            "Archivos de texto (*.txt *.lst *.dic);;Todos los archivos (*)",
        )

        if filename:

            self.users_file_edit.setText(
                filename
            )

            self._refresh_estimate()

    def _select_passwords_file(
        self,
    ) -> None:

        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar lista de contraseñas",
            str(
                Path.home()
            ),
            "Archivos de texto (*.txt *.lst *.dic);;Todos los archivos (*)",
        )

        if filename:

            self.passwords_file_edit.setText(
                filename
            )

            self._refresh_estimate()

    # =========================================================
    # ESTIMATION
    # =========================================================

    def _update_user_fields(
        self,
        *_args,
    ) -> None:

        if self.service_combo.count() == 0:
            return

        telnet = False

        for widget in (
            self.user_edit,
            self.users_file_edit,
            self.users_button,
        ):
            widget.setEnabled(
                not telnet
            )

        if telnet:
            self.user_edit.clear()
            self.users_file_edit.clear()
            self.user_edit.setPlaceholderText(
                "No aplica en Telnet (solo contraseña)"
            )
        else:
            self.user_edit.setPlaceholderText(
                "Usuario individual opcional"
            )

    def _credential_values(
        self,
    ) -> tuple[
        list[str],
        list[str],
    ]:

        if self._current_service().key == "telnet" and not self.user_edit.text().strip() and not self.users_file_edit.text().strip():
            users = [""]
        else:
            users = build_values(
                self.user_edit.text().strip()
            or None,
            self.users_file_edit.text().strip()
            or None,
        )

        passwords = build_values(
            self.password_edit.text()
            or None,
            self.passwords_file_edit.text().strip()
            or None,
        )

        return (
            users,
            passwords,
        )

    def _refresh_estimate(
        self,
    ) -> None:

        try:

            users, passwords = (
                self._credential_values()
            )

        except Exception:

            self.users_count_label.setText(
                "Usuarios: error"
            )

            self.passwords_count_label.setText(
                "Contraseñas: error"
            )

            self.combinations_label.setText(
                "Combinaciones: error"
            )

            return

        combinations = credential_count(
            users,
            passwords,
        )

        self.users_count_label.setText(
            f"Usuarios: {len(users):,}"
        )

        self.passwords_count_label.setText(
            f"Contraseñas: {len(passwords):,}"
        )

        self.combinations_label.setText(
            f"Combinaciones: "
            f"{combinations:,}"
        )

    # =========================================================
    # VALIDATION
    # =========================================================

    def _validate_configuration(
        self,
    ) -> None:

        host = self.host_edit.text().strip()

        if not host:

            QMessageBox.warning(
                self,
                "RSC Ares",
                "Debe especificar un objetivo.",
            )

            return

        try:

            users, passwords = (
                self._credential_values()
            )

        except Exception as exc:

            QMessageBox.critical(
                self,
                "RSC Ares",
                str(exc),
            )

            return

        if not users:

            QMessageBox.warning(
                self,
                "RSC Ares",
                "Debe indicar al menos un usuario "
                "o seleccionar una lista de usuarios.",
            )

            return

        if not passwords:

            QMessageBox.warning(
                self,
                "RSC Ares",
                "Debe indicar al menos una contraseña "
                "o seleccionar una lista de contraseñas.",
            )

            return

        service = self._current_service()

        combinations = credential_count(
            users,
            passwords,
        )

        self._set_progress_total(
            combinations
        )

        QMessageBox.information(
            self,
            "Configuración válida",
            (
                "La configuración es válida.\n\n"
                f"Servicio: {service.name}\n"
                f"Objetivo: {host}:"
                f"{self.port_spin.value()}\n"
                f"Usuarios: {len(users)}\n"
                f"Contraseñas: {len(passwords)}\n"
                f"Combinaciones: {combinations}\n\n"
                "Listo para iniciar la prueba."
            ),
        )

        self.start_button.setEnabled(
            True
        )

        self.statusBar().showMessage(
            "Configuración validada correctamente."
        )

    # =========================================================
    # EXECUTION STATE
    # =========================================================

    def _start_test(
        self,
    ) -> None:

        try:
            users, passwords = (
                self._credential_values()
            )

        except Exception as exc:
            QMessageBox.critical(
                self,
                "RSC Ares",
                str(exc),
            )
            return

        if not users or not passwords:
            return

        service = self._current_service()

        self._clear_results()

        self._set_progress_total(
            credential_count(
                users,
                passwords,
            )
        )

        self.validate_button.setEnabled(
            False
        )

        self.start_button.setEnabled(
            False
        )

        self.pause_button.setEnabled(
            True
        )

        self.stop_button.setEnabled(
            True
        )

        self.pause_button.setText(
            "Pausar"
        )

        self.worker_thread = QThread(
            self
        )

        self.worker = SimulationWorker(
            service=self.service_combo.currentData(),
            host=self.host_edit.text().strip(),
            port=self.port_spin.value(),
            users=users,
            passwords=passwords,
            delay=self.delay_spin.value(),
            timeout=self.timeout_spin.value(),
            stop_on_success=self.stop_success_check.isChecked(),
        )

        self.worker.moveToThread(
            self.worker_thread
        )

        self.worker_thread.started.connect(
            self.worker.run
        )

        self.worker.result_ready.connect(
            self._add_result
        )

        self.worker.status_changed.connect(
            self.statusBar().showMessage
        )

        self.worker.finished.connect(
            self._execution_finished
        )

        self.worker.finished.connect(
            self.worker_thread.quit
        )

        self.worker.finished.connect(
            self.worker.deleteLater
        )

        self.worker_thread.finished.connect(
            self._thread_finished
        )

        self.worker_thread.start()

        self.statusBar().showMessage(
            "Prueba iniciada en segundo plano."
        )

    def _toggle_pause(
        self,
    ) -> None:

        if self.worker is None:
            return

        if self.pause_button.text() == "Pausar":

            self.worker.pause()

            self.pause_button.setText(
                "Continuar"
            )

            self.statusBar().showMessage(
                "Simulación pausada."
            )

        else:

            self.worker.resume()

            self.pause_button.setText(
                "Pausar"
            )

            self.statusBar().showMessage(
                "Simulación reanudada."
            )

    def _stop_test(
        self,
    ) -> None:

        if self.worker is not None:
            self.worker.stop()

        self.stop_button.setEnabled(
            False
        )

        self.pause_button.setEnabled(
            False
        )

        self.statusBar().showMessage(
            "Solicitando detención..."
        )

    @Slot()
    def _execution_finished(
        self,
    ) -> None:

        self.validate_button.setEnabled(
            True
        )

        self.start_button.setEnabled(
            True
        )

        self.pause_button.setEnabled(
            False
        )

        self.stop_button.setEnabled(
            False
        )

        self.pause_button.setText(
            "Pausar"
        )

        self.statusBar().showMessage(
            "Simulación finalizada."
        )

    @Slot()
    def _thread_finished(
        self,
    ) -> None:

        thread = self.worker_thread

        self.worker = None
        self.worker_thread = None

        if thread is not None:
            thread.deleteLater()

    # =========================================================
    # RESULTS
    # =========================================================

    def _add_result(
        self,
        result: AuthenticationResult,
    ) -> None:

        row = self.results_table.rowCount()

        self.results_table.insertRow(
            row
        )

        status_text = {
            AuthenticationStatus.VALID:
                "VÁLIDA",

            AuthenticationStatus.INVALID:
                "INVÁLIDA",

            AuthenticationStatus.TIMEOUT:
                "TIMEOUT",

            AuthenticationStatus.CONNECTION_REFUSED:
                "CONEXIÓN RECHAZADA",

            AuthenticationStatus.SERVICE_UNAVAILABLE:
                "SERVICIO NO DISPONIBLE",

            AuthenticationStatus.BLOCKED:
                "BLOQUEADO / RATE LIMIT",

            AuthenticationStatus.PROTOCOL_ERROR:
                "ERROR DE PROTOCOLO",

            AuthenticationStatus.CANCELLED:
                "CANCELADA",

            AuthenticationStatus.ERROR:
                "ERROR",
        }.get(
            result.status,
            str(result.status),
        )

        values = [
            result.username,
            result.password,
            status_text,
            result.message,
        ]

        for column, value in enumerate(values):

            self.results_table.setItem(
                row,
                column,
                QTableWidgetItem(
                    str(value)
                ),
            )

        self.result_attempts += 1

        if result.status == AuthenticationStatus.PROTOCOL_ERROR and "pide usuario" in result.message:
            QMessageBox.warning(self, "Falta usuario", result.message)
        if result.status == AuthenticationStatus.VALID:
            QMessageBox.information(
                self,
                "Credencial válida",
                f"Usuario: {result.username}\n"
                f"Contraseña: {result.password}",
            )

            self.result_valid += 1

            valid_row = (
                self.valid_credentials_table.rowCount()
            )

            self.valid_credentials_table.insertRow(
                valid_row
            )

            valid_values = [
                result.username,
                result.password,
                result.service.upper(),
            ]

            for column, value in enumerate(
                valid_values
            ):

                self.valid_credentials_table.setItem(
                    valid_row,
                    column,
                    QTableWidgetItem(
                        str(value)
                    ),
                )

        elif result.status == AuthenticationStatus.INVALID:

            self.result_invalid += 1

        elif result.status != AuthenticationStatus.CANCELLED:

            self.result_errors += 1

        self._refresh_result_counters()

        self._refresh_progress()

        self.results_table.scrollToBottom()

    def _refresh_result_counters(
        self,
    ) -> None:

        self.attempts_label.setText(
            f"Contraseñas probadas: {self.result_attempts:,}"
        )

        self.valid_label.setText(
            f"Válidas: {self.result_valid:,}"
        )

        self.invalid_label.setText(
            f"Inválidas: {self.result_invalid:,}"
        )

        self.errors_label.setText(
            f"Errores: {self.result_errors:,}"
        )
        self.invalid_label.hide()
        self.errors_label.hide()
        self.valid_credentials_table.setVisible(self.valid_credentials_table.rowCount() > 0)

    def _clear_results(
        self,
    ) -> None:

        self.user_edit.clear()
        self.password_edit.clear()
        self.users_file_edit.clear()
        self.passwords_file_edit.clear()

        self.results_table.setRowCount(
            0
        )

        self.valid_credentials_table.setRowCount(
            0
        )

        self.result_attempts = 0
        self.result_valid = 0
        self.result_invalid = 0
        self.result_errors = 0

        self._refresh_result_counters()

        self._refresh_progress()

    # =========================================================
    # PROGRESS
    # =========================================================

    def _set_progress_total(
        self,
        total: int,
    ) -> None:

        self.progress_total = max(
            0,
            int(total),
        )

        self.progress_bar.setValue(
            0
        )

        self._refresh_progress()

    def _refresh_progress(
        self,
    ) -> None:

        current = self.result_attempts
        total = self.progress_total

        if total > 0:

            percent = min(
                100,
                int(
                    (current / total) * 100
                ),
            )

        else:

            percent = 0

        self.progress_count_label.setText(
            f"Progreso: {current:,} / {total:,}"
        )

        self.progress_percent_label.setText(
            f"{percent}%"
        )

        self.progress_bar.setValue(
            percent
        )

    # =========================================================
    # STYLE
    # =========================================================

    def _apply_styles(
        self,
    ) -> None:

        self.setStyleSheet(
            """
            QMainWindow {
                background-color: #090709;
            }

            QScrollArea {
                border: 0;
                background-color: #090709;
            }

            QWidget#scrollContent {
                background-color: #090709;
            }

            QFrame#footer {
                background-color: #171014;
                border-top: 1px solid #40262b;
            }

            QLabel#footerTitle {
                color: #c49a65;
                font-size: 12px;
                font-weight: bold;
            }

            QLabel#footerText {
                color: #9fc2df;
                font-size: 11px;
            }

            QLabel#footerNotice {
                color: #8fb5d1;
                font-size: 11px;
            }

            QScrollBar:vertical {
                background: #0d090b;
                width: 14px;
                margin: 0;
            }

            QScrollBar::handle:vertical {
                background: #573038;
                min-height: 35px;
                border-radius: 6px;
            }

            QScrollBar::handle:vertical:hover {
                background: #ff4545;
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0;
            }

            QWidget {
                color: #e8edf2;
                font-size: 13px;
            }

            QLabel#mainTitle {
                color: #ff4545;
                font-size: 28px;
                font-weight: bold;
            }

            QLabel#subtitle {
                color: #aebbc7;
                font-size: 15px;
            }

            QLabel#warningLabel {
                color: #f0bd55;
                padding-bottom: 4px;
            }

            QLabel#mutedLabel {
                color: #94a3af;
            }

            QLabel#combinationLabel {
                color: #55d98b;
                font-weight: bold;
            }

            QGroupBox {
                background-color: #171014;
                border: 1px solid #40262b;
                border-radius: 8px;
                margin-top: 12px;
                padding: 12px;
                font-weight: bold;
            }

            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 5px;
                color: #ff4545;
            }

            QLineEdit,
            QComboBox,
            QSpinBox,
            QDoubleSpinBox {
                background-color: #0d090b;
                border: 1px solid #573038;
                border-radius: 5px;
                padding: 7px;
                min-height: 20px;
            }

            QLineEdit:focus,
            QComboBox:focus,
            QSpinBox:focus,
            QDoubleSpinBox:focus {
                border: 1px solid #ff4545;
            }



            QComboBox {
                combobox-popup: 0;
            }

            QComboBoxPrivateContainer {
                background-color: #171014;
                border: 1px solid #573038;
                padding: 0px;
                margin: 0px;
            }

            QComboBox QAbstractItemView {
                background-color: #171014;
                color: #e8edf2;
                border: 1px solid #573038;
                selection-background-color: #a51e26;
                selection-color: #ffffff;
                outline: 0;
            }

            QComboBox QAbstractItemView::item {
                background-color: #171014;
                color: #e8edf2;
                min-height: 28px;
                padding: 5px;
            }

            QComboBox QAbstractItemView::item:selected {
                background-color: #a51e26;
                color: #ffffff;
            }

            QPushButton {
                background-color: #29171c;
                border: 1px solid #69343b;
                border-radius: 6px;
                padding: 8px 14px;
            }

            QPushButton:hover {
                border-color: #ff4545;
                background-color: #402027;
            }

            QPushButton:disabled {
                color: #58636c;
                border-color: #28323a;
                background-color: #0b1015;
            }

            QPushButton#primaryButton {
                background-color: #a51e26;
                border-color: #ff4545;
                color: white;
                font-weight: bold;
            }

            QPushButton#primaryButton:hover {
                background-color: #c62828;
            }

            QTableWidget {
                background-color: #0d090b;
                alternate-background-color: #171014;
                border: 1px solid #40262b;
                gridline-color: #40262b;
            }

            QHeaderView::section {
                background-color: #29171c;
                color: #bcd0df;
                padding: 7px;
                border: 0;
                border-right: 1px solid #40262b;
            }

            QStatusBar {
                background-color: #090709;
                color: #8fa3b3;
            }
            """
        )


def main() -> None:

    app = QApplication(
        sys.argv
    )

    app.setApplicationName(
        "RSC Ares"
    )

    window = BruteLabWindow()

    window.show()

    screen = window.screen()

    if screen is not None:
        available = screen.availableGeometry()
        frame = window.frameGeometry()
        frame.moveCenter(
            available.center()
        )
        window.move(
            frame.topLeft()
        )

    sys.exit(
        app.exec()
    )


if __name__ == "__main__":
    main()
