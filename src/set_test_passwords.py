from werkzeug.security import generate_password_hash

if __package__:
    from . import config
else:
    import config


def main():
    # test password
    password = 'hello'

    cursor = config.dbserver.cursor()
    try:
        cursor.execute("SELECT account_id FROM account WHERE account_password IS NULL")
        account_ids = [row[0] for row in cursor.fetchall()]
        if not account_ids:
            raise RuntimeError(
                "No accounts with missing passwords were found. Run populate.sql first."
            )

        for account_id in account_ids:
            cursor.execute(
                "UPDATE account SET account_password = %s WHERE account_id = %s",
                (generate_password_hash(password), account_id),
            )

        config.dbserver.commit()
        print(f"Set a hashed password for {len(account_ids)} seeded accounts.")
    finally:
        cursor.close()
        config.dbserver.close()


if __name__ == "__main__":
    main()
