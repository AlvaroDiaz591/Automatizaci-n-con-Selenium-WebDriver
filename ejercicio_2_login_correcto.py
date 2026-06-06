from selenium.webdriver.common.by import By

from automation_helpers import BASE_URL, BrowserSession, build_test_user, logout_user, register_user

SCENARIO = "ejercicio_2_login_correcto"


def main() -> None:
    session = BrowserSession(SCENARIO)
    user = build_test_user(SCENARIO)

    try:
        register_user(session, user, capture_steps=False)
        logout_user(session)

        session.driver.get(BASE_URL)
        session.wait_for_ready_state()
        assert "Automation Exercise" in session.driver.title, "La pagina principal no cargo correctamente."
        session.screenshot("inicio_home")

        session.click(By.XPATH, "//a[contains(., 'Signup / Login')]")
        login_heading = session.wait_visible(By.XPATH, "//h2[contains(., 'Login to your account')]")
        assert login_heading.is_displayed(), "El formulario de login no esta visible."
        assert "/login" in session.driver.current_url, "No se abrio la pagina de login."
        session.screenshot("pantalla_login")

        session.type_text(By.CSS_SELECTOR, "form[action='/login'] input[data-qa='login-email']", user.email)
        session.type_text(By.NAME, "password", user.password)
        session.screenshot("credenciales_validas_ingresadas")

        session.click(By.CSS_SELECTOR, "form[action='/login'] button[data-qa='login-button']")
        logged_in_banner = session.wait_visible(By.XPATH, "//a[contains(., 'Logged in as')]")
        logout_link = session.wait_visible(By.XPATH, "//a[contains(., 'Logout')]")
        assert user.first_name in logged_in_banner.text, "El nombre del usuario no aparece tras iniciar sesion."
        assert logout_link.is_displayed(), "No se visualiza la opcion Logout luego del login exitoso."
        session.screenshot("login_exitoso")

        print(f"Ejercicio 2 completado correctamente con el usuario {user.email}")
    except Exception:
        session.screenshot("error_login_correcto")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
