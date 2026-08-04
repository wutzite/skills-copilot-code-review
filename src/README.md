# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Sign up for activities
- View active school announcements
- Manage announcements (teacher/admin login required)

## Getting Started

1. Install the dependencies:

   ```
   pip install -r requirements.txt
   ```

2. Run the application:

   ```
   python app.py
   ```

3. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint                                                          | Description                                                         |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities with their details and current participant count |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Sign up for an activity                                             |
| GET    | `/announcements`                                                  | Get active announcements for banner display                         |
| GET    | `/announcements/all?teacher_username=<username>`                 | Get all announcements for admin management                          |
| POST   | `/announcements?teacher_username=<username>`                     | Create an announcement (message, optional start date, expires date) |
| PUT    | `/announcements/{announcement_id}?teacher_username=<username>`   | Update an announcement                                               |
| DELETE | `/announcements/{announcement_id}?teacher_username=<username>`   | Delete an announcement                                               |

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

3. **Announcements** - Uses generated IDs:
   - Message text
   - Optional start date
   - Required expiration date
   - Metadata (creator and timestamps)

Data is stored in MongoDB.
