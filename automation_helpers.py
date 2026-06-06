from __future__ import annotations

import os
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from selenium import webdriver
from selenium.common.exceptions import ElementClickInterceptedException, TimeoutException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.select import Select
from selenium.webdriver.support.ui import WebDriverWait

BASE_URL = "https://automationexercise.com/"
PROJECT_ROOT = Path(__file__).resolve().parent
IMAGES_DIR = PROJECT_ROOT / "images"
DEFAULT_TIMEOUT = 20


def slugify(value: str) -> str:
    normalized = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip().lower())
    return normalized.strip("_") or "captura"


def headless_enabled() -> bool:
    return os.environ.get("HEADLESS", "1").strip().lower() not in {"0", "false", "no"}


def build_driver() -> webdriver.Remote:
    errors: list[str] = []

    for factory in (build_edge_driver, build_chrome_driver):
        try:
            driver = factory()
            driver.set_window_size(1440, 1400)
            return driver
        except WebDriverException as error:
            errors.append(f"{factory.__name__}: {error}")

    details = " | ".join(errors) if errors else "No se pudo inicializar un navegador compatible."
    raise RuntimeError(f"No fue posible abrir Edge ni Chrome con Selenium. Detalle: {details}")


def build_edge_driver() -> webdriver.Edge:
    options = webdriver.EdgeOptions()
    configure_browser_options(options)
    return webdriver.Edge(options=options)


def build_chrome_driver() -> webdriver.Chrome:
    options = webdriver.ChromeOptions()
    configure_browser_options(options)
    return webdriver.Chrome(options=options)


def configure_browser_options(options: webdriver.EdgeOptions | webdriver.ChromeOptions) -> None:
    if headless_enabled():
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1440,1400")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-notifications")
    options.add_argument("--disable-popup-blocking")
    options.add_argument("--no-sandbox")


@dataclass(frozen=True)
class TestUser:
    scenario: str
    first_name: str
    last_name: str
    full_name: str
    email: str
    password: str
    company: str
    address1: str
    address2: str
    state: str
    city: str
    zipcode: str
    mobile: str


def build_test_user(scenario: str) -> TestUser:
    token = datetime.now().strftime("%Y%m%d%H%M%S%f")
    suffix = token[-6:]
    first_name = f"Auto{suffix}"
    last_name = "Prueba"
    full_name = f"{first_name} {last_name}"

    return TestUser(
        scenario=scenario,
        first_name=first_name,
        last_name=last_name,
        full_name=full_name,
        email=f"{slugify(scenario)}_{token}@example.com",
        password="ClaveSegura123*",
        company="Academia QA",
        address1="742 Evergreen Terrace",
        address2="Suite 10",
        state="Florida",
        city="Miami",
        zipcode="33101",
        mobile="3055550101",
    )


class BrowserSession:
    def __init__(self, scenario_slug: str, timeout: int = DEFAULT_TIMEOUT) -> None:
        IMAGES_DIR.mkdir(parents=True, exist_ok=True)
        self.scenario_slug = scenario_slug
        self.driver = build_driver()
        self.wait = WebDriverWait(self.driver, timeout)
        self.screenshot_index = 1

    def close(self) -> None:
        self.driver.quit()

    def wait_for_ready_state(self) -> None:
        self.wait.until(lambda current_driver: current_driver.execute_script("return document.readyState") == "complete")

    def dismiss_overlays(self) -> None:
        try:
            self.driver.execute_script(
                """
                const selectors = [
                    "iframe",
                    "ins.adsbygoogle",
                    "[id*='google_ads_iframe']",
                    "[id^='aswift_']",
                    ".adsbygoogle",
                    ".modal-backdrop"
                ];

                for (const selector of selectors) {
                    for (const node of document.querySelectorAll(selector)) {
                        node.remove();
                    }
                }

                for (const node of document.body.querySelectorAll('*')) {
                    const style = window.getComputedStyle(node);
                    const zIndex = Number.parseInt(style.zIndex || '0', 10);
                    const isOverlay = style.position === 'fixed' && zIndex >= 1000;
                    const isHeader = node.closest('header') || node.matches('header, nav');
                    if (isOverlay && !isHeader) {
                        node.remove();
                    }
                }
                """
            )
        except WebDriverException:
            pass

        close_candidates = (
            (By.XPATH, "//*[normalize-space()='Close']"),
            (By.XPATH, "//button[contains(., 'Close')]"),
            (By.XPATH, "//div[contains(@class, 'close') or contains(@id, 'close')]")
        )

        for by, locator in close_candidates:
            try:
                element = WebDriverWait(self.driver, 2).until(EC.element_to_be_clickable((by, locator)))
                element.click()
                break
            except (TimeoutException, ElementClickInterceptedException, WebDriverException):
                continue

    def wait_visible(self, by: str, locator: str) -> WebElement:
        return self.wait.until(EC.visibility_of_element_located((by, locator)))

    def wait_clickable(self, by: str, locator: str) -> WebElement:
        return self.wait.until(EC.element_to_be_clickable((by, locator)))

    def click(self, by: str, locator: str) -> WebElement:
        element = self.wait_clickable(by, locator)
        try:
            element.click()
        except ElementClickInterceptedException:
            self.driver.execute_script("arguments[0].click();", element)
        return element

    def type_text(self, by: str, locator: str, text: str) -> WebElement:
        element = self.wait_visible(by, locator)
        element.clear()
        element.send_keys(text)
        return element

    def select_visible_text(self, by: str, locator: str, text: str) -> None:
        element = self.wait_visible(by, locator)
        Select(element).select_by_visible_text(text)

    def screenshot(self, label: str) -> Path:
        self.wait_for_ready_state()
        self.dismiss_overlays()
        file_name = f"{self.scenario_slug}_{self.screenshot_index:02d}_{slugify(label)}.png"
        target = IMAGES_DIR / file_name
        saved = self.driver.save_screenshot(str(target))
        if not saved:
            raise RuntimeError(f"No se pudo guardar la captura {target.name}")
        self.screenshot_index += 1
        print(f"Captura guardada: {target.name}")
        return target


def open_home_and_go_to_login(session: BrowserSession, home_label: str, login_label: str) -> None:
    session.driver.get(BASE_URL)
    session.wait_for_ready_state()
    assert "Automation Exercise" in session.driver.title, "La pagina principal no cargo correctamente."
    session.screenshot(home_label)

    session.click(By.XPATH, "//a[contains(., 'Signup / Login')]")
    login_heading = session.wait_visible(By.XPATH, "//h2[contains(., 'Login to your account')]")
    signup_heading = session.wait_visible(By.XPATH, "//h2[contains(., 'New User Signup!')]")
    assert login_heading.is_displayed(), "El formulario de login no esta visible."
    assert signup_heading.is_displayed(), "El formulario de registro no esta visible."
    assert "/login" in session.driver.current_url, "No se abrio la pagina de login."
    session.screenshot(login_label)


def register_user(session: BrowserSession, user: TestUser, capture_steps: bool) -> None:
    session.driver.get(BASE_URL)
    session.wait_for_ready_state()
    assert "Automation Exercise" in session.driver.title, "La pagina principal no cargo correctamente."
    if capture_steps:
        session.screenshot("inicio_home")

    session.click(By.XPATH, "//a[contains(., 'Signup / Login')]")
    signup_heading = session.wait_visible(By.XPATH, "//h2[contains(., 'New User Signup!')]")
    assert signup_heading.is_displayed(), "El encabezado de registro no se mostro."
    assert "/login" in session.driver.current_url, "No se abrio la vista de Signup / Login."
    if capture_steps:
        session.screenshot("pantalla_signup_login")

    session.type_text(By.NAME, "name", user.full_name)
    session.type_text(By.CSS_SELECTOR, "form[action='/signup'] input[data-qa='signup-email']", user.email)
    if capture_steps:
        session.screenshot("datos_basicos_de_registro")

    session.click(By.XPATH, "//button[@data-qa='signup-button']")
    account_heading = session.wait_visible(By.XPATH, "//h2[contains(., 'Enter Account Information')]")
    assert account_heading.is_displayed(), "No se abrio el formulario de datos de cuenta."
    assert "/signup" in session.driver.current_url, "La url de registro no cambio al formulario de cuenta."

    session.click(By.ID, "id_gender1")
    session.type_text(By.ID, "password", user.password)
    session.select_visible_text(By.ID, "days", "10")
    session.select_visible_text(By.ID, "months", "May")
    session.select_visible_text(By.ID, "years", "1995")
    session.click(By.ID, "newsletter")
    session.click(By.ID, "optin")
    session.type_text(By.ID, "first_name", user.first_name)
    session.type_text(By.ID, "last_name", user.last_name)
    session.type_text(By.ID, "company", user.company)
    session.type_text(By.ID, "address1", user.address1)
    session.type_text(By.ID, "address2", user.address2)
    session.select_visible_text(By.ID, "country", "United States")
    session.type_text(By.ID, "state", user.state)
    session.type_text(By.ID, "city", user.city)
    session.type_text(By.ID, "zipcode", user.zipcode)
    session.type_text(By.ID, "mobile_number", user.mobile)
    if capture_steps:
        session.screenshot("formulario_de_cuenta_completo")

    session.click(By.XPATH, "//button[@data-qa='create-account']")
    created_message = session.wait_visible(By.XPATH, "//b[text()='Account Created!']")
    assert created_message.is_displayed(), "No se mostro el mensaje de cuenta creada."
    assert "account created" in created_message.text.lower(), "El mensaje final de creacion no coincide."
    if capture_steps:
        session.screenshot("cuenta_creada")

    session.click(By.CSS_SELECTOR, "a[data-qa='continue-button']")
    session.dismiss_overlays()
    logged_in_banner = session.wait_visible(By.XPATH, "//a[contains(., 'Logged in as')]")
    logout_link = session.wait_visible(By.XPATH, "//a[contains(., 'Logout')]")
    assert user.first_name in logged_in_banner.text, "El usuario registrado no aparece como logueado."
    assert logout_link.is_displayed(), "El enlace Logout no se mostro despues del registro."
    if capture_steps:
        session.screenshot("usuario_registrado_y_logueado")


def logout_user(session: BrowserSession) -> None:
    session.click(By.XPATH, "//a[contains(., 'Logout')]")
    login_heading = session.wait_visible(By.XPATH, "//h2[contains(., 'Login to your account')]")
    assert login_heading.is_displayed(), "No fue posible cerrar la sesion actual."
