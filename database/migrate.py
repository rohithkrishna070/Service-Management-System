import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv()


def run_migration():
    db_name = os.getenv("DB_NAME")
    db = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        passwd=os.getenv("DB_PASSWORD"),
        database=db_name,
    )
    cur = db.cursor()

    # 1. Expand users.role enum to include 'worker'
    cur.execute(
        "ALTER TABLE users MODIFY role ENUM('admin','customer','worker') NOT NULL DEFAULT 'customer'"
    )

    # 2. Create machines table (supports 1 customer -> 100+ machines)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS machines (
            id INT AUTO_INCREMENT PRIMARY KEY,
            customer_id INT NOT NULL,
            machine_name VARCHAR(120) NOT NULL,
            model VARCHAR(100) NULL,
            serial_number VARCHAR(100) NULL,
            capacity VARCHAR(50) NULL,
            last_stamping_date DATE NULL,
            next_stamping_due DATE NULL,
            status ENUM('Upcoming','Due This Month','Due Next Month','Overdue','Completed','Postponed') DEFAULT 'Upcoming',
            remarks TEXT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_machines_customer (customer_id),
            INDEX idx_machines_due (next_stamping_due),
            INDEX idx_machines_serial (serial_number),
            CONSTRAINT fk_machines_customer FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE
        )
        """
    )

    # 3. Safely add new columns to repair_requests if missing
    new_cols = {
        'worker_notes': 'TEXT NULL',
        'completed_at': 'TIMESTAMP NULL',
        'service_amount': 'DECIMAL(10,2) NOT NULL DEFAULT 0.00',
        'invoice_number': 'VARCHAR(50) NULL',
        'machine_id': 'INT NULL',
    }
    for col, col_def in new_cols.items():
        cur.execute(
            """
            SELECT COUNT(*) FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA=%s AND TABLE_NAME='repair_requests' AND COLUMN_NAME=%s
            """,
            (db_name, col),
        )
        if cur.fetchone()[0] == 0:
            cur.execute(f"ALTER TABLE repair_requests ADD COLUMN {col} {col_def}")
            print(f"Added repair_requests.{col}")

    # 4. Add helpful indexes if missing
    indexes = [
        ('repair_requests', 'idx_rr_status', 'status'),
        ('repair_requests', 'idx_rr_worker', 'worker_id'),
        ('repair_requests', 'idx_rr_machine', 'machine_id'),
        ('customer_stamping', 'idx_cs_due', 'next_due_date'),
    ]
    for tbl, idx, col in indexes:
        cur.execute(
            """
            SELECT COUNT(*) FROM information_schema.STATISTICS
            WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s AND INDEX_NAME=%s
            """,
            (db_name, tbl, idx),
        )
        if cur.fetchone()[0] == 0:
            cur.execute(f"CREATE INDEX {idx} ON {tbl}({col})")
            print(f"Created index {idx} on {tbl}")

    db.commit()
    cur.close()
    db.close()
    print("Migration complete!")


if __name__ == "__main__":
    run_migration()
