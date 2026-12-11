from getpass import getpass

from core.auth import hash_password
from db.repository import set_user_password


def main() -> None:
    username = input("Логин пользователя: ").strip()
    password = getpass("Новый пароль (минимум 8 символов): ")
    confirmation = getpass("Повторите пароль: ")
    if len(password) < 8:
        raise SystemExit("Пароль должен содержать не менее 8 символов.")
    if password != confirmation:
        raise SystemExit("Пароли не совпадают.")
    try:
        set_user_password(username, hash_password(password))
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    print(f"Пароль обновлён для пользователя {username}.")


if __name__ == "__main__":
    main()
