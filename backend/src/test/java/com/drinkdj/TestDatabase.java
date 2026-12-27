package com.drinkdj;

import java.nio.file.Path;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.springframework.context.annotation.Bean;
import org.testcontainers.postgresql.PostgreSQLContainer;
import org.testcontainers.utility.MountableFile;

@TestConfiguration(proxyBeanMethods = false)
class TestDatabase {

    private static final String[] SCRIPTS = {
        "../database/schemas/utils.sql",
        "../database/db/table_creation.sql",
        "../database/triggers/triggers.sql",
        "../database/schemas/tests.sql",
        "src/test/resources/db/load_test_data.sql",
        "../database/data/ingredient_catalogue.sql"
    };

    @Bean
    @ServiceConnection
    PostgreSQLContainer postgres() {
        PostgreSQLContainer container = new PostgreSQLContainer("postgres:17-alpine");
        for (int i = 0; i < SCRIPTS.length; i++) {
            container.withCopyFileToContainer(
                    MountableFile.forHostPath(Path.of(SCRIPTS[i]).toAbsolutePath()),
                    "/docker-entrypoint-initdb.d/0" + (i + 1) + ".sql");
        }
        return container;
    }
}
