from automation_helpers import BrowserSession, build_test_user, register_user

SCENARIO = "ejercicio_1_registro_usuario"


def main() -> None:
    session = BrowserSession(SCENARIO)
    user = build_test_user(SCENARIO)

    try:
        register_user(session, user, capture_steps=True)
        print(f"Ejercicio 1 completado correctamente con el usuario {user.email}")
    except Exception:
        session.screenshot("error_registro_usuario")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
