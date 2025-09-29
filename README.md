
IEEE Student Branch Portal - Full Demo
--------------------------------------

This project is a more complete demo of an IEEE student branch portal built with Flask
(it's meant as a starting point; customize for production). Features include:

- Public pages: Home, About, Team, Events, Achievements, Publications
- Auth: register/login using cookies with JWT
- Role-based event creation (office_bearer, admin)
- Photo uploads for events (stored in /uploads)
- Simple admin panel to change user roles

How to run locally:

1. Python 3.10+ recommended.
2. Create venv and install:
   python -m venv venv
   source venv/bin/activate   (Windows: venv\Scripts\activate)
   pip install -r requirements.txt
3. Run app:
   python app.py
4. Open http://localhost:5000

Default admin account created automatically:
  email: admin@ieee.local
  password: adminpass

Notes & next steps:
- Replace SECRET_KEY for production and serve via HTTPS.
- Add email notifications (SendGrid), storage via S3, input validation, and pagination.
- To add office bearer accounts, use Admin panel to change role of registered users.
