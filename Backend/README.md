# Drink DJ
Application for drink creation and drink version control system. It allows user to create, review and share their drinks with the community.

## Project Setup
To properly run this application, you need JDK 21. You can check, what type
of JDK you have, using: `java -version`.

The project uses Gradle through the Gradle Wrapper (`./gradlew`), so Gradle
does not have to be installed. The first run downloads it. Run the commands
from the `Backend` folder.

```bash
# Run the application, the API runs on the default port http://localhost:8080
./gradlew bootRun

# Run tests
./gradlew test

# Build the application, the .jar file is saved in build/libs/
./gradlew build
```

On Windows use `gradlew.bat` instead of `./gradlew`.

## Database Connection
The application connects to the PostgreSQL database `drinkdj` on
`localhost:5432`. The connection is set in
`src/main/resources/application.properties`:

```properties
spring.datasource.url=jdbc:postgresql://localhost:5432/drinkdj
spring.datasource.username=${DB_USERNAME:mateuszadamowicz}
spring.datasource.password=${DB_PASSWORD:}
```

The user name and the password are read from the environment variables
`DB_USERNAME` and `DB_PASSWORD`, so they are not saved in the repository.
Without them, the application uses the user `mateuszadamowicz` with an empty
password.

```bash
DB_USERNAME=postgres DB_PASSWORD=secret ./gradlew bootRun
```

The database must exist and have its tables before the application starts.
Create it with the scripts of the `Database` folder (see `Database/README.md`),
for example:

```bash
createdb drinkdj
psql -d drinkdj -f Database/schemas/utils.sql
psql -d drinkdj -f Database/db_creation/table_creation.sql
psql -d drinkdj -f Database/triggers/triggers.sql
```

The SQL scripts own the tables, so Hibernate does not change them
(`spring.jpa.hibernate.ddl-auto=validate`). It only checks, that the `@Entity`
classes match the tables, and stops the application, when a table or a column
is missing.

To check the connection, open http://localhost:8080/actuator/health while the
application runs. The database is connected, when the answer contains
`"db":{"status":"UP"}`.
