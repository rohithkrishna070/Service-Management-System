# ⚖️ WeighCare – Weights & Measures Service & Repair Management System

A modern full-stack web application for managing weighing machine service, repair, annual stamping, customer management, and business operations.

Built using **Python, Flask, MySQL, Jinja2, and Tailwind CSS**, this system digitizes the complete workflow of a Weights & Measures service enterprise by allowing customers to request repairs online while providing administrators with a powerful dashboard to manage operations.

---

# 📌 Overview

WeighCare is a Service & Repair Management System developed for businesses that provide weighing machine installation, maintenance, repair, calibration, and annual stamping services.

The application replaces traditional paper-based management with a centralized digital platform that enables:

- Customer registration and authentication
- Online service requests
- Worker assignment
- Repair tracking
- Document management
- Annual stamping management
- Website content management
- Product and pricing management
- Customer notifications
- Admin analytics dashboard

---

# 🚀 Features

## 👤 Customer Features

- Customer Registration
- Secure Login
- Submit Repair Requests
- Upload Machine Images/Documents
- Track Repair Status
- Download Repair Reports
- View Uploaded Files
- Annual Stamping Information
- Notification Center
- Responsive Customer Dashboard

---

## 🛠️ Admin Features

### Dashboard

- Total Customers
- Pending Requests
- Completed Repairs
- Worker Statistics
- Recent Activities

### Customer Management

- Add Customers
- Edit Customer Details
- Activate / Deactivate Customers
- Customer Profile Management

### Repair Request Management

- View All Requests
- Search Requests
- Assign Workers
- Update Repair Status
- Update Payment Status
- Upload Repair Reports
- View Customer Files

### Worker Management

- Add Workers
- Delete Workers
- Assign Workers to Requests

### Annual Stamping Module

- Add Stamping Records
- Update Stamping Details
- Track Upcoming Stamping Dates
- Overdue Stamping Detection
- Due This Month
- Due Next Month
- Reminder Management

### Website Management

Admin can update website content without changing code.

- Company Information
- Hero Section
- About Us
- Contact Details
- Working Hours
- Office Status
- Products
- Services
- Pricing
- Announcements
- Hero Images

---

# ✨ Highlights

- Modern Tailwind CSS UI
- Responsive Design
- Separate Customer & Admin Portals
- Secure Authentication
- File Upload System
- Role-Based Authorization
- Dashboard Analytics
- Dynamic Website Content
- Notification System
- Annual Stamping Management

---

# 🖥️ Tech Stack

## Frontend

- HTML5
- Jinja2 Templates
- Tailwind CSS
- JavaScript
- Font Awesome

## Backend

- Python
- Flask

## Database

- MySQL

## Libraries

- Flask
- mysql-connector-python
- Werkzeug
- python-dotenv

---

# 🏗️ Project Architecture

```
Customer
      │
      ▼
Flask Application
      │
      ▼
Business Logic
      │
      ▼
MySQL Database
      │
      ▼
Admin Dashboard
```

---

# 📂 Project Structure

```
WeighCare/
│
├── app.py
├── requirements.txt
├── README.md
├── .env
├── .gitignore
│
├── static/
│   ├── css/
│   │   ├── tailwind.css
│   │   ├── input.css
│   │   └── animations.css
│   │
│   ├── js/
│   │   ├── main.js
│   │   ├── admin.js
│   │   ├── customer.js
│   │   ├── workers.js
│   │   ├── requests.js
│   │   └── stamping.js
│   │
│   ├── uploads/
│   │   ├── customer_files/
│   │   ├── repair_reports/
│   │   └── hero/
│   │
│   └── images/
│
├── templates/
│   ├── base.html
│   ├── admin_base.html
│   ├── customer_base.html
│   ├── index.html
│   ├── about.html
│   ├── products.html
│   ├── pricing.html
│   ├── contact.html
│   ├── request.html
│   ├── my_requests.html
│   ├── my_stamping.html
│   ├── notifications.html
│   ├── admin_dashboard.html
│   ├── admin_requests.html
│   ├── admin_workers.html
│   ├── admin_customers.html
│   ├── admin_products.html
│   ├── admin_services.html
│   ├── admin_pricing.html
│   ├── admin_stamping.html
│   ├── website_settings.html
│   └── ...
│
└── database/
```

---

# 🗄 Database Tables

- users
- customers
- workers
- repair_requests
- repair_documents
- customer_files
- customer_notifications
- customer_stamping
- website_settings
- products
- services
- pricing

---

# 🔒 Security Features

- Password Hashing (Werkzeug)
- Session-Based Authentication
- Role-Based Authorization
- Protected Admin Routes
- Secure File Upload Validation
- Environment Variables (.env)
- Flash Messaging
- Login Session Protection
- Cache Prevention After Logout

---

# 📸 Major Modules

### Customer Portal

- Dashboard
- Repair Requests
- Notifications
- Annual Stamping
- Repair Reports

### Admin Portal

- Dashboard
- Customer Management
- Worker Management
- Repair Requests
- Annual Stamping
- Website Settings
- Products
- Services
- Pricing

---

# ⚙️ Installation

Clone the repository

```bash
git clone https://github.com/yourusername/WeighCare.git
```

Navigate to project

```bash
cd WeighCare
```

Install dependencies

```bash
pip install -r requirements.txt
```

Create `.env`

```env
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=vm_enterprise
SECRET_KEY=your_secret_key
```

Run the application

```bash
python app.py
```

Open

```
http://127.0.0.1:5000
```

---

# 💡 Future Enhancements

- Email Notifications
- SMS Notifications
- Push Notifications
- Online Payments
- PDF Invoice Generation
- QR Code Based Service Tracking
- Worker Mobile Portal
- Analytics Dashboard
- AI-Based Failure Prediction
- Machine Maintenance History
- REST API
- Cloud Deployment
- Docker Support

---

# 📚 What I Learned

Through this project I gained practical experience in:

- Full Stack Web Development
- Flask Framework
- MySQL Database Design
- Authentication & Authorization
- CRUD Operations
- File Upload Systems
- Session Management
- Dynamic Website Management
- Dashboard Development
- Responsive UI Design
- Tailwind CSS
- Jinja2 Template Inheritance
- Software Architecture
- Git & GitHub

---

# 👨‍💻 Author

**V. Rohith Krishna**

Computer Science Engineering Student

### Skills

- Python
- Flask
- MySQL
- HTML
- Tailwind CSS
- JavaScript
- Machine Learning
- Git & GitHub

---

# ⭐ If you found this project useful


Please consider giving the repository a **Star ⭐**

Please consider giving the repository a **Star ⭐**
 (Complete Twinland UI redesign and Website Management Features)
