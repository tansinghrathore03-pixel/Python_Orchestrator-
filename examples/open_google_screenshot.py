"""Open Google in Chrome and save a screenshot."""

from datetime import datetime
import os
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options


OUTPUT_DIR = Path(__file__).resolve().parent / "screenshots"


def remove_conflicting_chromedriver_from_path() -> None:
    """Avoid an unrelated chromedriver found in PATH overriding Selenium Manager."""
    directories = []
    for directory in os.environ.get("PATH", "").split(os.pathsep):
        if directory and (Path(directory) / "chromedriver.exe").is_file():
            continue
        directories.append(directory)
    os.environ["PATH"] = os.pathsep.join(directories)


def take_google_screenshot() -> Path:
    """Open Google, wait for it to render, and save a timestamped screenshot."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    remove_conflicting_chromedriver_from_path()

    options = Options()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-notifications")

    driver = webdriver.Chrome(options=options)
    try:
        driver.get("https://www.google.com/")
        driver.implicitly_wait(10)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        screenshot_path = OUTPUT_DIR / f"google_{timestamp}.png"
        driver.save_screenshot(str(screenshot_path))
        print(f"Screenshot saved: {screenshot_path}")
        return screenshot_path
    finally:
        driver.quit()


if __name__ == "__main__":
    take_google_screenshot()
