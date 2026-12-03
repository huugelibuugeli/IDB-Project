# IDB-Project

<h3> How to make work </h3>

1. Run SQL queries: Schema, crud, populate

2. Go to IDB-Project/src/config.py and put in connection info. Same as login info for online kent db server (if not running local).

3. run set_test_passwords.py. Uses password 'hello' and stores hashed value with salt in db. Allows you to login into mock data accounts (When creating new user via admin you can set any password that will be hashed the same way)

4. run: python app.py config.py