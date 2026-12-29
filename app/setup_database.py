"""Create the demonstration database if needed, then check its contents."""

import sys

from . import database


def main():
    created = database.initialise_database()
    print(
        f"{'Created' if created else 'Already exists'}: {database.DB_PATH}"
    )

    problems = database.reconcile_demo_data()

    for problem in problems:
        print(f"FAIL: {problem}")

    if problems:
        print(
            "This is not the expected demo data. To rebuild it, move the "
            "file somewhere safe and run this command again."
        )
        return 1

    print("OK: demo data matches the expected segment totals.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
