# Stage 1: Build the application with PyInstaller
FROM python:3.12-slim AS builder

# Set the working directory in the container
WORKDIR /app

# Install system dependencies including build tools
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements.txt and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the current directory contents into the container at /app
COPY . .

# Build the application with PyInstaller
RUN pyinstaller --onefile app.py

# Stage 2: Create a minimal runtime image
FROM python:3.12-slim

# Set the working directory in the container
WORKDIR /app

# Install only runtime dependencies
RUN apt-get update && apt-get install -y \
    && rm -rf /var/lib/apt/lists/*

# Copy the built executable from the builder stage
COPY --from=builder /app/dist/app .

# Expose port 5000
EXPOSE 5000

# Run the executable
CMD ["./app"]