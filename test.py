import sys
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QVBoxLayout, QHBoxLayout, QFrame, QGraphicsDropShadowEffect
)
from PyQt5.QtGui import QFont, QColor
from PyQt5.QtCore import Qt


class InfoCard(QFrame):
    def __init__(self, title, value="", color="#3498db"):
        super().__init__()
        self.color = color

        # Style cơ bản
        self.setMinimumHeight(100)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(15)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(0, 0, 0, 60))
        self.setGraphicsEffect(shadow)

        layout = QVBoxLayout()
        layout.setContentsMargins(20, 15, 20, 15)

        self.title_label = QLabel(title)
        self.title_label.setFont(QFont("Segoe UI", 11, QFont.Bold))
        self.title_label.setStyleSheet(f"color: {self.color};")
        self.title_label.setAlignment(Qt.AlignCenter)

        self.value_label = QLabel(value)
        self.value_label.setFont(QFont("Segoe UI", 16, QFont.Bold))
        self.value_label.setAlignment(Qt.AlignCenter)

        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)
        self.setLayout(layout)

        # Nền mặc định
        self.setStyleSheet("""
            QFrame {
                border-radius: 18px;
                background-color: white;
            }
        """)

    def update_value(self, new_value, color=None):
        self.value_label.setText(str(new_value))
        if color:
            self.title_label.setStyleSheet(f"color: {color};")

    def set_active(self, active=True, highlight_color="#d5f5e3"):
        """Đổi nền sáng/mờ tùy trạng thái"""
        if active:
            self.setStyleSheet(f"""
                QFrame {{
                    border-radius: 18px;
                    background-color: {highlight_color};
                }}
            """)
        else:
            self.setStyleSheet("""
                QFrame {
                    border-radius: 18px;
                    background-color: #e0e0e0;
                }
            """)
            self.value_label.setText("--")  # Hiển thị mờ


class SensorDashboard(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sensor Dashboard")
        self.setGeometry(200, 200, 600, 350)
        self.setStyleSheet("background-color: #f0f2f5;")

        # Các card
        self.detect_card = InfoCard("Motion Detect", "No", "#27ae60")
        self.det_res_card = InfoCard("Detection Result", "--", "#e67e22")
        self.distance_card = InfoCard("Distance (mm)", "--", "#2980b9")
        self.angle_card = InfoCard("Angle (°)", "--", "#8e44ad")

        # Layout
        main_layout = QVBoxLayout()
        main_layout.setSpacing(20)
        main_layout.setContentsMargins(30, 20, 30, 20)

        main_layout.addWidget(self.detect_card)

        middle_layout = QHBoxLayout()
        middle_layout.setSpacing(20)
        middle_layout.addWidget(self.det_res_card)
        main_layout.addLayout(middle_layout)

        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(20)
        bottom_layout.addWidget(self.distance_card)
        bottom_layout.addWidget(self.angle_card)
        main_layout.addLayout(bottom_layout)

        self.setLayout(main_layout)

    def update_dashboard(self, is_detect, det_res=None, distance=None, angle=None):
        if is_detect:
            # Có chuyển động → sáng nền + hiển thị thông tin
            self.detect_card.update_value("Yes", "#27ae60")
            self.detect_card.set_active(True, "#d5f5e3")

            mapping = {
                1: ("Near", "#2980b9"),
                2: ("Motion", "#e74c3c"),
                4: ("Breathing", "#27ae60"),
                8: ("Micro-movement", "#8e44ad"),
            }
            if det_res:
                text, color = mapping.get(det_res, ("Unknown", "#7f8c8d"))
                self.det_res_card.update_value(text, color)

            if distance:
                self.distance_card.update_value(f"{distance} mm")
            if angle:
                self.angle_card.update_value(f"{angle} °")

            self.det_res_card.set_active(True, "#fef5e7")
            self.distance_card.set_active(True, "#ebf5fb")
            self.angle_card.set_active(True, "#f5eef8")

        else:
            # Không có chuyển động → nền mờ + ẩn thông tin
            self.detect_card.update_value("No", "#c0392b")
            self.detect_card.set_active(False)

            self.det_res_card.set_active(False)
            self.distance_card.set_active(False)
            self.angle_card.set_active(False)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = SensorDashboard()
    win.show()

    # Demo: thay đổi trạng thái
    win.update_dashboard(is_detect=1, det_res=4, distance=1200, angle=30)
    # Nếu thử không có chuyển động thì gọi:
    # win.update_dashboard(is_detect=0)

    sys.exit(app.exec_())
