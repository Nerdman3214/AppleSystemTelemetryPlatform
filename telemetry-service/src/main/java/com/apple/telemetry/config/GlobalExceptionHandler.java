package com.apple.telemetry.config;

import com.apple.telemetry.exception.*;
import com.apple.telemetry.model.ErrorResponse;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.context.request.WebRequest;

import java.util.Map;

/**
 * Global Exception Handler - Defensive Error Handling
 * 
 * This is THE critical difference between:
 * ❌ throw new ResponseStatusException(HttpStatus.INTERNAL_SERVER_ERROR, "Oops")
 * ✅ Structured, traceable, actionable errors
 * 
 * Responsibilities:
 * - Convert exceptions → structured error responses
 * - Log full stack trace internally
 * - Attach trace_id for correlation
 * - Preserve root cause for debugging
 * - NEVER expose internal details to clients
 * - ALWAYS provide actionable error information
 */
@RestControllerAdvice
public class GlobalExceptionHandler {
    
    private static final Logger logger = LoggerFactory.getLogger(GlobalExceptionHandler.class);
    
    /**
     * Handle validation errors
     * 
     * Client gets: field name, attempted value, constraint violated
     * Logs get: full context + trace_id
     */
    @ExceptionHandler(ValidationException.class)
    public ResponseEntity<ErrorResponse> handleValidationException(
            ValidationException ex,
            WebRequest request
    ) {
        // Log full context internally
        MDC.put("trace_id", ex.getTraceId());
        logger.warn("Validation failed: field={}, value={}, constraint={}",
                   ex.getFieldName(), ex.getAttemptedValue(), ex.getConstraint(), ex);
        MDC.clear();
        
        // Client gets structured error (no stack trace)
        ErrorResponse response = ErrorResponse.validationError(
            ex.getTraceId(),
            request.getDescription(false).replace("uri=", ""),
            ex.getFieldName(),
            ex.getAttemptedValue(),
            ex.getConstraint()
        );
        
        return ResponseEntity
            .status(HttpStatus.BAD_REQUEST)
            .body(response);
    }
    
    /**
     * Handle telemetry ingestion errors
     */
    @ExceptionHandler(TelemetryIngestionException.class)
    public ResponseEntity<ErrorResponse> handleIngestionException(
            TelemetryIngestionException ex,
            WebRequest request
    ) {
        MDC.put("trace_id", ex.getTraceId());
        logger.error("Telemetry ingestion failed", ex);
        MDC.clear();
        
        ErrorResponse response = ErrorResponse.error(
            ex.getErrorCode(),
            ex.getMessage(),
            ex.getTraceId(),
            request.getDescription(false).replace("uri=", ""),
            Map.of("cause", ex.getCause() != null ? ex.getCause().getClass().getSimpleName() : "unknown")
        );
        
        return ResponseEntity
            .status(HttpStatus.INTERNAL_SERVER_ERROR)
            .body(response);
    }
    
    /**
     * Handle processing errors
     */
    @ExceptionHandler(ProcessingException.class)
    public ResponseEntity<ErrorResponse> handleProcessingException(
            ProcessingException ex,
            WebRequest request
    ) {
        MDC.put("trace_id", ex.getTraceId());
        logger.error("Processing failed", ex);
        MDC.clear();
        
        ErrorResponse response = ErrorResponse.error(
            ex.getErrorCode(),
            "Failed to process telemetry data",
            ex.getTraceId(),
            request.getDescription(false).replace("uri=", ""),
            Map.of(
                "message", ex.getMessage(),
                "recoverable", "false"
            )
        );
        
        return ResponseEntity
            .status(HttpStatus.INTERNAL_SERVER_ERROR)
            .body(response);
    }
    
    /**
     * Handle dependency failures
     */
    @ExceptionHandler(DependencyException.class)
    public ResponseEntity<ErrorResponse> handleDependencyException(
            DependencyException ex,
            WebRequest request
    ) {
        MDC.put("trace_id", ex.getTraceId());
        logger.error("Dependency failure: dependency={}", ex.getDependencyName(), ex);
        MDC.clear();
        
        ErrorResponse response = ErrorResponse.error(
            ex.getErrorCode(),
            "Downstream dependency failure",
            ex.getTraceId(),
            request.getDescription(false).replace("uri=", ""),
            Map.of(
                "dependency", ex.getDependencyName(),
                "message", ex.getMessage()
            )
        );
        
        return ResponseEntity
            .status(HttpStatus.SERVICE_UNAVAILABLE)
            .body(response);
    }
    
    /**
     * Handle timeout errors
     */
    @ExceptionHandler(TimeoutException.class)
    public ResponseEntity<ErrorResponse> handleTimeoutException(
            TimeoutException ex,
            WebRequest request
    ) {
        MDC.put("trace_id", ex.getTraceId());
        logger.error("Timeout exceeded: expected={}ms, actual={}ms",
                    ex.getTimeoutMs(), ex.getActualMs(), ex);
        MDC.clear();
        
        ErrorResponse response = ErrorResponse.error(
            ex.getErrorCode(),
            "Request processing exceeded timeout",
            ex.getTraceId(),
            request.getDescription(false).replace("uri=", ""),
            Map.of(
                "timeout_ms", ex.getTimeoutMs(),
                "actual_ms", ex.getActualMs()
            )
        );
        
        return ResponseEntity
            .status(HttpStatus.REQUEST_TIMEOUT)
            .body(response);
    }
    
    /**
     * Handle analytics execution errors
     */
    @ExceptionHandler(AnalyticsExecutionException.class)
    public ResponseEntity<ErrorResponse> handleAnalyticsExecutionException(
            AnalyticsExecutionException ex,
            WebRequest request
    ) {
        MDC.put("trace_id", ex.getTraceId());
        logger.error("Analytics execution failed: exitCode={}, executionTimeMs={}, stderr={}",
                    ex.getExitCode(), ex.getExecutionTimeMs(), ex.getStderr(), ex);
        MDC.clear();
        
        ErrorResponse response = ErrorResponse.error(
            "ANALYTICS_EXECUTION_FAILED",
            "Failed to execute analytics engine",
            ex.getTraceId(),
            request.getDescription(false).replace("uri=", ""),
            Map.of(
                "exit_code", ex.getExitCode(),
                "execution_time_ms", ex.getExecutionTimeMs()
            )
        );
        
        return ResponseEntity
            .status(HttpStatus.INTERNAL_SERVER_ERROR)
            .body(response);
    }
    
    /**
     * Handle feature not found errors
     */
    @ExceptionHandler(FeatureNotFoundException.class)
    public ResponseEntity<ErrorResponse> handleFeatureNotFoundException(
            FeatureNotFoundException ex,
            WebRequest request
    ) {
        MDC.put("trace_id", ex.getTraceId());
        logger.warn("Feature not found: requestedPath={}, requestedDate={}",
                   ex.getRequestedPath(), ex.getRequestedDate(), ex);
        MDC.clear();
        
        ErrorResponse response = ErrorResponse.error(
            "FEATURE_NOT_FOUND",
            "Requested feature data does not exist",
            ex.getTraceId(),
            request.getDescription(false).replace("uri=", ""),
            Map.of(
                "requested_date", ex.getRequestedDate() != null ? ex.getRequestedDate() : "none"
            )
        );
        
        return ResponseEntity
            .status(HttpStatus.NOT_FOUND)
            .body(response);
    }
    
    /**
     * Catch-all for unexpected errors
     * 
     * Defensive: Even if we missed something, we still provide structure
     */
    @ExceptionHandler(Exception.class)
    public ResponseEntity<ErrorResponse> handleGenericException(
            Exception ex,
            WebRequest request
    ) {
        String traceId = MDC.get("trace_id");
        if (traceId == null) {
            traceId = "UNKNOWN";
        }
        
        logger.error("Unexpected error occurred: trace_id={}", traceId, ex);
        MDC.clear();
        
        // Never expose internal error details
        ErrorResponse response = ErrorResponse.error(
            "INTERNAL_ERROR",
            "An unexpected error occurred",
            traceId,
            request.getDescription(false).replace("uri=", ""),
            Map.of(
                "type", ex.getClass().getSimpleName(),
                "contact", "Check logs for trace_id: " + traceId
            )
        );
        
        return ResponseEntity
            .status(HttpStatus.INTERNAL_SERVER_ERROR)
            .body(response);
    }
}
