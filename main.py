import sys
import serial
import threading
import serial.tools.list_ports
from PyQt5.QtGui import QFont, QColor
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QPushButton, QVBoxLayout,
    QHBoxLayout, QCheckBox, QTextEdit, QGroupBox, QFrame,QGraphicsDropShadowEffect # thêm QGroupBox vào đây
)
from PyQt5.QtCore import pyqtSignal, QObject, Qt

class ComSelectWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Chọn cổng COM")
        self.setMinimumWidth(350)
        self.setMinimumHeight(120)
        layout = QHBoxLayout()
        lbl = QLabel("COM Port:")
        lbl.setFont(QFont("Segoe UI", 12, QFont.Bold))

        from PyQt5.QtWidgets import QComboBox
        self.combo_com = QComboBox()
        ports = [port.device for port in serial.tools.list_ports.comports()]
        self.combo_com.addItems(ports)
        self.combo_com.setFont(QFont("Segoe UI", 12))
        self.combo_com.setFixedWidth(160)

        btn_connect = QPushButton("Kết nối")
        btn_connect.setFont(QFont("Segoe UI", 12, QFont.Bold))
        btn_connect.setFixedWidth(120)

        layout.addStretch(1)
        layout.addWidget(lbl)
        layout.addWidget(self.combo_com)
        layout.addWidget(btn_connect)
        layout.addStretch(1)
        self.setLayout(layout)
        btn_connect.clicked.connect(self.try_connect)
        self.uart = None

    def try_connect(self):
        port = self.combo_com.currentText().strip()
        if not port:
            return
        try:
            self.uart = UartWorker(port, 115200)
            self.accepted(port)
        except Exception as e:
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.critical(self, "Lỗi", f"Kết nối thất bại: {e}")

    def accepted(self, port):
        self.hide()
        self.main_win = MainWindow(port, self.uart)
        self.main_win.show()

class SwitchCard(QFrame):
    def __init__(self, title, state=False, color="#27ae60", send_callback=None):
        super().__init__()
        self.color = color
        self.send_callback = send_callback
        self.setMinimumHeight(80)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(12)
        shadow.setOffset(0, 3)
        shadow.setColor(QColor(0, 0, 0, 60))
        self.setGraphicsEffect(shadow)

        layout = QHBoxLayout()
        layout.setContentsMargins(15, 10, 15, 10)

        self.title_label = QLabel(title)
        self.title_label.setFont(QFont("Segoe UI", 10, QFont.Bold))
        self.title_label.setStyleSheet(f"color: {self.color};")
        self.title_label.setAlignment(Qt.AlignVCenter)

        self.btn_switch = QPushButton("OFF")
        self.btn_switch.setCheckable(True)
        self.btn_switch.setChecked(state)
        self.btn_switch.setFixedWidth(80)
        self.btn_switch.setStyleSheet("""
            QPushButton {
                background-color: #e0e0e0;
                border-radius: 14px;
                font-weight: bold;
            }
            QPushButton:checked {
                background-color: #27ae60;
                color: white;
            }
        """)
        self.btn_switch.clicked.connect(self.toggle_state)

        layout.addWidget(self.title_label)
        layout.addWidget(self.btn_switch)
        self.setLayout(layout)

        self.setStyleSheet("""
            QFrame {
                border-radius: 14px;
                background-color: white;
            }
        """)

    def toggle_state(self):
        state = self.btn_switch.isChecked()
        self.btn_switch.setText("ON" if state else "OFF")
        if self.send_callback:
            self.send_callback(state)

    def set_state(self, state):
        self.btn_switch.setChecked(state)
        self.btn_switch.setText("ON" if state else "OFF")

class EditableInfoCard(QFrame):
    def __init__(self, title, value="", color="#3498db", send_callback=None):
        super().__init__()
        self.color = color
        self.send_callback = send_callback
        self.setMinimumHeight(80)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(12)
        shadow.setOffset(0, 3)
        shadow.setColor(QColor(0, 0, 0, 60))
        self.setGraphicsEffect(shadow)

        layout = QHBoxLayout()
        layout.setContentsMargins(15, 10, 15, 10)

        self.title_label = QLabel(title)
        self.title_label.setFont(QFont("Segoe UI", 10, QFont.Bold))
        self.title_label.setStyleSheet(f"color: {self.color};")
        self.title_label.setAlignment(Qt.AlignVCenter)

        self.edit = QLineEdit(str(value))
        self.edit.setFont(QFont("Segoe UI", 14, QFont.Bold))
        self.edit.setFixedWidth(80)
        self.edit.setAlignment(Qt.AlignCenter)

        self.btn_send = QPushButton("Send")
        self.btn_send.setFixedWidth(60)
        if send_callback:
            self.btn_send.clicked.connect(lambda: send_callback(self.edit.text()))

        layout.addWidget(self.title_label)
        layout.addWidget(self.edit)
        layout.addWidget(self.btn_send)
        self.setLayout(layout)

        self.setStyleSheet("""
            QFrame {
                border-radius: 14px;
                background-color: white;
            }
        """)

    def set_value(self, value):
        self.edit.setText(str(value))

class InfoCard(QFrame):
    def __init__(self, title, value="", color="#3498db"):
        super().__init__()
        self.color = color
        self.setMinimumHeight(80)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(12)
        shadow.setOffset(0, 3)
        shadow.setColor(QColor(0, 0, 0, 60))
        self.setGraphicsEffect(shadow)

        layout = QVBoxLayout()
        layout.setContentsMargins(15, 10, 15, 10)

        self.title_label = QLabel(title)
        self.title_label.setFont(QFont("Segoe UI", 10, QFont.Bold))
        self.title_label.setStyleSheet(f"color: {self.color};")
        self.title_label.setAlignment(Qt.AlignCenter)

        self.value_label = QLabel(value)
        self.value_label.setFont(QFont("Segoe UI", 14, QFont.Bold))
        self.value_label.setAlignment(Qt.AlignCenter)

        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)
        self.setLayout(layout)

        self.setStyleSheet("""
            QFrame {
                border-radius: 14px;
                background-color: white;
            }
        """)

    def update_value(self, new_value, color=None):
        self.value_label.setText(str(new_value))
        if color:
            self.title_label.setStyleSheet(f"color: {color};")

    def set_active(self, active=True, highlight_color="#d5f5e3"):
        if active:
            self.setStyleSheet(f"""
                QFrame {{
                    border-radius: 14px;
                    background-color: {highlight_color};
                }}
            """)
        else:
            self.setStyleSheet("""
                QFrame {
                    border-radius: 14px;
                    background-color: #e0e0e0;
                }
            """)
            self.value_label.setText("--")
# ==== UART Worker ====
class UartWorker(QObject):
    received = pyqtSignal(bytes)

    def __init__(self, port="COM4", baudrate=115200):
        super().__init__()
        self.ser = serial.Serial(port, baudrate, timeout=0.1)
        self.running = True
        t = threading.Thread(target=self.read_loop, daemon=True)
        t.start()

    def read_loop(self):
        while self.running:
            if self.ser.in_waiting:
                data = self.ser.read(self.ser.in_waiting)
                self.received.emit(data)

    def send(self, data: bytes):
        self.ser.write(data)


# ==== MAIN GUI ====
class MainWindow(QWidget):
    def __init__(self, com_port, uart):
        super().__init__()
        self.setWindowTitle("Radar Config GUI")
        self.uart = uart
        self.rx_buffer = bytearray()
        layout = QVBoxLayout()
        self.inputs = {}

        # Hiển thị cổng COM ở góc trái bên trên
        hbox_com = QHBoxLayout()
        lbl_com = QLabel(f"COM: {com_port}")
        lbl_com.setFont(QFont("Segoe UI", 9))
        lbl_com.setStyleSheet("color: #888888;")  # màu xám chìm
        hbox_com.addWidget(lbl_com)
        hbox_com.addStretch(1)
        layout.addLayout(hbox_com)

        hbox_radar = QHBoxLayout()
        hbox_radar.addStretch(1)
        self.card_radar = SwitchCard(
            "Radar Sens", False, "#27ae60",
            lambda state: self.send_param("Radar Sens", self.card_radar.btn_switch, 0x10)
        )
        self.card_radar.setFixedWidth(300)  # nhỏ gọn
        hbox_radar.addWidget(self.card_radar)
        hbox_radar.addStretch(1)
        layout.addLayout(hbox_radar)
        self.card_light = EditableInfoCard("Light Thres", "--", "#f1c40f", lambda val: self.send_param("Light Thres", self.card_light.edit, 0x0d))
        self.card_level = EditableInfoCard("Level Dur", "--", "#e67e22", lambda val: self.send_param("Level Dur", self.card_level.edit, 0x0e))
        self.card_max_dis = EditableInfoCard("Max Dis", "--", "#2980b9", lambda val: self.send_param("Max Dis", self.card_max_dis.edit, 0x12))
        self.card_min_dis = EditableInfoCard("Min Dis", "--", "#8e44ad", lambda val: self.send_param("Min Dis", self.card_min_dis.edit, 0x13))
        self.card_sens_motion = EditableInfoCard("Sens Motion", "--", "#16a085", lambda val: self.send_param("Sens Motion", self.card_sens_motion.edit, 0x14))
        self.card_max_breath = EditableInfoCard("Max Breath", "--", "#34495e", lambda val: self.send_param("Max Breath", self.card_max_breath.edit, 0x15))
        self.card_min_breath = EditableInfoCard("Min Breath", "--", "#7f8c8d", lambda val: self.send_param("Min Breath", self.card_min_breath.edit, 0x16))
        self.card_sens_breath = EditableInfoCard("Sens Breath", "--", "#c0392b", lambda val: self.send_param("Sens Breath", self.card_sens_breath.edit, 0x17))

        for card in [self.card_min_dis, self.card_max_dis, self.card_sens_motion,
                            self.card_min_breath, self.card_max_breath, self.card_sens_breath]:
                    card.setMinimumHeight(80)
                    card.setMinimumWidth(180)
        group_params = QGroupBox("Sensor Parameters")
        vbox_params = QVBoxLayout()
        vbox_params.addWidget(self.card_radar)
        hbox_start = QHBoxLayout()
        hbox_start.addWidget(self.card_light)
        hbox_start.addWidget(self.card_level)
        vbox_params.addLayout(hbox_start)
        hbox_dis = QHBoxLayout()
        hbox_dis.addWidget(self.card_min_dis)
        hbox_dis.addWidget(self.card_max_dis)
        hbox_dis.addWidget(self.card_sens_motion)
        vbox_params.addLayout(hbox_dis)
        hbox_breath = QHBoxLayout()
        hbox_breath.addWidget(self.card_min_breath)
        hbox_breath.addWidget(self.card_max_breath)
        hbox_breath.addWidget(self.card_sens_breath)
        vbox_params.addLayout(hbox_breath)
        group_params.setLayout(vbox_params)
        layout.addWidget(group_params)

        # Nút get config
        btn_get = QPushButton("Get Config")
        btn_get.clicked.connect(self.get_config)
        layout.addWidget(btn_get)

        # === Khung hiển thị realtime ===
        group_realtime = QGroupBox("Realtime Sensor Data")
        vbox_realtime = QVBoxLayout()
        self.detect_card = InfoCard("Motion Detect", "No", "#27ae60")
        self.det_res_card = InfoCard("Detection Result", "--", "#e67e22")
        self.distance_card = InfoCard("Distance (mm)", "--", "#2980b9")
        self.angle_card = InfoCard("Angle (°)", "--", "#8e44ad")

        self.detect_card.setMinimumHeight(70)
        self.det_res_card.setMinimumHeight(70)
        self.distance_card.setMinimumHeight(70)
        self.angle_card.setMinimumHeight(70)
        self.detect_card.setMinimumWidth(400)
        self.det_res_card.setMinimumWidth(400)
        self.distance_card.setMinimumWidth(200)
        self.angle_card.setMinimumWidth(200)

        vbox_realtime.addWidget(self.detect_card)
        vbox_realtime.addWidget(self.det_res_card)
        hbox = QHBoxLayout()
        hbox.addWidget(self.distance_card)
        hbox.addWidget(self.angle_card)
        vbox_realtime.addLayout(hbox)
        group_realtime.setLayout(vbox_realtime)
        group_realtime.setMinimumHeight(300)
        group_realtime.setMinimumWidth(520)
        layout.addWidget(group_realtime)

        self.setLayout(layout)
        self.uart.received.connect(self.on_uart_data)

    def hex_msg(self, cmd, value):
        msg = bytearray.fromhex("e8 ff 00 00 00 00 00 00 02 00 e2 11 02 e3 00 45")
        msg.append(cmd)
        msg.extend(value.to_bytes(2, "little"))
        return msg

    def send_param(self, name, widget, cmd):
        if isinstance(widget, QCheckBox):
            val = 1 if widget.isChecked() else 0
        elif isinstance(widget, QPushButton) and widget.isCheckable():
            val = 1 if widget.isChecked() else 0
        else:
            try:
                val = int(widget.text())
            except:
                val = 0

        msg = self.hex_msg(cmd, val)
        self.uart.send(msg)
        print(f"Sent {name}: {msg.hex()}")

    def get_config(self):
        msg = bytearray.fromhex("e8 ff 00 00 00 00 00 00 02 00 e2 11 02 e3 00 45 18 00 00")
        self.uart.send(msg)

    def on_uart_data(self, data: bytes):
        # Nối dữ liệu mới vào buffer
        self.rx_buffer.extend(data)
        print("UART RAW append:", data.hex(" ").upper())

        # Header cố định
        header = b"\x91\x81\x02\x00\x01\x00"

        while True: 
            start = self.rx_buffer.find(header)
            if start == -1:
                # không có header trong buffer
                if len(self.rx_buffer) > 200:  # tránh buffer quá dài
                    self.rx_buffer.clear()
                break
            # Nếu header không nằm ở đầu → cắt bỏ rác
            if start > 0:
                del self.rx_buffer[:start]
            # Bây giờ header ở đầu
            if len(self.rx_buffer) < 10:
                # chưa đủ tối thiểu để đọc opcode
                break

            opcode = self.rx_buffer[6]

            # --- Gói config ---
            if opcode == 0xE3 and self.rx_buffer[7:11] == b"\x11\x02\x45\x18":
                expected_len = 21  # theo mô tả gói config
                if len(self.rx_buffer) < expected_len:
                    break  # chưa đủ, chờ thêm
                pkt = self.rx_buffer[:expected_len]
                self.parse_config(pkt)
                del self.rx_buffer[:expected_len]

            # --- Gói realtime ---
            elif opcode == 0x52:
              subcmd = self.rx_buffer[7:9]

              if subcmd == b"\x05\x00":      # realtime
                  expected_len = 15
                  if len(self.rx_buffer) < expected_len:
                      break
                  pkt = self.rx_buffer[:expected_len]
                  self.parse_realtime(pkt)
                  del self.rx_buffer[:expected_len]

              elif subcmd == b"\x07\x00":    # update light thres
                  expected_len = 11
                  if len(self.rx_buffer) < expected_len:
                      break
                  pkt = self.rx_buffer[:expected_len]
                  self.parse_update_light_thres(pkt)
                  del self.rx_buffer[:expected_len]

              elif subcmd == b"\x08\x00":    # update level dur
                  expected_len = 11
                  if len(self.rx_buffer) < expected_len:
                      break
                  pkt = self.rx_buffer[:expected_len]
                  self.parse_update_level_dur(pkt)
                  del self.rx_buffer[:expected_len]
              elif subcmd == b"\x09\x00":    # update radar sens
                  expected_len = 10
                  if len(self.rx_buffer) < expected_len:
                      break
                  pkt = self.rx_buffer[:expected_len]
                  self.parse_update_radar_sens(pkt)
                  del self.rx_buffer[:expected_len]

              else:
                  # opcode 0x52 nhưng subcmd không khớp → bỏ byte đầu
                  del self.rx_buffer[0]
            else:
                # opcode không khớp → bỏ byte đầu, tìm lại
                del self.rx_buffer[0]

    def parse_config(self, pkt: bytes):
        min_dis = int.from_bytes(pkt[11:13], "little")
        max_dis = int.from_bytes(pkt[13:15], "little")
        sens_motion = pkt[15]
        min_breath = int.from_bytes(pkt[16:18], "little")
        max_breath = int.from_bytes(pkt[18:20], "little")
        sens_breath = pkt[20]

        self.card_min_dis.set_value(min_dis)
        self.card_max_dis.set_value(max_dis)
        self.card_sens_motion.set_value(sens_motion)
        self.card_min_breath.set_value(min_breath)
        self.card_max_breath.set_value(max_breath)
        self.card_sens_breath.set_value(sens_breath)

    def parse_realtime(self, pkt: bytes):
        is_detect = pkt[9]
        det_res = pkt[10]
        distance = int.from_bytes(pkt[11:13], "little")
        angle = int.from_bytes(pkt[13:15], "little")

        # Mapping cho det_res
        mapping = {
            1: ("Near", "#2980b9"),
            2: ("Stay away", "#e74c3c"),
            4: ("Exercise", "#27ae60"),
            8: ("Micromotion", "#8e44ad"),
            16: ("Breathing" ,  "#4b35a4")
        }
        if is_detect:
            self.detect_card.update_value("On", "#27ae60")
            self.detect_card.set_active(True, "#d5f5e3")
            det_res_text = []
            det_res_color = "#e67e22"
            for k, (txt, color) in mapping.items():
                if det_res == k:
                    det_res_text.append(txt)
                    det_res_color = color
            det_res_str = ", ".join(det_res_text) if det_res_text else "Không xác định"
            self.det_res_card.update_value(det_res_str, det_res_color)
            self.det_res_card.set_active(True, "#fef5e7")
            self.distance_card.update_value(f"{distance} mm")
            self.distance_card.set_active(True, "#ebf5fb")
            self.angle_card.update_value(f"{angle} °")
            self.angle_card.set_active(True, "#f5eef8")
        else:
            self.detect_card.update_value("Không", "#c0392b")
            self.detect_card.set_active(False)
            self.det_res_card.set_active(False)
            self.distance_card.set_active(False)
            self.angle_card.set_active(False)
    def parse_update_light_thres(self, pkt: bytes):
        print("update light thres")
        value = int.from_bytes(pkt[9:11], byteorder="little")
        self.card_light.set_value(value)
    def parse_update_level_dur(self, pkt: bytes):
        print("upd level dur")
        value = int.from_bytes(pkt[9:11], byteorder="little")
        self.card_level.set_value(value)
    def parse_update_radar_sens(self, pkt: bytes):
        print("update radar sens")
        value = pkt[9]  # 0: OFF, 1: ON
        self.card_radar.set_state(bool(value))
if __name__ == "__main__":
    app = QApplication(sys.argv)
    com_win = ComSelectWidget()
    com_win.show()
    sys.exit(app.exec_())
