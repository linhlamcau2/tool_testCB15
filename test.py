import sys
import serial
import threading
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QPushButton, QVBoxLayout,
    QHBoxLayout, QCheckBox, QTextEdit
)
from PyQt5.QtCore import pyqtSignal, QObject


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
        layout.addWidget(QLabel("Realtime Sensor Data:"))
        self.realtime = QTextEdit()
        self.realtime.setReadOnly(True)
        layout.addWidget(self.realtime)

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
        print("upd radar")
        is_detect = pkt[9]
        det_res = pkt[10]
        distance = int.from_bytes(pkt[11:13], "little")
        angle = int.from_bytes(pkt[13:15], "little")

        txt = f"is_detect: {is_detect}, det_res: {det_res}, dist: {distance} cm, angle: {angle}"
        self.realtime.setText(txt)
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
