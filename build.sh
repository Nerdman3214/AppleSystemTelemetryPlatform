#!/bin/bash

# Build script for Apple Telemetry System - Phase 2
# Builds both C++ probe and Java service

set -e  # Exit on error

echo "========================================="
echo "Apple Telemetry System - Build Script"
echo "========================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Function to print colored output
print_step() {
    echo -e "${BLUE}==>${NC} $1"
}

print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

# Check prerequisites
print_step "Checking prerequisites..."

# Check Java
if ! command -v java &> /dev/null; then
    print_error "Java not found. Please install Java 21+"
    exit 1
fi
JAVA_VERSION=$(java -version 2>&1 | awk -F '"' '/version/ {print $2}' | cut -d'.' -f1)
if [ "$JAVA_VERSION" -lt 21 ]; then
    print_error "Java 21+ required. Found: Java $JAVA_VERSION"
    exit 1
fi
print_success "Java $JAVA_VERSION found"

# Check Maven
if ! command -v mvn &> /dev/null; then
    print_error "Maven not found. Please install Maven 3.8+"
    exit 1
fi
print_success "Maven found"

# Check CMake
if ! command -v cmake &> /dev/null; then
    print_error "CMake not found. Please install CMake 3.15+"
    exit 1
fi
print_success "CMake found"

# Check C++ compiler
if ! command -v g++ &> /dev/null && ! command -v clang++ &> /dev/null; then
    print_error "C++ compiler not found. Please install GCC 9+ or Clang 10+"
    exit 1
fi
print_success "C++ compiler found"

echo ""

# Build C++ Probe
print_step "Building C++ Telemetry Probe..."
cd cpp-probe
if [ -d "build" ]; then
    rm -rf build
fi
mkdir build
cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j$(nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo 2)
cd ../..
print_success "C++ probe built successfully"
echo ""

# Build Java Service
print_step "Building Java Telemetry Service..."
cd telemetry-service
mvn clean package -DskipTests
cd ..
print_success "Java service built successfully"
echo ""

# Create data directories
print_step "Creating data directories..."
mkdir -p data/telemetry-storage
mkdir -p data/telemetry-failed
print_success "Data directories created"
echo ""

echo "========================================="
print_success "Build completed successfully!"
echo "========================================="
echo ""
echo "Next steps:"
echo "  1. Run C++ probe:    cd cpp-probe/build && ./bin/telemetry_probe"
echo "  2. Run Java service: cd telemetry-service && mvn spring-boot:run"
echo "  3. Test API:         curl http://localhost:8080/api/v1/health"
echo ""
