CREATE DATABASE IF NOT EXISTS library_management;
USE library_management;

DROP TABLE IF EXISTS fine;
DROP TABLE IF EXISTS issue_record;
DROP TABLE IF EXISTS book;
DROP TABLE IF EXISTS member;
DROP TABLE IF EXISTS author;
DROP TABLE IF EXISTS publisher;
DROP TABLE IF EXISTS category;

CREATE TABLE author (
 author_id INT AUTO_INCREMENT PRIMARY KEY,
 author_name VARCHAR(120) NOT NULL UNIQUE
) ENGINE=InnoDB;

CREATE TABLE publisher (
 publisher_id INT AUTO_INCREMENT PRIMARY KEY,
 publisher_name VARCHAR(120) NOT NULL UNIQUE
) ENGINE=InnoDB;

CREATE TABLE category (
 category_id INT AUTO_INCREMENT PRIMARY KEY,
 category_name VARCHAR(80) NOT NULL UNIQUE
) ENGINE=InnoDB;

CREATE TABLE member (
 member_id INT AUTO_INCREMENT PRIMARY KEY,
 full_name VARCHAR(120) NOT NULL,
 email VARCHAR(150) NOT NULL UNIQUE,
 phone VARCHAR(20),
 address VARCHAR(255),
 join_date DATE NOT NULL DEFAULT (CURRENT_DATE),
 status ENUM('ACTIVE','INACTIVE') NOT NULL DEFAULT 'ACTIVE'
) ENGINE=InnoDB;

CREATE TABLE book (
 book_id INT AUTO_INCREMENT PRIMARY KEY,
 title VARCHAR(200) NOT NULL,
 isbn VARCHAR(20) NOT NULL UNIQUE,
 author_id INT NOT NULL,
 publisher_id INT NOT NULL,
 category_id INT NOT NULL,
 published_year YEAR,
 total_copies INT NOT NULL DEFAULT 1,
 available_copies INT NOT NULL DEFAULT 1,
 CONSTRAINT fk_book_author FOREIGN KEY(author_id) REFERENCES author(author_id),
 CONSTRAINT fk_book_publisher FOREIGN KEY(publisher_id) REFERENCES publisher(publisher_id),
 CONSTRAINT fk_book_category FOREIGN KEY(category_id) REFERENCES category(category_id),
 CONSTRAINT chk_book_copies CHECK(total_copies >= 0 AND available_copies >= 0 AND available_copies <= total_copies)
) ENGINE=InnoDB;

CREATE TABLE issue_record (
 issue_id INT AUTO_INCREMENT PRIMARY KEY,
 member_id INT NOT NULL,
 book_id INT NOT NULL,
 issue_date DATE NOT NULL,
 due_date DATE NOT NULL,
 return_date DATE NULL,
 status ENUM('ISSUED','RETURNED') NOT NULL DEFAULT 'ISSUED',
 CONSTRAINT fk_issue_member FOREIGN KEY(member_id) REFERENCES member(member_id),
 CONSTRAINT fk_issue_book FOREIGN KEY(book_id) REFERENCES book(book_id)
) ENGINE=InnoDB;

CREATE TABLE fine (
 fine_id INT AUTO_INCREMENT PRIMARY KEY,
 issue_id INT NOT NULL UNIQUE,
 amount DECIMAL(10,2) NOT NULL,
 paid_status ENUM('PAID','UNPAID') NOT NULL DEFAULT 'UNPAID',
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 CONSTRAINT fk_fine_issue FOREIGN KEY(issue_id) REFERENCES issue_record(issue_id)
) ENGINE=InnoDB;

-- Indexes for common search and reporting operations
CREATE INDEX idx_book_title ON book(title);
CREATE INDEX idx_book_author ON book(author_id);
CREATE INDEX idx_issue_member_date ON issue_record(member_id, issue_date);
CREATE INDEX idx_issue_status_due ON issue_record(status, due_date);
CREATE INDEX idx_fine_created ON fine(created_at);

-- Sample data
INSERT INTO author(author_name) VALUES
('Robert C. Martin'),('George Orwell'),('J.K. Rowling'),('Yuval Noah Harari'),('Paulo Coelho');
INSERT INTO publisher(publisher_name) VALUES
('Prentice Hall'),('Secker & Warburg'),('Bloomsbury'),('Harper'),('HarperOne');
INSERT INTO category(category_name) VALUES
('Programming'),('Fiction'),('Fantasy'),('History'),('Self Help');

INSERT INTO member(full_name,email,phone,address) VALUES
('Aarav Sharma','aarav@example.com','9876500011','Delhi'),
('Diya Verma','diya@example.com','9876500012','Gurugram'),
('Kabir Singh','kabir@example.com','9876500013','Noida'),
('Ananya Gupta','ananya@example.com','9876500014','Faridabad'),
('Rohan Mehta','rohan@example.com','9876500015','Delhi');

INSERT INTO book(title,isbn,author_id,publisher_id,category_id,published_year,total_copies,available_copies) VALUES
('Clean Code','9780132350884',1,1,1,2008,5,4),
('1984','9780451524935',2,2,2,1949,4,4),
('Harry Potter and the Philosopher''s Stone','9780747532699',3,3,3,1997,6,6),
('Sapiens','9780062316097',4,4,4,2011,3,3),
('The Alchemist','9780061122415',5,5,5,1988,4,4);

-- One open loan and one returned loan for demonstration
INSERT INTO issue_record(member_id,book_id,issue_date,due_date,status) VALUES
(1,1,CURDATE(),DATE_ADD(CURDATE(),INTERVAL 14 DAY),'ISSUED');
INSERT INTO issue_record(member_id,book_id,issue_date,due_date,return_date,status) VALUES
(2,2,DATE_SUB(CURDATE(),INTERVAL 20 DAY),DATE_SUB(CURDATE(),INTERVAL 6 DAY),DATE_SUB(CURDATE(),INTERVAL 5 DAY),'RETURNED');
INSERT INTO fine(issue_id,amount,paid_status) VALUES (2,2.00,'UNPAID');

-- Required sample SQL queries
-- 1. List books with author, publisher and category
SELECT b.title,a.author_name,p.publisher_name,c.category_name,b.available_copies
FROM book b JOIN author a ON b.author_id=a.author_id
JOIN publisher p ON b.publisher_id=p.publisher_id
JOIN category c ON b.category_id=c.category_id;

-- 2. Popular books
SELECT b.title,COUNT(i.issue_id) AS times_issued
FROM book b LEFT JOIN issue_record i ON b.book_id=i.book_id
GROUP BY b.book_id,b.title ORDER BY times_issued DESC;

-- 3. Overdue books
SELECT i.issue_id,m.full_name,b.title,i.due_date,DATEDIFF(CURDATE(),i.due_date) AS overdue_days
FROM issue_record i JOIN member m ON i.member_id=m.member_id JOIN book b ON i.book_id=b.book_id
WHERE i.status='ISSUED' AND i.due_date<CURDATE();

-- 4. Monthly fine summary
SELECT DATE_FORMAT(created_at,'%Y-%m') AS month,SUM(amount) AS total_fines
FROM fine GROUP BY DATE_FORMAT(created_at,'%Y-%m');

-- 5. Member borrowing history
SELECT m.full_name,b.title,i.issue_date,i.due_date,i.return_date,i.status
FROM issue_record i JOIN member m ON i.member_id=m.member_id JOIN book b ON i.book_id=b.book_id
ORDER BY i.issue_date DESC;
