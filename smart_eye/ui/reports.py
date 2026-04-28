from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt6.QtWidgets import QVBoxLayout, QWidget

from smart_eye.database import Database


class ReportsWidget(QWidget):
    def __init__(self, database: Database, parent=None) -> None:
        super().__init__(parent)
        self.database = database

        self.figure = Figure(figsize=(7, 4), constrained_layout=True)
        self.canvas = FigureCanvas(self.figure)

        layout = QVBoxLayout()
        layout.addWidget(self.canvas)
        self.setLayout(layout)

        self.refresh()

    def refresh(self) -> None:
        rows = self.database.fetch_daily_last_days(7)
        webcam_rows = self.database.fetch_webcam_last_days(7)
        webcam_map = {row[0]: row[1] for row in webcam_rows}

        # Get eye metrics for graph
        eye_rows = self.database.fetch_recent_eye_metrics(50)
        eye_map = {}
        if eye_rows:
            for row in eye_rows:
                date_str = row[4][:10]  # Extract date from timestamp
                if date_str not in eye_map:
                    eye_map[date_str] = {"blinks": [], "drowsy_count": 0, "total": 0}
                eye_map[date_str]["blinks"].append(row[1])
                eye_map[date_str]["drowsy_count"] += 1 if row[3] else 0
                eye_map[date_str]["total"] += 1

        self.figure.clear()

        if not rows:
            ax = self.figure.add_subplot(111)
            ax.set_title("No report data yet")
            ax.set_xlabel("Date")
            ax.set_ylabel("Screen Time (minutes)")
            self.canvas.draw_idle()
            return

        dates = [r[0] for r in rows]
        minutes = [round(r[1] / 60, 2) for r in rows]
        compliance = [round((r[2] / max(r[2] + r[3], 1)) * 100, 2) for r in rows]
        webcam_minutes = [round(webcam_map.get(day, 0) / 60, 2) for day in dates]
        
        # Average blinks per day from eye metrics
        avg_blinks = [round(sum(eye_map.get(day, {}).get("blinks", [0])) / max(eye_map.get(day, {}).get("total", 1), 1), 1) for day in dates]

        # Create a figure with two subplots
        gs = self.figure.add_gridspec(2, 1, hspace=0.3)
        ax1 = self.figure.add_subplot(gs[0, 0])
        ax2 = self.figure.add_subplot(gs[1, 0])

        # Top: Screen time and webcam time
        ax1.plot(dates, minutes, marker="o", color="#0077B6", label="Daily Screen Time (min)")
        ax1.plot(dates, webcam_minutes, marker="^", color="#E76F51", label="Webcam Active Time (min)")
        ax1.set_ylabel("Time (minutes)")
        ax1.set_xlabel("Date")
        ax1.tick_params(axis="x", rotation=30)
        ax1.grid(True, alpha=0.3)

        ax1b = ax1.twinx()
        ax1b.plot(dates, compliance, marker="s", linestyle="--", color="#2A9D8F", label="Break Compliance (%)")
        ax1b.set_ylabel("Compliance %", color="#2A9D8F")
        ax1b.tick_params(axis="y", labelcolor="#2A9D8F")
        ax1b.set_ylim(0, 100)

        lines_a, labels_a = ax1.get_legend_handles_labels()
        lines_b, labels_b = ax1b.get_legend_handles_labels()
        ax1.legend(lines_a + lines_b, labels_a + labels_b, loc="upper left", fontsize=8)
        ax1.set_title("Weekly Screen Time and Break Compliance")

        # Bottom: Eye metrics
        ax2.bar(dates, avg_blinks, color="#9B5DE5", alpha=0.7, label="Avg Blinks per Session")
        ax2.set_ylabel("Avg Blinks", color="#9B5DE5")
        ax2.set_xlabel("Date")
        ax2.tick_params(axis="x", rotation=30)
        ax2.grid(True, alpha=0.3, axis="y")

        # Drowsy count overlay
        drowsy_counts = [eye_map.get(day, {}).get("drowsy_count", 0) for day in dates]
        ax2_twin = ax2.twinx()
        ax2_twin.plot(dates, drowsy_counts, marker="D", color="#F15BB5", label="Drowsy Alerts")
        ax2_twin.set_ylabel("Drowsy Alert Count", color="#F15BB5")
        ax2_twin.tick_params(axis="y", labelcolor="#F15BB5")

        lines_c, labels_c = ax2.get_legend_handles_labels()
        lines_d, labels_d = ax2_twin.get_legend_handles_labels()
        if any(drowsy_counts):
            ax2.legend(lines_c + lines_d, labels_c + labels_d, loc="upper left", fontsize=8)
        else:
            ax2.legend(lines_c, labels_c, loc="upper left", fontsize=8)
        ax2.set_title("Eye Blink Metrics (from Eye Tracker)")

        self.figure.suptitle("Smart Eye Analytics", fontsize=14, fontweight="bold")
        self.canvas.draw_idle()
