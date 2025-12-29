cmake_minimum_required(VERSION 3.15)
project(AppleTelemetryProbe VERSION 1.0.0 LANGUAGES CXX)

# C++17 required for std::variant, std::optional
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

# Compiler warnings (strict)
if(MSVC)
    add_compile_options(/W4 /WX)
else()
    add_compile_options(-Wall -Wextra -Wpedantic -Werror)
endif()

# Source files
set(SOURCES
    src/telemetry_types.cpp
    src/metrics_collector.cpp
    src/main.cpp
)

# Include directories
include_directories(include)

# Executable
add_executable(telemetry_probe ${SOURCES})

# Platform-specific libraries
if(UNIX AND NOT APPLE)
    # Linux-specific libraries if needed
endif()

if(APPLE)
    # macOS-specific frameworks if needed
endif()

# Output directory
set_target_properties(telemetry_probe PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin"
)

# Installation
install(TARGETS telemetry_probe
    RUNTIME DESTINATION bin
)
