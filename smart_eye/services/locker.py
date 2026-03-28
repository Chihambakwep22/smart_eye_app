import platform
import shutil
import subprocess


class ScreenLocker:
    def lock_screen(self) -> bool:
        os_name = platform.system().lower()

        if os_name == "linux":
            return self._lock_linux()

        if os_name == "windows":
            return self._lock_windows()

        return False

    def _lock_linux(self) -> bool:
        # Fedora/Kali may use different desktop environments and lock tools.
        commands = [
            ["loginctl", "lock-session"],
            ["gnome-screensaver-command", "-l"],
            ["qdbus", "org.freedesktop.ScreenSaver", "/ScreenSaver", "Lock"],
            ["xdg-screensaver", "lock"],
            ["dm-tool", "lock"],
            ["xscreensaver-command", "-lock"],
            ["mate-screensaver-command", "-l"],
            ["cinnamon-screensaver-command", "-l"],
        ]

        return self._run_with_fallbacks(commands)

    def _lock_windows(self) -> bool:
        commands = [
            ["rundll32.exe", "user32.dll,LockWorkStation"],
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "(Add-Type '[DllImport(\"user32.dll\")]public static extern bool LockWorkStation();' -Name U -Namespace Win32 -PassThru)::LockWorkStation()",
            ],
        ]

        return self._run_with_fallbacks(commands)

    def _run_with_fallbacks(self, commands: list[list[str]]) -> bool:
        for command in commands:
            executable = command[0]
            if shutil.which(executable) is None:
                continue
            if self._run_best_effort(command):
                return True
        return False

    @staticmethod
    def _run_best_effort(command: list[str]) -> bool:
        try:
            result = subprocess.run(command, check=False)
            return result.returncode == 0
        except FileNotFoundError:
            return False
