"""The simplest possible TraceLens usage: two lines, zero configuration."""

from tracelens import protect

protect()


def get_user(user_id: int):
    users = {1: {"name": "Ada"}}
    return users.get(user_id)  # returns None if not found


def main() -> None:
    user = get_user(999)
    print(user["name"])  # will raise, and TraceLens will explain why


if __name__ == "__main__":
    main()
