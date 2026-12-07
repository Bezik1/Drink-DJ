# Drink DJ Backend

Spring Boot API of Drink DJ. It works on the PostgreSQL database of the
`database` folder (see `database/README.md`), and it does not create or change
the tables itself. It needs JDK 21 and PostgreSQL 14 or newer. Gradle runs
through the Gradle Wrapper (`./gradlew`, `gradlew.bat` on Windows), so it does
not have to be installed.

## Commands

```bash
# Create the database once, from the root of the repository
createdb drink_dj
psql -d drink_dj -f database/schemas/utils.sql
psql -d drink_dj -f database/db/table_creation.sql
psql -d drink_dj -f database/triggers/triggers.sql

# Run the application from the backend folder, the API runs on http://localhost:8080
# All four variables must be set, DB_PASSWORD even when it is empty
DB_URL=jdbc:postgresql://localhost:5432/drink_dj \
DB_USERNAME=mateuszadamowicz \
DB_PASSWORD= \
JWT_SECRET=$(openssl rand -base64 32) \
./gradlew bootRun

# Check, that the application and the database work, the answer is {"status":"UP"}
# The password is printed in the console at the start (Using generated security password)
curl -u user:<password> http://localhost:8080/actuator/health

# Run the backend tests, from the backend folder, Docker must be running for Testcontainers
./gradlew test

# Add the test procedures of the database once, from the root of the repository
psql -d drink_dj -f database/schemas/tests.sql

# Run one file of the database tests, it prints a table of the results
psql -d drink_dj -f database/tests/user_tests.sql

# Build the application, the .jar file is saved in build/libs/
./gradlew build
```
