Hospital Management System built as part of the MAD1 course using Flask (Python), SQLite database, 
Jinja2 templating, HTML, CSS, and Bootstrap.

The application includes:
- Admin Portal: Add/update/remove doctors, view all patients, manage appointments, search by name/specialization.
- Doctor Portal: View daily/weekly appointments, update appointment status (Booked, Completed, Cancelled),
  and record diagnosis, prescriptions, and treatment notes.
- Patient Portal: Register/login, update profile, browse doctors by specialization, book/reschedule/cancel 
  appointments, and view treatment history.

Core functionalities:
- Role-based authentication using Flask-Login  
- Appointment scheduling with double-booking prevention  
- Dynamic dashboards for all users  
- Treatment history stored and accessible  
- Search functionality for doctors & patients  
- Database generated programmatically (SQLite + SQLAlchemy)

This project is structured following standard Flask MVC design patterns and meets all constraints of 
the MAD1 project guidelines.


