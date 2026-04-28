import os
from typing import Optional, Dict, Any


try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False


class GeminiService:
    """AI-powered wellness advice using Google Gemini.

    Provides personalized recommendations based on eye-tracking metrics
    (blink rate, drowsiness state) and screen time data.

    Note:
        This service requires the `google-generativeai` package and a
        valid Gemini API key. If unavailable, it degrades gracefully to
        offline rule-based suggestions.
    """

    # Offline fallback advice templates for different scenarios
    OFFLINE_ADVICE = {
        "moderate_usage": (
            "Good work today! Remember the 20-20-20 rule: every 20 minutes, "
            "look at something 20 feet away for 20 seconds. Take a 5-minute "
            "walk break after every two reminders."
        ),
        "high_usage": (
            "Heavy screen time detected. Schedule a 10-minute offline reset "
            "every hour. Reduce continuous sessions by using focus blocks "
            "(25 min work / 5 min break). Dim screen brightness to 60-70%."
        ),
        "drowsy": (
            "Drowsiness signs detected. Stand up, stretch, get natural light, "
            "and hydrate immediately. Consider a 15-minute power nap if possible."
        ),
        "low_blink_rate": (
            "Your blink rate is low - a sign of intense focus. Use artificial "
            "tears if your eyes feel dry. Practice conscious blinking: close "
            "eyes for 2 seconds every few minutes."
        ),
        "good_balance": (
            "Excellent balance today! Maintain the 20-20-20 rhythm and keep "
            "posture checks every 30 minutes. Your eye health habits are strong."
        ),
    }

    API_ENV_VARS = ("GOOGLE_API_KEY", "GEMINI_API_KEY", "SMART_EYE_GEMINI_API_KEY")

    def __init__(self, api_key: Optional[str] = None) -> None:
        """Initialize the Gemini service.

        Args:
            api_key: Gemini API key. Can also be set via the
                GOOGLE_API_KEY environment variable.
        """
        self.api_key = api_key
        if self.api_key is None:
            for env_var in self.API_ENV_VARS:
                self.api_key = os.getenv(env_var)
                if self.api_key:
                    break
        self.model = None
        self.available = False

        if self.api_key and GEMINI_AVAILABLE:
            try:
                genai.configure(api_key=self.api_key)
                self.model = genai.GenerativeModel("gemini-1.5-flash")
                self.available = True
            except Exception as e:
                print(f"Gemini service unavailable: {e}")
                self.available = False

    def get_advice(
        self,
        blink_rate: int,
        drowsy: bool,
        screen_time_minutes: float,
        ear_value: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Get personalized eye health advice.

        Tries to use Gemini for AI-powered recommendations first, falling
        back to offline rule-based advice if Gemini is unavailable or fails.

        Args:
            blink_rate: Number of blinks detected in the session.
            drowsy: Whether drowsiness is currently detected.
            screen_time_minutes: Total screen time in minutes.
            ear_value: Optional EAR value for eye openness assessment.

        Returns:
            Dictionary containing:
                - advice: The recommendation text
                - source: "gemini" or "offline"
                - confidence: Confidence score (0-1)
                - metrics: Input metrics for reference
        """
        # Try Gemini first if available
        if self.available:
            try:
                gemini_advice = self._query_gemini(
                    blink_rate, drowsy, screen_time_minutes, ear_value
                )
                return {
                    "advice": gemini_advice,
                    "source": "gemini",
                    "confidence": 0.9,
                    "metrics": {
                        "blink_rate": blink_rate,
                        "drowsy": drowsy,
                        "screen_time_minutes": screen_time_minutes,
                        "ear_value": ear_value,
                    },
                }
            except Exception as e:
                print(f"Gemini query failed: {e}, using offline advice")

        # Fallback to offline advice
        offline_advice = self._get_offline_advice(
            blink_rate, drowsy, screen_time_minutes, ear_value
        )
        return {
            "advice": offline_advice,
            "source": "offline",
            "confidence": 0.8,
            "metrics": {
                "blink_rate": blink_rate,
                "drowsy": drowsy,
                "screen_time_minutes": screen_time_minutes,
                "ear_value": ear_value,
            },
        }

    def _query_gemini(
        self,
        blink_rate: int,
        drowsy: bool,
        screen_time_minutes: float,
        ear_value: Optional[float] = None,
    ) -> str:
        """Query Gemini for personalized advice.

        Args:
            blink_rate: Number of blinks detected.
            drowsy: Drowsiness state.
            screen_time_minutes: Screen time in minutes.
            ear_value: Optional EAR value.

        Returns:
            AI-generated advice text.
        """
        prompt = self._build_prompt(blink_rate, drowsy, screen_time_minutes, ear_value)
        response = self.model.generate_content(prompt)
        return response.text.strip()

    @staticmethod
    def _build_prompt(
        blink_rate: int,
        drowsy: bool,
        screen_time_minutes: float,
        ear_value: Optional[float] = None,
    ) -> str:
        """Build the prompt for Gemini.

        Args:
            blink_rate: Number of blinks detected.
            drowsy: Drowsiness state.
            screen_time_minutes: Screen time in minutes.
            ear_value: Optional EAR value.

        Returns:
            Formatted prompt string.
        """
        return f"""
        You are a wellness and eye health expert. Based on the following
        eye-tracking and usage data, provide ONE concise, actionable
        recommendation (2-3 sentences max). Focus on practical steps the
        user can take immediately.

        Eye data:
        - Blink count (session): {blink_rate}
        - Drowsy detected: {drowsy}
        - Screen time: {screen_time_minutes:.1f} minutes
        - Eye openness (EAR): {ear_value or 'N/A'}

        Give a short, practical health recommendation.
        """

    def _get_offline_advice(
        self,
        blink_rate: int,
        drowsy: bool,
        screen_time_minutes: float,
        ear_value: Optional[float] = None,
    ) -> str:
        """Select appropriate offline advice based on heuristics.

        Args:
            blink_rate: Number of blinks detected.
            drowsy: Drowsiness state.
            screen_time_minutes: Screen time in minutes.
            ear_value: Optional EAR value.

        Returns:
            Appropriate offline advice string.
        """
        if drowsy:
            return self.OFFLINE_ADVICE["drowsy"]

        if blink_rate < 10 and screen_time_minutes > 30:
            return self.OFFLINE_ADVICE["low_blink_rate"]

        if screen_time_minutes > 360:  # 6 hours
            return self.OFFLINE_ADVICE["high_usage"]

        if screen_time_minutes > 240:  # 4 hours
            return self.OFFLINE_ADVICE["moderate_usage"]

        if screen_time_minutes > 120 and blink_rate >= 10:
            return self.OFFLINE_ADVICE["good_balance"]

        return self.OFFLINE_ADVICE["good_balance"]

    def get_availability(self) -> Dict[str, Any]:
        """Check if the Gemini service is available.

        Returns:
            Dictionary with availability status and requirements.
        """
        return {
            "available": self.available,
            "has_api_key": bool(self.api_key),
            "has_library": GEMINI_AVAILABLE,
            "env_vars": self.API_ENV_VARS,
        }
