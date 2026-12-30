# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Sign up for activities

## Getting Started

1. Install the dependencies:

   ```
   pip install fastapi uvicorn
   ```

2. Create a teacher account (repeat for additional teachers):

   ```
   python create_teacher.py
   ```

   The password is entered privately and only a salted hash is stored in
   `teachers.json`. This file is ignored by Git; back it up securely.

3. Run the application:

   ```
   uvicorn app:app
   ```

4. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

Students can view activities and participants without logging in. Teachers
can log in to register or unregister students. Teacher sessions are stored in
memory and expire after eight hours or when the server restarts. For deployment,
use HTTPS and set `SECURE_COOKIES=true`; protect the accounts file and limit
access to the service. This simple login has no brute-force protection and is
not intended for an internet-facing deployment without additional safeguards.

## API Endpoints

| Method | Endpoint                                                          | Description                                                         |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities with their details and current participant count |
| POST   | `/login`                                                          | Log in with a teacher username and password                           |
| GET    | `/session`                                                        | Check whether the current session is authenticated                    |
| POST   | `/logout`                                                         | Log out                                                               |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Sign up for an activity (teacher only)                                |
| DELETE | `/activities/{activity_name}/unregister?email=student@mergington.edu` | Unregister from an activity (teacher only)                          |

Authenticated POST and DELETE requests must include the `X-Requested-With:
XMLHttpRequest` header.

Run the access-control tests from the `src` directory with:

```
python -m unittest test_admin
```

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Students** - Uses email as identifier:
   - Name
   - Grade level

All data is stored in memory, which means data will be reset when the server restarts.
