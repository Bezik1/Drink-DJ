package com.drinkdj.database;

import java.nio.file.Path;
import java.nio.file.Paths;

import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.testcontainers.containers.Container.ExecResult;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;
import org.testcontainers.postgresql.PostgreSQLContainer;
import org.testcontainers.utility.MountableFile;

import static org.assertj.core.api.Assertions.assertThat;

@Testcontainers
class DatabaseAcceptanceTests {

    private static final Path DATABASE_DIR = Paths.get("")
            .toAbsolutePath()
            .getParent()
            .resolve("database");

    @Container
    private static final PostgreSQLContainer POSTGRES = 
        new PostgreSQLContainer("postgres:17-alpine")
                .withDatabaseName("drink_dj");

    @BeforeAll
    static void setUpSchema() throws Exception {
        runSqlFile("db/table_deletion.sql");
        runSqlFile("schemas/utils.sql");
        runSqlFile("db/table_creation.sql");
        runSqlFile("triggers/triggers.sql");
        runSqlFile("schemas/tests.sql");
    }

    @ParameterizedTest
    @ValueSource(strings = {
            "user_tests.sql", "drink_tests.sql", "ingredient_tests.sql",
            "review_tests.sql", "album_tests.sql", "search_tests.sql"
    })
    void sqlTestFilePasses(String fileName) throws Exception {
        String output = runSqlFile("tests/" + fileName);
        assertThat(output).as(output).doesNotContain("FAILED");
    }

    private static String runSqlFile(String relativePath) throws Exception {
        Path source = DATABASE_DIR.resolve(relativePath);
        String containerPath = "/tmp/" + relativePath.replace('/', '_');

        POSTGRES.copyFileToContainer(MountableFile.forHostPath(source), containerPath);

        ExecResult result = POSTGRES.execInContainer(
                "psql",
                "-v", "ON_ERROR_STOP=1",
                "-U", POSTGRES.getUsername(),
                "-d", POSTGRES.getDatabaseName(),
                "-f", containerPath
        );

        if (result.getExitCode() != 0) {
            throw new AssertionError("psql failed for " + relativePath + ":\n" + result.getStderr());
        }
        return result.getStdout();
    }
}
