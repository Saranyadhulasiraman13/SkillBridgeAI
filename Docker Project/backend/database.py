"""
SQLite Database setup, connection helper, schema creation, and demonstration seed data.
Uses Python's built-in sqlite3 module so the project stays simple and dependency-light.
"""

import os
import sqlite3
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "prep_deploy.db")


def get_connection() -> sqlite3.Connection:
    """Return a SQLite connection with row_factory enabled for dict-like access."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    """Create all required tables if they do not exist, and seed demo data on first run."""
    conn = get_connection()
    cursor = conn.cursor()

    # 1. Client Accounts
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            description TEXT NOT NULL,
            pass_mark REAL NOT NULL DEFAULT 70.0,
            created_at TEXT NOT NULL
        );
    """)

    # 2. Account Technology Requirements
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS account_requirements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            account_id INTEGER NOT NULL,
            technology TEXT NOT NULL,
            required_level TEXT NOT NULL CHECK(required_level IN ('Beginner', 'Intermediate', 'Advanced')),
            is_mandatory INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE CASCADE
        );
    """)

    # 3. Associates
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS associates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            account_id INTEGER,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE SET NULL
        );
    """)

    # 4. Associate Skills
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS associate_skills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            associate_id INTEGER NOT NULL,
            technology TEXT NOT NULL,
            proficiency_level TEXT NOT NULL CHECK(proficiency_level IN ('Beginner', 'Intermediate', 'Advanced')),
            FOREIGN KEY (associate_id) REFERENCES associates(id) ON DELETE CASCADE
        );
    """)

    # 5. Learning Resources
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS learning_resources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            technology TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            notes TEXT NOT NULL,
            resource_url TEXT NOT NULL,
            difficulty_level TEXT NOT NULL DEFAULT 'Beginner'
        );
    """)

    # 6. Learning Progress
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS learning_progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            associate_id INTEGER NOT NULL,
            resource_id INTEGER NOT NULL,
            completed INTEGER NOT NULL DEFAULT 0,
            completed_at TEXT,
            UNIQUE(associate_id, resource_id),
            FOREIGN KEY (associate_id) REFERENCES associates(id) ON DELETE CASCADE,
            FOREIGN KEY (resource_id) REFERENCES learning_resources(id) ON DELETE CASCADE
        );
    """)

    # 7. Assessment Questions
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assessment_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            technology TEXT NOT NULL,
            question_text TEXT NOT NULL,
            option_a TEXT NOT NULL,
            option_b TEXT NOT NULL,
            option_c TEXT NOT NULL,
            option_d TEXT NOT NULL,
            correct_option TEXT NOT NULL CHECK(correct_option IN ('A', 'B', 'C', 'D')),
            explanation TEXT NOT NULL
        );
    """)

    # 8. Assessment Attempts
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assessment_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            associate_id INTEGER NOT NULL,
            account_id INTEGER NOT NULL,
            score_percentage REAL NOT NULL,
            total_questions INTEGER NOT NULL,
            correct_answers INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (associate_id) REFERENCES associates(id) ON DELETE CASCADE,
            FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE CASCADE
        );
    """)

    # 9. Assessment Answers
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assessment_answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            attempt_id INTEGER NOT NULL,
            question_id INTEGER NOT NULL,
            selected_option TEXT NOT NULL,
            is_correct INTEGER NOT NULL,
            FOREIGN KEY (attempt_id) REFERENCES assessment_attempts(id) ON DELETE CASCADE,
            FOREIGN KEY (question_id) REFERENCES assessment_questions(id) ON DELETE CASCADE
        );
    """)

    # 10. Mock Interviews
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS mock_interviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            associate_id INTEGER NOT NULL,
            account_id INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending Review',
            score REAL DEFAULT 0.0,
            trainer_feedback TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            evaluated_at TEXT,
            FOREIGN KEY (associate_id) REFERENCES associates(id) ON DELETE CASCADE,
            FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE CASCADE
        );
    """)

    # 11. Mock Interview Answers
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS mock_interview_answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            interview_id INTEGER NOT NULL,
            technology TEXT NOT NULL,
            question_text TEXT NOT NULL,
            associate_answer TEXT NOT NULL,
            FOREIGN KEY (interview_id) REFERENCES mock_interviews(id) ON DELETE CASCADE
        );
    """)

    # 12. Readiness Reports
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS readiness_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            associate_id INTEGER NOT NULL,
            account_id INTEGER NOT NULL,
            assessment_score REAL NOT NULL,
            interview_score REAL NOT NULL,
            overall_score REAL NOT NULL,
            status TEXT NOT NULL,
            explanation TEXT NOT NULL,
            generated_at TEXT NOT NULL,
            FOREIGN KEY (associate_id) REFERENCES associates(id) ON DELETE CASCADE,
            FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE CASCADE
        );
    """)

    conn.commit()

    # Seed sample data only if accounts table is empty
    count = cursor.execute("SELECT COUNT(*) FROM accounts").fetchone()[0]
    if count == 0:
        _seed_data(conn)

    conn.close()


def _seed_data(conn: sqlite3.Connection) -> None:
    """Insert realistic demonstration data so the portal works out of the box."""
    cursor = conn.cursor()
    now = datetime.now().isoformat(timespec="seconds")
    yesterday = (datetime.now() - timedelta(days=1)).isoformat(timespec="seconds")

    # --- 1. Sample Accounts ---
    accounts_data = [
        (
            "ABC Banking",
            "Core digital banking & payment gateway modernization account requiring strong Java backend and API skills.",
            70.0,
            now,
        ),
        (
            "Global Retail Cloud",
            "High-traffic e-commerce microservices platform for inventory, checkout, and order fulfillment.",
            75.0,
            now,
        ),
        (
            "HealthCare Analytics",
            "Patient data integration and reporting backend built with Python, SQL, and RESTful services.",
            65.0,
            now,
        ),
    ]
    cursor.executemany(
        "INSERT INTO accounts (name, description, pass_mark, created_at) VALUES (?, ?, ?, ?)",
        accounts_data,
    )

    # Account Requirements
    reqs_data = [
        # ABC Banking (id=1)
        (1, "Java", "Intermediate", 1),
        (1, "Spring Boot", "Intermediate", 1),
        (1, "REST API", "Intermediate", 1),
        (1, "SQL", "Intermediate", 1),
        (1, "Microservices", "Beginner", 1),
        # Global Retail Cloud (id=2)
        (2, "Java", "Advanced", 1),
        (2, "Spring Boot", "Intermediate", 1),
        (2, "Microservices", "Intermediate", 1),
        (2, "SQL", "Intermediate", 1),
        (2, "REST API", "Intermediate", 1),
        # HealthCare Analytics (id=3)
        (3, "Python", "Intermediate", 1),
        (3, "SQL", "Advanced", 1),
        (3, "REST API", "Intermediate", 1),
    ]
    cursor.executemany(
        "INSERT INTO account_requirements (account_id, technology, required_level, is_mandatory) VALUES (?, ?, ?, ?)",
        reqs_data,
    )

    # --- 2. Sample Associates ---
    associates_data = [
        ("Aarav Sharma", "aarav.sharma@company.com", 1, yesterday, now),
        ("Priya Nair", "priya.nair@company.com", 1, yesterday, now),
        ("Rohan Verma", "rohan.verma@company.com", 2, yesterday, now),
    ]
    cursor.executemany(
        "INSERT INTO associates (name, email, account_id, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
        associates_data,
    )

    # Associate Skills
    skills_data = [
        # Aarav Sharma (id=1) - meets all ABC Banking requirements
        (1, "Java", "Advanced"),
        (1, "Spring Boot", "Intermediate"),
        (1, "REST API", "Intermediate"),
        (1, "SQL", "Intermediate"),
        (1, "Microservices", "Intermediate"),
        # Priya Nair (id=2) - weak in Spring Boot & missing Microservices
        (2, "Java", "Intermediate"),
        (2, "Spring Boot", "Beginner"),
        (2, "REST API", "Intermediate"),
        (2, "SQL", "Beginner"),
        # Rohan Verma (id=3) - Global Retail Cloud, needs improvement in Java & Microservices
        (3, "Java", "Intermediate"),
        (3, "Spring Boot", "Intermediate"),
        (3, "SQL", "Intermediate"),
        (3, "REST API", "Beginner"),
    ]
    cursor.executemany(
        "INSERT INTO associate_skills (associate_id, technology, proficiency_level) VALUES (?, ?, ?)",
        skills_data,
    )

    # --- 3. Learning Resources ---
    resources_data = [
        (
            "Java",
            "Java Fundamentals & Core Syntax Notes",
            "Covers variables, data types, control flow, collections, and exception handling.",
            "Key Takeaways: Use ArrayList for ordered dynamic lists, HashMap for O(1) key-value lookups, and try-with-resources for closing I/O streams safely.",
            "https://docs.oracle.com/javase/tutorial/",
            "Beginner",
        ),
        (
            "Java",
            "Java OOP Concepts & Design Principles",
            "Deep dive into Encapsulation, Inheritance, Polymorphism, Abstraction, and Interfaces.",
            "Key Takeaways: Prefer composition over inheritance; code to interfaces rather than concrete implementations; override equals() and hashCode() together.",
            "https://docs.oracle.com/javase/tutorial/java/concepts/",
            "Intermediate",
        ),
        (
            "Spring Boot",
            "Spring Boot Introduction & Dependency Injection",
            "Learn auto-configuration, @SpringBootApplication, IoC container, and Bean lifecycle.",
            "Key Takeaways: Use constructor injection (@Autowired optional on single constructor) for better testability and immutability. Configure properties in application.yml.",
            "https://spring.io/guides/gs/spring-boot/",
            "Beginner",
        ),
        (
            "Spring Boot",
            "Building REST Controllers & JPA Services",
            "Create production-ready REST endpoints using @RestController, @Service, and Spring Data JPA.",
            "Key Takeaways: Keep controllers thin, put business logic in @Service classes, and use @ControllerAdvice for global exception handling.",
            "https://spring.io/guides/gs/rest-service/",
            "Intermediate",
        ),
        (
            "REST API",
            "RESTful API Design & HTTP Methods",
            "Understand GET, POST, PUT, PATCH, DELETE, idempotency, and proper HTTP status codes.",
            "Key Takeaways: Return 201 Created on POST resource creation, 200 OK on successful GET/PUT, 400 for validation errors, and 404 when a resource is missing.",
            "https://restfulapi.net/",
            "Beginner",
        ),
        (
            "REST API",
            "API Versioning, Pagination & Security Basics",
            "Best practices for scaling REST APIs with pagination, filtering, and JWT authentication.",
            "Key Takeaways: Always paginate large collection endpoints (?page=0&size=20), validate request payloads, and use HTTPS with stateless token auth.",
            "https://swagger.io/resources/articles/best-practices-in-api-design/",
            "Intermediate",
        ),
        (
            "SQL",
            "SQL Queries, Filtering & Joins",
            "Master SELECT, WHERE, GROUP BY, HAVING, INNER JOIN, LEFT JOIN, and subqueries.",
            "Key Takeaways: INNER JOIN returns matching rows from both tables; LEFT JOIN preserves all left-table rows. Always filter with WHERE before grouping with GROUP BY.",
            "https://www.w3schools.com/sql/",
            "Beginner",
        ),
        (
            "SQL",
            "Database Indexing & Query Optimization",
            "Learn how B-Tree indexes, composite keys, and EXPLAIN plans speed up database queries.",
            "Key Takeaways: Index columns used frequently in WHERE, JOIN, and ORDER BY clauses, but avoid over-indexing write-heavy tables.",
            "https://use-the-index-luke.com/",
            "Intermediate",
        ),
        (
            "Microservices",
            "Microservices Architecture Fundamentals",
            "Understand service boundaries, database-per-service, API gateways, and service discovery.",
            "Key Takeaways: Each microservice should own its own database and be independently deployable. Use an API Gateway as a single entry point for clients.",
            "https://microservices.io/patterns/microservices.html",
            "Beginner",
        ),
        (
            "Microservices",
            "Resilience Patterns: Circuit Breaker & Retries",
            "Prevent cascading failures across distributed services using timeouts and circuit breakers.",
            "Key Takeaways: Wrap remote calls with timeouts and a Circuit Breaker (Open/Half-Open/Closed states) to fail fast when a downstream service is unhealthy.",
            "https://microservices.io/patterns/reliability/circuit-breaker.html",
            "Intermediate",
        ),
        (
            "Python",
            "Python Essentials & FastAPI Basics",
            "Clean Python functions, type hints, virtual environments, and FastAPI routing.",
            "Key Takeaways: Use type hints with Pydantic models for automatic request validation and OpenAPI documentation in FastAPI.",
            "https://fastapi.tiangolo.com/tutorial/",
            "Beginner",
        ),
    ]
    cursor.executemany(
        "INSERT INTO learning_resources (technology, title, description, notes, resource_url, difficulty_level) VALUES (?, ?, ?, ?, ?, ?)",
        resources_data,
    )

    # Mark a couple of resources completed for Aarav & Priya
    cursor.execute(
        "INSERT INTO learning_progress (associate_id, resource_id, completed, completed_at) VALUES (1, 1, 1, ?)",
        (yesterday,),
    )
    cursor.execute(
        "INSERT INTO learning_progress (associate_id, resource_id, completed, completed_at) VALUES (1, 3, 1, ?)",
        (yesterday,),
    )
    cursor.execute(
        "INSERT INTO learning_progress (associate_id, resource_id, completed, completed_at) VALUES (2, 1, 1, ?)",
        (yesterday,),
    )

    # --- 4. Assessment Questions (20 Questions across Java, Spring Boot, REST API, SQL, Microservices, Python) ---
    questions_data = [
        # Java (4)
        (
            "Java",
            "Which Java collection guarantees unique elements and does NOT maintain insertion order?",
            "ArrayList",
            "HashSet",
            "LinkedList",
            "TreeMap",
            "B",
            "HashSet stores unique elements using hashing and does not guarantee any specific iteration order.",
        ),
        (
            "Java",
            "What is the purpose of the 'final' keyword when applied to a Java class?",
            "The class cannot be instantiated",
            "The class cannot be subclassed (inherited)",
            "All methods in the class become static",
            "The class is automatically garbage collected",
            "B",
            "Declaring a class as 'final' prevents any other class from extending it (e.g., java.lang.String).",
        ),
        (
            "Java",
            "Which feature allows a subclass in Java to provide a specific implementation of a method already defined in its superclass?",
            "Method Overloading",
            "Method Overriding",
            "Encapsulation",
            "Constructor Chaining",
            "B",
            "Method Overriding occurs when a subclass redefines a method with the same signature as its parent class.",
        ),
        (
            "Java",
            "Which interface must a class implement to be used in a try-with-resources statement?",
            "Serializable",
            "Comparable",
            "AutoCloseable",
            "Cloneable",
            "C",
            "Any resource implementing java.lang.AutoCloseable (or Closeable) is automatically closed at the end of a try-with-resources block.",
        ),
        # Spring Boot (4)
        (
            "Spring Boot",
            "Which annotation is commonly used to mark a class as a RESTful web controller in Spring Boot?",
            "@Service",
            "@Repository",
            "@RestController",
            "@ComponentScan",
            "C",
            "@RestController combines @Controller and @ResponseBody, returning serialized JSON/XML directly in the HTTP response.",
        ),
        (
            "Spring Boot",
            "What does @SpringBootApplication combine?",
            "@Configuration, @EnableAutoConfiguration, and @ComponentScan",
            "@RestController, @Service, and @Repository",
            "@Entity, @Table, and @Id",
            "@Bean, @Autowired, and @Qualifier",
            "A",
            "@SpringBootApplication is a convenience annotation that enables configuration, auto-configuration, and component scanning.",
        ),
        (
            "Spring Boot",
            "Where are default application configuration properties typically stored in a Spring Boot project?",
            "pom.xml",
            "application.properties or application.yml",
            "web.xml",
            "spring-beans.json",
            "B",
            "Spring Boot automatically loads configuration from src/main/resources/application.properties or application.yml.",
        ),
        (
            "Spring Boot",
            "Which dependency injection approach is recommended in Spring Boot for mandatory dependencies?",
            "Field injection",
            "Constructor injection",
            "Static method injection",
            "XML property injection",
            "B",
            "Constructor injection ensures dependencies are immutable, non-null, and easy to unit test without a Spring container.",
        ),
        # REST API (4)
        (
            "REST API",
            "Which HTTP status code should be returned when a POST request successfully creates a new resource?",
            "200 OK",
            "201 Created",
            "204 No Content",
            "400 Bad Request",
            "B",
            "HTTP 201 Created indicates that the request has succeeded and led to the creation of a new resource.",
        ),
        (
            "REST API",
            "Which HTTP method is idempotent and typically used to replace an entire existing resource?",
            "POST",
            "PUT",
            "CONNECT",
            "TRACE",
            "B",
            "PUT is idempotent—calling it multiple times with the same payload produces the same server state.",
        ),
        (
            "REST API",
            "What does 'stateless' mean in REST architecture?",
            "The server stores user session data in memory",
            "Each client request must contain all information needed to process it",
            "The API cannot connect to a database",
            "Only GET requests are allowed",
            "B",
            "In a stateless REST API, the server does not retain client session state between requests.",
        ),
        (
            "REST API",
            "Which HTTP status code indicates that the client sent invalid input data?",
            "400 Bad Request",
            "401 Unauthorized",
            "404 Not Found",
            "500 Internal Server Error",
            "A",
            "400 Bad Request signals that the server cannot process the request due to a client-side validation or syntax error.",
        ),
        # SQL (4)
        (
            "SQL",
            "Which SQL JOIN returns all rows from the left table and matching rows from the right table?",
            "INNER JOIN",
            "LEFT JOIN",
            "CROSS JOIN",
            "SELF JOIN",
            "B",
            "LEFT JOIN (or LEFT OUTER JOIN) keeps every row from the left table and fills unmatched right columns with NULL.",
        ),
        (
            "SQL",
            "Which SQL clause is used to filter grouped results after aggregation (e.g., COUNT, SUM)?",
            "WHERE",
            "ORDER BY",
            "HAVING",
            "DISTINCT",
            "C",
            "WHERE filters rows before grouping, whereas HAVING filters groups created by GROUP BY.",
        ),
        (
            "SQL",
            "What is the primary purpose of a database INDEX?",
            "To encrypt table columns",
            "To speed up data retrieval queries",
            "To automatically back up the database",
            "To delete duplicate rows",
            "B",
            "An index creates a fast lookup structure (like a B-Tree) that dramatically speeds up SELECT queries.",
        ),
        (
            "SQL",
            "Which SQL constraint ensures that all values in a column are unique and NOT NULL?",
            "FOREIGN KEY",
            "CHECK",
            "PRIMARY KEY",
            "DEFAULT",
            "C",
            "A PRIMARY KEY uniquely identifies each record in a table and cannot contain NULL values.",
        ),
        # Microservices (3)
        (
            "Microservices",
            "What is the recommended data management pattern in a Microservices architecture?",
            "One giant shared database for all services",
            "Database-per-service",
            "Storing all data in browser cookies",
            "Flat CSV files on a shared drive",
            "B",
            "Database-per-service ensures loose coupling so each microservice can evolve and scale independently.",
        ),
        (
            "Microservices",
            "Which pattern prevents a failing downstream service from causing cascading failures across microservices?",
            "Singleton Pattern",
            "Circuit Breaker Pattern",
            "Factory Pattern",
            "Observer Pattern",
            "B",
            "A Circuit Breaker monitors failures and trips open to fail fast when a downstream service is unresponsive.",
        ),
        (
            "Microservices",
            "What is the main role of an API Gateway in a microservices system?",
            "Compiling Java code",
            "Providing a single entry point for routing, auth, and rate limiting",
            "Replacing all databases",
            "Running unit tests in production",
            "B",
            "An API Gateway acts as a reverse proxy that routes client requests to appropriate microservices and handles cross-cutting concerns.",
        ),
        # Python (1)
        (
            "Python",
            "In FastAPI, which library is used for data validation and serialization using Python type hints?",
            "NumPy",
            "Pydantic",
            "Tkinter",
            "BeautifulSoup",
            "B",
            "FastAPI uses Pydantic models to validate incoming JSON payloads and serialize responses automatically.",
        ),
    ]
    cursor.executemany(
        """
        INSERT INTO assessment_questions
        (technology, question_text, option_a, option_b, option_c, option_d, correct_option, explanation)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        questions_data,
    )

    # --- 5. Sample Assessment Attempts, Mock Interviews & Readiness Reports ---
    # Aarav Sharma (id=1) - Ready
    cursor.execute(
        "INSERT INTO assessment_attempts (associate_id, account_id, score_percentage, total_questions, correct_answers, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (1, 1, 85.0, 10, 8, yesterday),
    )
    cursor.execute(
        "INSERT INTO mock_interviews (associate_id, account_id, status, score, trainer_feedback, created_at, evaluated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            1,
            1,
            "Evaluated",
            82.0,
            "Strong grasp of Java OOP, Spring Boot dependency injection, and REST status codes. Ready for client onboarding.",
            yesterday,
            now,
        ),
    )
    cursor.execute(
        "INSERT INTO mock_interview_answers (interview_id, technology, question_text, associate_answer) VALUES (?, ?, ?, ?)",
        (
            1,
            "Java",
            "Explain the difference between HashMap and ConcurrentHashMap in Java.",
            "HashMap is not thread-safe, whereas ConcurrentHashMap uses segment/bucket-level locking to allow safe concurrent reads and writes.",
        ),
    )
    cursor.execute(
        "INSERT INTO readiness_reports (associate_id, account_id, assessment_score, interview_score, overall_score, status, explanation, generated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            1,
            1,
            85.0,
            82.0,
            83.8,
            "READY",
            "Overall score 83.8% meets the ABC Banking pass mark (70.0%) and all mandatory skill requirements are satisfied.",
            now,
        ),
    )

    # Priya Nair (id=2) - Needs Improvement
    cursor.execute(
        "INSERT INTO assessment_attempts (associate_id, account_id, score_percentage, total_questions, correct_answers, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (2, 1, 60.0, 10, 6, yesterday),
    )
    cursor.execute(
        "INSERT INTO mock_interviews (associate_id, account_id, status, score, trainer_feedback, created_at, evaluated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            2,
            1,
            "Evaluated",
            65.0,
            "Good REST fundamentals, but needs deeper practice in Spring Boot services, SQL joins, and Microservices basics.",
            yesterday,
            now,
        ),
    )
    cursor.execute(
        "INSERT INTO mock_interview_answers (interview_id, technology, question_text, associate_answer) VALUES (?, ?, ?, ?)",
        (
            2,
            "Spring Boot",
            "How does Spring Boot auto-configuration work?",
            "It scans dependencies on the classpath and configures beans automatically using @SpringBootApplication.",
        ),
    )
    cursor.execute(
        "INSERT INTO readiness_reports (associate_id, account_id, assessment_score, interview_score, overall_score, status, explanation, generated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            2,
            1,
            60.0,
            65.0,
            62.0,
            "NEEDS IMPROVEMENT",
            "Overall score 62.0% is below the ABC Banking pass mark (70.0%), and mandatory skills are missing/weak in: Spring Boot, SQL, Microservices.",
            now,
        ),
    )

    # Rohan Verma (id=3) - Pending mock interview, Needs Improvement
    cursor.execute(
        "INSERT INTO assessment_attempts (associate_id, account_id, score_percentage, total_questions, correct_answers, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (3, 2, 70.0, 10, 7, now),
    )
    cursor.execute(
        "INSERT INTO mock_interviews (associate_id, account_id, status, score, trainer_feedback, created_at, evaluated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            3,
            2,
            "Pending Review",
            0.0,
            "",
            now,
            None,
        ),
    )
    cursor.execute(
        "INSERT INTO mock_interview_answers (interview_id, technology, question_text, associate_answer) VALUES (?, ?, ?, ?)",
        (
            3,
            "Microservices",
            "How do microservices communicate with each other, and how do you handle partial failures?",
            "They communicate over REST or message queues. Partial failures can be handled with retries and circuit breakers.",
        ),
    )

    conn.commit()
