import sys
import serial
import threading
from PyQt5.QtGui import QFont, QColor
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QPushButton, QVBoxLayout,
    QHBoxLayout, QCheckBox, QTextEdit, QGroupBox, QFrame,QGraphicsDropShadowEffect # thêm QGroupBox vào đây
)
from PyQt5.QtCore import pyqtSignal, QObject, Qt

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

    def __init__(self, port="COM1", baudrate=115200):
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
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Radar Config GUI")
        self.uart = UartWorker("COM1", 115200)
        self.uart.received.connect(self.on_uart_data)

        self.rx_buffer = bytearray()
        layout = QVBoxLayout()
        self.inputs = {}

        def add_param(name, cmd_id, is_checkbox=False, is_switch=False):
          h = QHBoxLayout()
          lbl = QLabel(name)

          if is_switch:
              widget = QPushButton("OFF")
              widget.setCheckable(True)
              widget.setChecked(False)
              widget.setMinimumWidth(60)
              widget.setStyleSheet("""
                  QPushButton {
                      background-color: lightgray;
                      border-radius: 12px;
                      padding: 4px;
                  }
                  QPushButton:checked {
                      background-color: green;
                      color: white;
                  }
              """)
              # đổi text khi bật/tắt + gửi lệnh luôn
              widget.toggled.connect(lambda state, w=widget, n=name, cid=cmd_id:
                                    (w.setText("ON" if state else "OFF"),
                                      self.send_param(n, w, cid)))

              h.addWidget(lbl)
              h.addWidget(widget)

          else:
              if is_checkbox:
                  widget = QCheckBox()
              else:
                  widget = QLineEdit()
                  widget.setFixedWidth(80)
              btn = QPushButton("Send")
              btn.clicked.connect(lambda _, n=name, w=widget, cid=cmd_id: self.send_param(n, w, cid))
              h.addWidget(lbl)
              h.addWidget(widget)
              h.addWidget(btn)

          layout.addLayout(h)
          self.inputs[name] = widget


              # ==== Các tham số ====
        add_param("Radar Sens", 0x10, is_switch=True)   # <-- đổi thành switch
        add_param("Light Thres", 0x0d)
        add_param("Level Dur", 0x0e)   
        add_param("Max Dis", 0x12)
        add_param("Min Dis", 0x13)
        add_param("Sens Motion", 0x14)
        add_param("Max Breath", 0x15)
        add_param("Min Breath", 0x16)
        add_param("Sens Breath", 0x17)

        # Nút get config
        btn_get = QPushButton("Get Config")
        btn_get.clicked.connect(self.get_config)
        layout.addWidget(btn_get)

        # === Khung hiển thị realtime ===
        group_realtime = QGroupBox("Realtime Sensor Data")
        vbox_realtime = QVBoxLayout()
        self.detect_card = InfoCard("Motion Detect", "No", "#27ae60")
        self.det_res_card = InfoCard("Detection Result", "--", "#e67e22")
        self.distance_card = InfoCard("Distance (cm)", "--", "#2980b9")
        self.angle_card = InfoCard("Angle (°)", "--", "#8e44ad")

        vbox_realtime.addWidget(self.detect_card)
        vbox_realtime.addWidget(self.det_res_card)
        hbox = QHBoxLayout()
        hbox.addWidget(self.distance_card)
        hbox.addWidget(self.angle_card)
        vbox_realtime.addLayout(hbox)
        group_realtime.setLayout(vbox_realtime)
        group_realtime.setMinimumHeight(220)
        group_realtime.setMinimumWidth(520)
        layout.addWidget(group_realtime)

        self.setLayout(layout)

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

        self.inputs["Min Dis"].setText(str(min_dis))
        self.inputs["Max Dis"].setText(str(max_dis))
        self.inputs["Sens Motion"].setText(str(sens_motion))
        self.inputs["Min Breath"].setText(str(min_breath))
        self.inputs["Max Breath"].setText(str(max_breath))
        self.inputs["Sens Breath"].setText(str(sens_breath))

    def parse_realtime(self, pkt: bytes):
        is_detect = pkt[9]
        det_res = pkt[10]
        distance = int.from_bytes(pkt[11:13], "little")
        angle = int.from_bytes(pkt[13:15], "little")

        # Mapping cho det_res
        mapping = {
            1: ("Gần", "#2980b9"),
            2: ("Vận động", "#e74c3c"),
            4: ("Hơi thở", "#27ae60"),
            8: ("Chuyển động nhỏ", "#8e44ad"),
        }
        if is_detect:
            self.detect_card.update_value("Có chuyển động", "#27ae60")
            self.detect_card.set_active(True, "#d5f5e3")
            det_res_text = []
            det_res_color = "#e67e22"
            for k, (txt, color) in mapping.items():
                if det_res & k:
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
      self.inputs["Light Thres"].setText(str(value))
    def parse_update_level_dur(self, pkt: bytes):
      print("upd level dur")
      value = int.from_bytes(pkt[9:11], byteorder="little")
      self.inputs["Level Dur"].setText(str(value))
    def parse_update_radar_sens(self, pkt: bytes):
      print("update radar sens")
      value = pkt[9]  # 0: OFF, 1: ON
      widget = self.inputs["Radar Sens"]
      widget.setChecked(bool(value))
      widget.setText("ON" if value else "OFF")
if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec_())
