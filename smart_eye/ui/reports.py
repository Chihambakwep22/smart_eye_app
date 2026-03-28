from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt6.QtWidgets import QVBoxLayout, QWidget

from smart_eye.database import Database


class ReportsWidget(QWidget):
    def __init__(self, database: Database, parent=None) -> None:
        super().__init__(parent)
        self.database = database

        self.figure = Figure(figsize=(7, 4))
        self.canvas = FigureCanvas(self.figure)

        layout = QVBoxLayout()
        layout.addWidget(self.canvas)
        self.setLayout(layout)

        self.refresh()

    def refresh(self) -> None:
        rows = self.database.fetch_daily_last_days(7)
        webcam_rows = self.database.fetch_webcam_last_days(7)
        webcam_map = {row[0]: row[1] for row in webcam_rows}

        self.figure.clear()
        ax = self.figure.add_subplot(111)

        if not rows:
            ax.set_title("No report data yet")
            ax.set_xlabel("Date")
            ax.set_ylabel("Screen Time (minutes)")
            self.canvas.draw_idle()
            return

        dates = [r[0] for r in rows]
        minutes = [round(r[1] / 60, 2) for r in rows]
        compliance = [round((r[2] / max(r[2] + r[3], 1)) * 100, 2) for r in rows]
        webcam_minutes = [round(webcam_map.get(day, 0) / 60, 2) for day in dates]

        ax.plot(dates, minutes, marker="o", color="#0077B6", label="Daily Screen Time (min)")
        ax.plot(dates, webcam_minutes, marker="^", color="#E76F51", label="Webcam Active Time (min)")
        ax.set_ylabel("Screen Time (minutes)")
        ax.set_xlabel("Date")
        ax.tick_params(axis="x", rotation=30)

        ax2 = ax.twinx()
        ax2.plot(dates, compliance, marker="s", linestyle="--", color="#2A9D8F", label="Break Compliance (%)")
        ax2.set_ylabel("Compliance %")
        ax2.set_ylim(0, 100)

        lines_a, labels_a = ax.get_legend_handles_labels()
        lines_b, labels_b = ax2.get_legend_handles_labels()
        ax.legend(lines_a + lines_b, labels_a + labels_b, loc="upper left")
        ax.set_title("Weekly Screen Time and Break Compliance")

        self.figure.tight_layout()
        self.canvas.draw_idle()
