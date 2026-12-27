# Drink DJ Backend

Spring Boot API of Drink DJ. It works on the PostgreSQL database of the
`database` folder (see `database/README.md`), and it does not create or change
the tables itself. It needs JDK 21 and Docker, which runs the database and the
Testcontainers of the tests. Gradle runs through the Gradle Wrapper
(`./gradlew`, `gradlew.bat` on Windows), so it does not have to be installed.

## Commands

```bash
# Start the database once, from the backend folder, Docker must be running
# It creates drink_dj and runs the scripts of the database folder on it,
# including the test procedures, the test data and the catalogue of ingredients
docker compose up -d

# Create the database again after a change of its scripts, it deletes all its data
docker compose down -v && docker compose up -d

# Run the application with the dev profile, from the backend folder
# The dev profile points it at the database above and sets a JWT secret for local use
# The API runs on http://localhost:8080, its docs on http://localhost:8080/swagger-ui.html
./gradlew bootRun --args='--spring.profiles.active=dev'

# Check, that the application and the database work, the answer is {"status":"UP"}
# /actuator/health needs no authentication
curl http://localhost:8080/actuator/health

# Run the backend tests, from the backend folder, Docker must be running for Testcontainers
./gradlew test

# Run only the SQL tests of the database, on a new empty database
# On the database of Compose they fail, because it already has the test data
./gradlew test --tests '*DatabaseAcceptanceTests'

# Stop the database, from the backend folder
docker compose down

# Build the application, the .jar file is saved in build/libs/
./gradlew build
```

Outside the `dev` profile (for example in production), the application reads
`DB_URL`, `DB_USERNAME`, `DB_PASSWORD` and `JWT_SECRET` from the environment
instead; see `application.yml`.