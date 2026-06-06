from datetime import datetime

from selenium.webdriver.common.by import By

from automation_helpers import BASE_URL, BrowserSession

SCENARIO = "ejercicio_3_login_incorrecto"


def main() -> None:
    session = BrowserSession(SCENARIO)
    invalid_email = f"usuario_inexistente_{datetime.now().strftime('%Y%m%d%H%M%S%f')}@example.com"
    invalid_password = "ClaveInvalida123*"

    try:
        session.driver.get(BASE_URL)
        session.wait_for_ready_state()
        assert "Automation Exercise" in session.driver.title, "La pagina principal no cargo correctamente."
        session.screenshot("inicio_home")

        session.click(By.XPATH, "//a[contains(., 'Signup / Login')]")
        login_heading = session.wait_visible(By.XPATH, "//h2[contains(., 'Login to your account')]")
        assert login_heading.is_displayed(), "El formulario de login no esta visible."
        assert "/login" in session.driver.current_url, "No se abrio la pagina de login."
        session.screenshot("pantalla_login")

        session.type_text(By.CSS_SELECTOR, "form[action='/login'] input[data-qa='login-email']", invalid_email)
        session.type_text(By.NAME, "password", invalid_password)
        session.screenshot("credenciales_invalidas_ingresadas")

        session.click(By.XPATH, "//button[@data-qa='login-button']")
        error_message = session.wait_visible(By.CSS_SELECTOR, "form[action='/login'] p")
        assert "Your email or password is incorrect!" in error_message.text, "No se mostro el mensaje esperado de credenciales invalidas."
        assert "/login" in session.driver.current_url, "La aplicacion no permanecio en la pagina de login tras el error."
        session.screenshot("mensaje_de_error_mostrado")

        print("Ejercicio 3 completado correctamente con credenciales invalidas controladas.")
    except Exception:
        session.screenshot("error_login_incorrecto")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()