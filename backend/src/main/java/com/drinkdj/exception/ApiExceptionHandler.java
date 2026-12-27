package com.drinkdj.exception;

import jakarta.persistence.PersistenceException;
import java.util.LinkedHashMap;
import java.util.Map;
import org.postgresql.util.PSQLException;
import org.postgresql.util.ServerErrorMessage;
import org.springframework.dao.DataAccessException;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.ProblemDetail;
import org.springframework.http.ResponseEntity;
import org.springframework.transaction.TransactionSystemException;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.context.request.WebRequest;
import org.springframework.web.servlet.mvc.method.annotation.ResponseEntityExceptionHandler;

@RestControllerAdvice
public class ApiExceptionHandler extends ResponseEntityExceptionHandler {

    @ExceptionHandler(ApiException.class)
    ProblemDetail handleApiException(ApiException exception) {
        return ProblemDetail.forStatusAndDetail(exception.getStatus(), exception.getMessage());
    }

    @ExceptionHandler({DataAccessException.class, TransactionSystemException.class, PersistenceException.class})
    ProblemDetail handleDatabaseError(RuntimeException exception) {
        PSQLException cause = findDatabaseCause(exception);
        HttpStatus status = cause == null ? HttpStatus.INTERNAL_SERVER_ERROR : statusOf(cause.getSQLState());
        if (status.is5xxServerError()) {
            logger.error("Unexpected database error", exception);
            return ProblemDetail.forStatusAndDetail(status, "Unexpected database error.");
        }
        ServerErrorMessage server = cause.getServerErrorMessage();
        ProblemDetail problem = ProblemDetail.forStatusAndDetail(
                status, server == null ? cause.getMessage() : server.getMessage());
        problem.setTitle("Rejected by the database");
        problem.setProperty("sqlState", cause.getSQLState());
        return problem;
    }

    @Override
    protected ResponseEntity<Object> handleMethodArgumentNotValid(
        MethodArgumentNotValidException exception,
        HttpHeaders headers,
        HttpStatusCode status,
        WebRequest request
    ) {
        Map<String, String> errors = new LinkedHashMap<>();
        exception.getBindingResult().getFieldErrors()
                .forEach(error -> errors.putIfAbsent(error.getField(), error.getDefaultMessage()));
        ProblemDetail problem = exception.getBody();
        problem.setProperty("errors", errors);
        return handleExceptionInternal(exception, problem, headers, status, request);
    }

    private static HttpStatus statusOf(String sqlState) {
        return switch (sqlState == null ? "" : sqlState) {
            case "P0001", "23502", "23503", "23514", "22001", "22003", "22021", "22P02" -> HttpStatus.BAD_REQUEST;
            case "23505" -> HttpStatus.CONFLICT;
            default -> HttpStatus.INTERNAL_SERVER_ERROR;
        };
    }

    private static PSQLException findDatabaseCause(Throwable exception) {
        for (Throwable current = exception; current != null; current = current.getCause()) {
            if (current instanceof PSQLException cause) {
                return cause;
            }
        }
        return null;
    }
}
