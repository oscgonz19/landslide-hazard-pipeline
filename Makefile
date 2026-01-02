.PHONY: help install install-dev demo run-demo dashboard test lint format clean

# Default target
help:
	@echo "Road Corridor Landslide Hazard Engine"
	@echo ""
	@echo "Usage:"
	@echo "  make install      Install package in editable mode"
	@echo "  make install-dev  Install with development dependencies"
	@echo "  make demo         Generate synthetic demo data"
	@echo "  make run-demo     Run pipeline with demo data"
	@echo "  make dashboard    Launch Streamlit dashboard"
	@echo "  make test         Run unit tests"
	@echo "  make lint         Run linting (ruff)"
	@echo "  make format       Format code (black)"
	@echo "  make clean        Remove generated files"

# Installation
install:
	pip install -e .

install-dev:
	pip install -e ".[all]"

# Demo workflow
demo:
	python -m data.generate_demo

run-demo: demo
	hazard-engine run-demo

# Dashboard
dashboard:
	streamlit run app/Home.py

# Development
test:
	pytest tests/ -v

lint:
	ruff check hazard_engine/ cli/ app/

format:
	black hazard_engine/ cli/ app/

# Cleanup
clean:
	rm -rf outputs/
	rm -rf data/demo/*.gpkg
	rm -rf __pycache__
	rm -rf .pytest_cache
	rm -rf *.egg-info
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
