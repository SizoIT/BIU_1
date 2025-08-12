-- For reference/import if you prefer raw SQL
DROP TABLE IF EXISTS absences;
DROP TABLE IF EXISTS students;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  username TEXT UNIQUE,
  password_hash TEXT,
  full_name TEXT
);

CREATE TABLE students (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  student_id TEXT UNIQUE,
  name TEXT,
  klass TEXT
);

CREATE TABLE absences (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  student_id INTEGER,
  start_date DATE,
  end_date DATE,
  reason TEXT,
  entered_by INTEGER,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
