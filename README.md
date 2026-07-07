# Weights and Measures , Service & Repair Management System

## Overview

Weight and Measures Service & Repair Management System is a full-stack web application developed to manage weighing machine service and repair operations efficiently. The system allows customers to submit repair requests, track service status, and access repair documents, while administrators can manage customers, workers, repair requests, and service reports through a centralized dashboard.

This project was developed using Flask, MySQL, HTML, CSS, and Jinja templates.

## Features

### Customer Features

- Customer registration and login
- Submit repair/service requests
- View repair request history
- Track repair status
- Download repair reports/documents
- Secure session management

### Admin Features

- Admin login authentication
- Dashboard with statistics
- View and manage all repair requests
- Assign workers to repair requests
- Manage workers
- Update repair status
- Upload repair reports/documents
- Delete uploaded documents
- Search customer repair requests

---

## Technologies Used

### Frontend

- HTML5
- CSS3
- Jinja Templates

### Backend

- Python
- Flask

### Database

- MySQL

### Additional Libraries

- mysql-connector-python
- python-dotenv
- Werkzeug

---

## Project Structure

```text
VM Enterprises/
│
├── app.py
├── requirements.txt
├── README.md
├── .env
├── .gitignore
│
├── static/
│   └── css/
│       ├── styles.css
│       └── admin.css
│
├── templates/
│   ├── index.html
│   ├── about.html
│   ├── contact.html
│   ├── products.html
│   ├── login.html
│   ├── login2.html
│   ├── register.html
│   ├── request.html
│   ├── my_requests.html
│   ├── admin_dashboard.html
│   ├── admin_requests.html
│   ├── admin_workers.html
│   ├── add_worker.html
│   ├── assign_worker.html
│   ├── upload_document.html
│   ├── 404.html
│   └── 500.html
│
└── uploads/
    └── repair_reports/
```

---

## Database Tables

### users

| Column | Description |
|--------|-------------|
| id | User ID |
| username | Username |
| password | Hashed Password |
| role | customer/admin |

---

### customers

| Column | Description |
|--------|-------------|
| id | Customer ID |
| name | Customer Name |
| phone | Phone Number |
| address | Address |
| username | Username |

---

### workers

| Column | Description |
|--------|-------------|
| id | Worker ID |
| name | Worker Name |
| phone | Phone Number |

---

### repair_requests

| Column | Description |
|--------|-------------|
| id | Request ID |
| customer_id | Customer ID |
| worker_id | Assigned Worker |
| machine_type | Machine Type |
| problem | Problem Description |
| status | Repair Status |
| preferred_date | Preferred Date |

---

### repair_documents

| Column | Description |
|--------|-------------|
| id | Document ID |
| repair_request_id | Repair Request ID |
| file_name | Uploaded File |

---

## Installation

Clone the repository:

```bash
git clone <repository-url>
```

Navigate to project folder:

```bash
cd VM-Enterprises
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure environment variables:

Create a `.env` file:

```env
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=vm_enterprise
SECRET_KEY=your_secret_key
```

Run the application:

```bash
python app.py
```

Open:

```text
http://127.0.0.1:5000
```

---

## Security Features

- Password hashing using Werkzeug
- Session-based authentication
- Role-based authorization
- Protected admin routes
- Secure file uploads
- File type validation
- Cache prevention after logout
- Custom 404 and 500 error pages

---

## Future Enhancements

- Email notifications
- SMS notifications
- PDF invoice generation
- Service analytics dashboard
- Online payment integration
- Customer profile management
- Service history reports

---

## Author

Developed by:

 **V Rohith Krishna**
  
Full Stack Developer | Python | Flask | MySQL | Machine Learning
