import platform
import subprocess


class ScreenLocker:
    def lock_screen(self) -> None:
        os_name = platform.system().lower()

        if os_name == "linux":
            self._run_best_effort(["xdg-screensaver", "lock"])
            return

        if os_name == "windows":
            self._run_best_effort(["rundll32.exe", "user32.dll,LockWorkStation"])
            return

    @staticmethod
    def _run_best_effort(command: list[str]) -> None:
        try:
            subprocess.run(command, check=False)
        except FileNotFoundError:
            pass
