"""Login manager for QLVB system. Handles authentication, CAPTCHA solving, CSRF token extraction."""

import requests
import re
import os
import base64
import subprocess
import json
import time
from typing import Optional

from bs4 import BeautifulSoup
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

from config import (
    QLVB_USERNAME, QLVB_PASSWORD,
    BASE_URL, URL_MAIN, URL_CAPTCHA,
    CAPTCHA_SOLVER_PATH, PROJECT_ROOT,
)


class AuthSession:
    """Manages authenticated session with QLVB system."""

    def __init__(self):
        self.session: Optional[requests.Session] = None
        self.headers: dict = {}
        self.cookies: dict = {}
        self.csrf_token: str = ""
        self._authenticated = False

    @property
    def is_authenticated(self) -> bool:
        return self._authenticated and self.session is not None

    def login(self, max_retries: int = 3) -> bool:
        """Perform login with CAPTCHA solving. Returns True on success."""
        session = requests.Session()
        session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        })

        for attempt in range(1, max_retries + 1):
            try:
                response = session.get(URL_MAIN, verify=False)
                if response.status_code != 200:
                    continue
            except Exception:
                continue

            soup = BeautifulSoup(response.text, "html.parser")
            payload = {}
            for h in soup.find_all("input", type="hidden"):
                if h.has_attr("name") and h.has_attr("value"):
                    payload[h["name"]] = h["value"]

            user_input = soup.find("input", id="userName")
            pass_input = soup.find("input", id="passWord")
            captcha_input = soup.find("input", id="txtMaXacNhan")
            submit_btn = soup.find("input", id="submitBtn")
            return_login = soup.find("input", id="returnLogin")
            resend_otp = soup.find("input", id="resendOtp")

            if not (user_input and pass_input and captcha_input):
                continue

            if submit_btn and submit_btn.has_attr("name"):
                payload[submit_btn["name"]] = submit_btn["value"]
            if return_login and return_login.has_attr("name"):
                payload[return_login["name"]] = "0"
            if resend_otp and resend_otp.has_attr("name"):
                payload[resend_otp["name"]] = "0"

            # Solve CAPTCHA
            captcha_response = session.get(URL_CAPTCHA, verify=False)
            if captcha_response.status_code != 200 or "[TRUE]" not in captcha_response.text:
                continue

            b64_data = captcha_response.text.split("[TRUE]")[1].strip()
            captcha_path = str(PROJECT_ROOT / "captcha.png")
            with open(captcha_path, "wb") as f:
                f.write(base64.b64decode(b64_data))

            captcha_val = self._solve_captcha(captcha_path)
            if not captcha_val:
                continue

            payload[user_input["name"]] = QLVB_USERNAME
            payload[pass_input["name"]] = QLVB_PASSWORD
            payload[captcha_input["name"]] = captcha_val

            login_response = session.post(
                URL_MAIN.replace("?lang=vi", ""), data=payload, verify=False
            )

            if "JSESSIONID" not in session.cookies:
                continue

            # Extract CSRF token from dashboard
            soup_res = BeautifulSoup(login_response.text, "html.parser")
            meta_refresh = soup_res.find("meta", attrs={"http-equiv": "Refresh"})

            redirect_url = None
            if meta_refresh and "URL=" in meta_refresh.get("content", ""):
                redirect_url = meta_refresh["content"].split("URL=")[1]
                if not redirect_url.startswith("http"):
                    redirect_url = BASE_URL + redirect_url

            if redirect_url:
                dash_res = session.get(redirect_url, verify=False)
            else:
                dash_res = session.get(f"{BASE_URL}/qlvbdh/main", verify=False)

            token_match = re.search(r"var\s+csrf_token\s*=\s*'([^']+)'", dash_res.text)
            if not token_match:
                continue

            self.csrf_token = token_match.group(1)
            self.session = session
            self.headers = {
                "content-type": "text/plain",
                "csrf-token": self.csrf_token,
                "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "origin": BASE_URL,
                "referer": redirect_url or f"{BASE_URL}/qlvbdh/main",
            }
            self.cookies = session.cookies.get_dict()
            self._authenticated = True
            return True

        return False

    def _solve_captcha(self, captcha_path: str) -> str:
        """Solve CAPTCHA image using local solver or ddddocr."""
        # Try local solver first
        if os.path.exists(CAPTCHA_SOLVER_PATH):
            try:
                result = subprocess.run(
                    ["python", CAPTCHA_SOLVER_PATH, "--from-file", captcha_path, "--json", "--no-fallback"],
                    capture_output=True, text=True, check=True, timeout=15,
                )
                captcha_res = json.loads(result.stdout)
                return captcha_res.get("text", "")
            except Exception:
                pass

        # Fallback: ddddocr
        try:
            import ddddocr
            ocr = ddddocr.DdddOcr(show_ad=False)
            with open(captcha_path, "rb") as f:
                return ocr.classification(f.read())
        except Exception:
            pass

        return ""


# Singleton auth session
_auth_session = AuthSession()


def get_auth_session() -> AuthSession:
    """Get or create authenticated session."""
    return _auth_session


def ensure_authenticated() -> AuthSession:
    """Ensure we have a valid authenticated session. Login if needed."""
    auth = get_auth_session()
    if not auth.is_authenticated:
        if not auth.login():
            raise RuntimeError("Failed to authenticate with QLVB system")
    return auth
