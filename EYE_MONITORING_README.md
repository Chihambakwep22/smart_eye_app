# Smart Eye - Eye Monitoring Services Implementation

## Overview
This implementation adds comprehensive eye tracking, blink detection, drowsiness monitoring, alerting, and AI-powered wellness advice to the Smart Eye application.

## Files Created/Modified

### New Service Files
1. **smart_eye/services/eye_monitor_service.py**
   - `EyeMonitorService` class for real-time eye tracking using OpenCV + MediaPipe
   - EAR (Eye Aspect Ratio) calculation for blink/drowsiness detection
   - Frame-by-frame processing with configurable thresholds
   - Graceful error handling for missing dependencies

2. **smart_eye/services/alert_service.py**
   - `AlertService` class for user notifications
   - Platform-specific audio alerts (Linux aplay, macOS afplay, Windows winsound)
   - Console warnings and PyQt popup dialogs
   - Alert cooldown to prevent spam
   - Safe fallback when PyQt6 unavailable

3. **smart_eye/services/gemini_service.py**
   - `GeminiService` class for AI-powered wellness recommendations
   - Uses Google Gemini 1.5 Flash for personalized advice
   - Offline fallback with rule-based advice templates
   - Graceful degradation when API key or library unavailable

### Modified Files

4. **smart_eye/database.py**
   - Added `eye_metrics` table: stores blink_count, EAR values, drowsy state, timestamps
   - New methods:
     - `log_eye_metrics()` - record eye tracking data
     - `fetch_recent_eye_metrics()` - retrieve recent records
     - `get_eye_metrics_summary()` - aggregate statistics

5. **smart_eye/ui/app_window.py**
   - Integrated all three services with PyQt UI
   - New UI elements:
     - Eye status label (OPEN/CLOSED/Detecting/Not tracking)
     - Blink count display
     - Drowsy alert indicator
     - EAR value display
     - "Track eyes" checkbox (requires MediaPipe)
     - "Enable Gemini AI advice" checkbox
   - Real-time frame processing in dashboard refresh (every ~1 second)
   - Automatic database logging for persistent history
   - Drowsiness-triggered alerts with sound + popup
   - Graceful handling of missing dependencies

6. **smart_eye/ui/reports.py**
   - Enhanced ReportsWidget with dual-subplot visualization:
     - Top: Screen time + webcam time + break compliance (existing)
     - Bottom: Average blinks/day + drowsy alert count (new)
   - Reads from eye_metrics table for historical trends

7. **requirements.txt**
   - Added: `mediapipe>=0.10.0`, `google-generativeai>=0.7.0`

## Architecture

```
smart_eye/services/
├── eye_monitor_service.py    # OpenCV + MediaPipe eye tracking
├── alert_service.py          # Audio/visual alerts
└── gemini_service.py         # AI advice (Gemini/OFFLINE)

smart_eye/ui/
├── app_window.py             # Main window with eye monitor integration
└── reports.py                # Eye metrics visualization

smart_eye/database.py         # eye_metrics table + CRUD methods
```

## Key Features

### 1. Eye Tracking
- **EAR Calculation**: Vertical/horizontal eye landmark distances
- **Blink Detection**: Closure >2 frames then reopening
- **Drowsiness Detection**: Prolonged closure >50 frames (~1-2 seconds)
- **Real-time Processing**: Every dashboard refresh cycle

### 2. Alerting System
- Audio alerts (platform-specific)
- Console warnings with ⚠️ emoji
- PyQt popup dialogs for critical alerts
- 10-second cooldown between alerts

### 3. AI Wellness Advice
- Gemini integration for personalized recommendations
- Offline fallback with 5 scenario templates:
  - `good_balance`: <2 hours screen time
  - `moderate_usage`: 2-4 hours
  - `high_usage`: 4-6 hours
  - `drowsy`: Drowsiness detected
  - `low_blink_rate`: Blink rate <10 with >30min usage

### 4. Data Persistence
- All eye metrics logged to SQLite
- Retention for analytics and trend analysis
- 7-day summary statistics available

### 5. Graceful Degradation
- Missing OpenCV → Eye monitoring disabled
- Missing MediaPipe → Eye monitoring disabled
- Missing PyQt6 → Fallback to console alerts
- Missing Gemini API → Offline rule-based advice

## Usage

### Starting the Application
```bash
# Install dependencies
pip install -r requirements.txt

# Set Gemini API key (optional for AI advice)
export GOOGLE_API_KEY="your-api-key-here"

# Run the app
cd smart_eye_app
python main.py
```

### Using Eye Monitoring
1. Launch Smart Eye application
2. Check "I allow Smart Eye monitoring" consent
3. Enable "Track eyes with MediaPipe" checkbox
4. Optional: Enable "Enable Gemini AI advice"
5. Click "Start Monitoring"
6. Observe real-time eye metrics in dashboard

### Viewing Reports
- Navigate to "Reports" tab
- See weekly screen time trends
- View average blinks per day
- Track drowsy alert frequency

## Configuration

### Eye Detection Thresholds
- **EAR blink threshold**: 0.2 (eyes closed)
- **Blink frame count**: >2 consecutive closed frames
- **Drowsy frame count**: >50 consecutive closed frames

All thresholds are in `eye_monitor_service.py` and can be tuned.

### Alert Cooldown
- **Default**: 10 seconds between alerts
- Configurable in `alert_service.py`

## Database Schema

```sql
CREATE TABLE eye_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    blink_count INTEGER,
    ear REAL,
    drowsy BOOLEAN
);
```

## Testing

Run the integration test:
```bash
python test_eye_integration.py
```

Tests cover:
- Database eye metrics CRUD operations
- Alert service warnings/cooldown
- Gemini service offline/online modes
- Eye monitor service initialization
- UI component imports

## Dependencies

- `opencv-python>=4.10.0` - Webcam capture
- `mediapipe>=0.10.0` - Face mesh landmarks
- `google-generativeai>=0.7.0` - Gemini API (optional)
- `PyQt6>=6.7.0` - UI framework (existing)
- `matplotlib>=3.9.0` - Visualization (existing)

## Future Enhancements

1. Configurable EAR thresholds per user
2. Blink rate trend analysis over time
3. Microsleep detection (eyes closed >2 seconds)
4. Integration with break reminders for eye exercises
5. Export eye metrics to CSV/PDF reports
6. Night mode with reduced screen strain recommendations
7. Per-application eye strain scoring

## License

Part of the Smart Eye open-source project.
